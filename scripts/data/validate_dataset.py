
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource


SCHEMA_FILES = (
    "incident.schema.json",
    "evidence.schema.json",
    "diagnosis.schema.json",
    "trajectory.schema.json",
    "task.schema.json",
)

ID_PATTERNS = {
    "evidence": "EVD-",
    "hypothesis": "HYP-",
    "step": "STEP-",
    "diagnosis": "DGN-",
    "causal_node": "CAUSE-",
    "relationship": "REL-",
}


class ValidationReport:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.validated_schemas = 0
        self.validated_cases = 0
        self.validated_tasks = 0

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warning(self, message: str) -> None:
        self.warnings.append(message)

    @property
    def passed(self) -> bool:
        return not self.errors


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_documents(
    directory: Path,
    report: ValidationReport,
    recursive: bool = True,
) -> list[tuple[str, Any]]:
    """
    Load .json and .jsonl records.

    When recursive is True, scan subdirectories too.
    A JSON file contains one record.
    A JSONL file contains one record per non-empty line.
    """
    documents: list[tuple[str, Any]] = []

    if not directory.exists():
        report.warning(f"Data directory does not exist: {directory}")
        return documents

    search_paths = directory.rglob("*") if recursive else directory.glob("*")

    files = sorted(
        path
        for path in search_paths
        if path.is_file() and path.suffix.lower() in {".json", ".jsonl"}
    )

    for path in files:
        if path.name.endswith(".schema.json"):
            continue

        if path.suffix.lower() == ".json":
            try:
                documents.append((str(path), load_json(path)))
            except (OSError, json.JSONDecodeError) as exc:
                report.error(f"{path}: cannot parse JSON: {exc}")

        elif path.suffix.lower() == ".jsonl":
            try:
                with path.open("r", encoding="utf-8") as file:
                    for line_number, line in enumerate(file, start=1):
                        if not line.strip():
                            continue
                        try:
                            documents.append(
                                (f"{path}:{line_number}", json.loads(line))
                            )
                        except json.JSONDecodeError as exc:
                            report.error(
                                f"{path}:{line_number}: invalid JSONL record: {exc}"
                            )
            except OSError as exc:
                report.error(f"{path}: cannot read JSONL: {exc}")

    return documents


def load_schemas(
    schema_dir: Path,
    report: ValidationReport,
) -> tuple[dict[str, dict[str, Any]], Registry]:
    schemas: dict[str, dict[str, Any]] = {}
    registry = Registry()

    for filename in SCHEMA_FILES:
        path = schema_dir / filename

        if not path.is_file():
            report.error(f"Missing schema: {path}")
            continue

        try:
            schema = load_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            report.error(f"{path}: cannot parse schema: {exc}")
            continue

        if not isinstance(schema, dict):
            report.error(f"{path}: schema root must be a JSON object")
            continue

        try:
            Draft202012Validator.check_schema(schema)
        except Exception as exc:
            report.error(f"{path}: invalid Draft 2020-12 schema: {exc}")
            continue

        schemas[filename] = schema
        report.validated_schemas += 1

    # Register each schema under its local file URI and declared $id.
    # This supports both relative references and absolute schema IDs.
    for filename, schema in schemas.items():
        path_uri = (schema_dir / filename).resolve().as_uri()

        try:
            resource = Resource.from_contents(schema)
            registry = registry.with_resource(path_uri, resource)

            schema_id = schema.get("$id")
            if isinstance(schema_id, str):
                registry = registry.with_resource(schema_id, resource)

        except Exception as exc:
            report.error(f"{filename}: cannot register schema resource: {exc}")

    # Resolve external references now, even when there are no data records yet.
    for filename, schema in schemas.items():
        path_uri = (schema_dir / filename).resolve().as_uri()
        base_uri = schema.get("$id", path_uri)

        def inspect_refs(node: Any, current_base: str, location: str) -> None:
            if isinstance(node, dict):
                node_id = node.get("$id")
                if isinstance(node_id, str):
                    current_base = urljoin(current_base, node_id)

                ref = node.get("$ref")
                if isinstance(ref, str) and not ref.startswith("#"):
                    try:
                        registry.resolver(base_uri=current_base).lookup(ref)
                    except Exception as exc:
                        report.error(
                            f"{filename}{location}: unresolved $ref {ref!r}: {exc}"
                        )

                for key, value in node.items():
                    inspect_refs(value, current_base, f"{location}/{key}")

            elif isinstance(node, list):
                for index, value in enumerate(node):
                    inspect_refs(value, current_base, f"{location}/{index}")

        inspect_refs(schema, base_uri, "")

    return schemas, registry


def validate_schema_instance(
    instance: Any,
    schema: dict[str, Any],
    registry: Registry,
    source: str,
    report: ValidationReport,
) -> None:
    validator = Draft202012Validator(
        schema,
        registry=registry,
        format_checker=FormatChecker(),
    )

    for error in sorted(
        validator.iter_errors(instance),
        key=lambda item: list(map(str, item.absolute_path)),
    ):
        location = "$"
        if error.absolute_path:
            location += "".join(
                f"[{part}]" if isinstance(part, int) else f".{part}"
                for part in error.absolute_path
            )

        report.error(f"{source} {location}: {error.message}")


def parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def check_unique_ids(
    values: list[Any],
    key: str,
    context: str,
    report: ValidationReport,
) -> set[str]:
    seen: set[str] = set()

    for item in values:
        if not isinstance(item, dict):
            continue

        identifier = item.get(key)
        if not isinstance(identifier, str):
            continue

        if identifier in seen:
            report.error(f"{context}: duplicate {key} {identifier!r}")
        seen.add(identifier)

    return seen


def check_references(
    references: list[Any],
    known_ids: set[str],
    context: str,
    report: ValidationReport,
) -> None:
    for reference in references:
        if reference not in known_ids:
            report.error(
                f"{context}: reference {reference!r} does not exist"
            )


def diagnosis_evidence_references(
    diagnosis: Any,
) -> list[str]:
    if not isinstance(diagnosis, dict):
        return []

    references: list[str] = []

    references.extend(
        item.get("evidence_id")
        for item in diagnosis.get("supporting_evidence", [])
        if isinstance(item, dict)
    )

    for group_name in ("root_causes", "contributing_factors"):
        for node in diagnosis.get(group_name, []):
            if isinstance(node, dict):
                references.extend(
                    item.get("evidence_id")
                    for item in node.get("supporting_evidence", [])
                    if isinstance(item, dict)
                )

    for relationship in diagnosis.get("causal_relationships", []):
        if isinstance(relationship, dict):
            references.extend(
                item.get("evidence_id")
                for item in relationship.get("supporting_evidence", [])
                if isinstance(item, dict)
            )

    for hypothesis in diagnosis.get("alternative_hypotheses", []):
        if isinstance(hypothesis, dict):
            references.extend(
                item.get("evidence_id")
                for item in hypothesis.get("supporting_evidence", [])
                if isinstance(item, dict)
            )

    return [value for value in references if isinstance(value, str)]


def check_acyclic_graph(
    nodes: set[str],
    relationships: list[Any],
    context: str,
    report: ValidationReport,
) -> None:
    adjacency: dict[str, list[str]] = defaultdict(list)

    for relationship in relationships:
        if not isinstance(relationship, dict):
            continue

        source = relationship.get("from_node_id")
        target = relationship.get("to_node_id")

        if source not in nodes:
            report.error(f"{context}: unknown causal source node {source!r}")
            continue

        if target not in nodes:
            report.error(f"{context}: unknown causal target node {target!r}")
            continue

        if source == target:
            report.error(f"{context}: causal relationship cannot point to itself")
            continue

        adjacency[source].append(target)

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            report.error(f"{context}: causal graph contains a cycle at {node!r}")
            return

        if node in visited:
            return

        visiting.add(node)

        for neighbor in adjacency[node]:
            visit(neighbor)

        visiting.remove(node)
        visited.add(node)

    for node in nodes:
        visit(node)


def validate_evidence(
    case: dict[str, Any],
    case_id: str,
    report: ValidationReport,
) -> set[str]:
    evidence = case.get("evidence", [])
    if not isinstance(evidence, list):
        return set()

    evidence_ids = check_unique_ids(
        evidence, "evidence_id", f"Case {case_id} evidence", report
    )

    for item in evidence:
        if not isinstance(item, dict):
            continue

        provenance = item.get("provenance", {})
        if not isinstance(provenance, dict):
            continue

        parents = provenance.get("parent_evidence_ids", [])
        if isinstance(parents, list):
            check_references(
                parents,
                evidence_ids,
                f"Case {case_id} evidence {item.get('evidence_id')} parent evidence",
                report,
            )

            if item.get("evidence_id") in parents:
                report.error(
                    f"Case {case_id}: evidence cannot be its own parent"
                )

        transformed = provenance.get("is_transformed")
        if transformed is True and not parents:
            report.error(
                f"Case {case_id} evidence {item.get('evidence_id')}: "
                "transformed evidence must have parent evidence"
            )

    # Check evidence lineage for cycles.
    parent_map: dict[str, list[str]] = {}
    for item in evidence:
        if isinstance(item, dict) and isinstance(item.get("evidence_id"), str):
            provenance = item.get("provenance", {})
            if isinstance(provenance, dict):
                parent_map[item["evidence_id"]] = provenance.get(
                    "parent_evidence_ids", []
                )

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit_evidence(evidence_id: str) -> None:
        if evidence_id in visiting:
            report.error(
                f"Case {case_id}: evidence lineage contains a cycle at {evidence_id}"
            )
            return

        if evidence_id in visited:
            return

        visiting.add(evidence_id)

        for parent_id in parent_map.get(evidence_id, []):
            if parent_id in parent_map:
                visit_evidence(parent_id)

        visiting.remove(evidence_id)
        visited.add(evidence_id)

    for evidence_id in parent_map:
        visit_evidence(evidence_id)

    return evidence_ids


def validate_diagnosis(
    diagnosis: Any,
    evidence_ids: set[str],
    case_id: str,
    report: ValidationReport,
) -> None:
    if not isinstance(diagnosis, dict):
        return

    context = f"Case {case_id} diagnosis"

    references = diagnosis_evidence_references(diagnosis)
    check_references(references, evidence_ids, context, report)

    nodes: list[Any] = []
    nodes.extend(diagnosis.get("root_causes", []))
    nodes.extend(diagnosis.get("contributing_factors", []))

    node_ids = check_unique_ids(nodes, "node_id", context, report)
    check_unique_ids(
        diagnosis.get("causal_relationships", []),
        "relationship_id",
        context,
        report,
    )

    check_acyclic_graph(
        node_ids,
        diagnosis.get("causal_relationships", []),
        context,
        report,
    )

    if diagnosis.get("status") == "confirmed" and not diagnosis.get("root_causes"):
        report.error(f"{context}: confirmed diagnosis has no root causes")


def validate_trajectory(
    trajectory: Any,
    evidence_ids: set[str],
    diagnosis: Any,
    case_id: str,
    report: ValidationReport,
) -> tuple[set[str], set[str]]:
    if not isinstance(trajectory, dict):
        return set(), set()

    context = f"Case {case_id} trajectory"

    hypotheses = trajectory.get("hypotheses", [])
    steps = trajectory.get("steps", [])

    hypothesis_ids = check_unique_ids(
        hypotheses, "hypothesis_id", context, report
    )
    step_ids = check_unique_ids(steps, "step_id", context, report)

    for hypothesis in hypotheses:
        if not isinstance(hypothesis, dict):
            continue

        check_references(
            hypothesis.get("supporting_evidence_ids", []),
            evidence_ids,
            f"{context} hypothesis {hypothesis.get('hypothesis_id')} supporting evidence",
            report,
        )
        check_references(
            hypothesis.get("contradicting_evidence_ids", []),
            evidence_ids,
            f"{context} hypothesis {hypothesis.get('hypothesis_id')} contradicting evidence",
            report,
        )

    initial_context = trajectory.get("initial_context", {})
    if isinstance(initial_context, dict):
        check_references(
            initial_context.get("initial_evidence_ids", []),
            evidence_ids,
            f"{context} initial evidence",
            report,
        )

    sequences: list[int] = []
    previous_timestamp: datetime | None = None

    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            continue

        sequence = step.get("sequence")
        if isinstance(sequence, int):
            sequences.append(sequence)

            if sequence != index:
                report.error(
                    f"{context}: step at array position {index} "
                    f"must have sequence {index}, got {sequence}"
                )

        timestamp = parse_timestamp(step.get("timestamp"))
        if timestamp is not None:
            if previous_timestamp is not None and timestamp < previous_timestamp:
                report.error(
                    f"{context}: step timestamps are not chronological "
                    f"at {step.get('step_id')}"
                )
            previous_timestamp = timestamp

        action = step.get("action", {})
        if isinstance(action, dict):
            check_references(
                action.get("target_hypothesis_ids", []),
                hypothesis_ids,
                f"{context} step {step.get('step_id')} target hypotheses",
                report,
            )

        result = step.get("result", {})
        if isinstance(result, dict):
            check_references(
                result.get("new_evidence_ids", []),
                evidence_ids,
                f"{context} step {step.get('step_id')} new evidence",
                report,
            )
            check_references(
                result.get("affected_hypothesis_ids", []),
                hypothesis_ids,
                f"{context} step {step.get('step_id')} affected hypotheses",
                report,
            )

        command_output = step.get("command_output")
        command = step.get("diagnostic_command")

        if isinstance(command_output, dict):
            check_references(
                command_output.get("evidence_ids", []),
                evidence_ids,
                f"{context} step {step.get('step_id')} command output",
                report,
            )

            for key in ("stdout_evidence_id", "stderr_evidence_id"):
                value = command_output.get(key)
                if isinstance(value, str):
                    check_references(
                        [value],
                        evidence_ids,
                        f"{context} step {step.get('step_id')} {key}",
                        report,
                    )

            if isinstance(command, dict):
                command_status = command.get("execution_status")
                output_status = command_output.get("execution_status")

                if command_status in {"not_executed", "blocked"} and output_status in {
                    "success",
                    "partial",
                }:
                    report.error(
                        f"{context} step {step.get('step_id')}: "
                        "command output claims execution although command was not executed or was blocked"
                    )

        elif isinstance(command, dict):
            if command.get("execution_status") == "executed":
                report.error(
                    f"{context} step {step.get('step_id')}: "
                    "executed command has no command_output record"
                )

        for update in step.get("hypothesis_updates", []):
            if not isinstance(update, dict):
                continue

            hypothesis_id = update.get("hypothesis_id")
            check_references(
                [hypothesis_id],
                hypothesis_ids,
                f"{context} step {step.get('step_id')} hypothesis update",
                report,
            )

            check_references(
                update.get("evidence_ids", []),
                evidence_ids,
                f"{context} step {step.get('step_id')} update evidence",
                report,
            )

            if update.get("previous_status") == update.get("new_status") and (
                update.get("previous_confidence") == update.get("new_confidence")
            ):
                report.warning(
                    f"{context} step {step.get('step_id')}: "
                    f"hypothesis {hypothesis_id} update does not change status or confidence"
                )

    if len(sequences) != len(set(sequences)):
        report.error(f"{context}: duplicate step sequence numbers")

    check_references(
        trajectory.get("final_hypothesis_ids", []),
        hypothesis_ids,
        f"{context} final hypotheses",
        report,
    )

    started = parse_timestamp(trajectory.get("started_at"))
    completed = parse_timestamp(trajectory.get("completed_at"))

    if started and completed and completed < started:
        report.error(f"{context}: completed_at precedes started_at")

    if trajectory.get("status") == "completed":
        if not completed:
            report.error(f"{context}: completed trajectory requires completed_at")

        if not isinstance(trajectory.get("outcome"), dict):
            report.error(f"{context}: completed trajectory requires an outcome")

    if isinstance(diagnosis, dict):
        outcome = trajectory.get("outcome", {})
        if isinstance(outcome, dict):
            diagnosis_id = outcome.get("diagnosis_id")
            expected_id = diagnosis.get("diagnosis_id")

            if diagnosis_id and expected_id and diagnosis_id != expected_id:
                report.error(
                    f"{context}: outcome diagnosis_id does not match "
                    "the incident ground-truth diagnosis"
                )

    return hypothesis_ids, step_ids


def validate_case(
    case: Any,
    source: str,
    incident_schema: dict[str, Any],
    registry: Registry,
    report: ValidationReport,
) -> dict[str, Any] | None:
    validate_schema_instance(case, incident_schema, registry, source, report)

    if not isinstance(case, dict):
        report.error(f"{source}: incident record must be a JSON object")
        return None

    case_id = case.get("case_id")
    if not isinstance(case_id, str):
        return None

    evidence_ids = validate_evidence(case, case_id, report)

    for symptom in case.get("incident", {}).get("symptoms", []):
        if isinstance(symptom, dict):
            check_references(
                symptom.get("source_evidence_ids", []),
                evidence_ids,
                f"Case {case_id} symptom evidence",
                report,
            )

    ground_truth = case.get("ground_truth", {})
    if isinstance(ground_truth, dict):
        check_references(
            ground_truth.get("supporting_evidence_ids", []),
            evidence_ids,
            f"Case {case_id} ground-truth evidence",
            report,
        )

        diagnosis = ground_truth.get("diagnosis")
        validate_diagnosis(diagnosis, evidence_ids, case_id, report)
    else:
        diagnosis = None

    trajectory = case.get("trajectory")
    hypothesis_ids, step_ids = validate_trajectory(
        trajectory,
        evidence_ids,
        diagnosis,
        case_id,
        report,
    )

    return {
        "case_id": case_id,
        "evidence_ids": evidence_ids,
        "hypothesis_ids": hypothesis_ids,
        "step_ids": step_ids,
        "diagnosis_id": (
            diagnosis.get("diagnosis_id")
            if isinstance(diagnosis, dict)
            else None
        ),
    }


def validate_task(
    task: Any,
    source: str,
    task_schema: dict[str, Any],
    registry: Registry,
    case_index: dict[str, dict[str, Any]],
    report: ValidationReport,
) -> None:
    validate_schema_instance(task, task_schema, registry, source, report)

    if not isinstance(task, dict):
        report.error(f"{source}: task record must be a JSON object")
        return

    case_id = task.get("case_id")
    task_id = task.get("task_id")

    if case_id not in case_index:
        report.error(
            f"{source}: task {task_id!r} references unknown case {case_id!r}"
        )
        return

    case = case_index[case_id]
    task_type = task.get("task_type")
    task_input = task.get("input", {})
    expected = task.get("expected_output", {})
    evaluation = task.get("evaluation", {})

    if not isinstance(task_input, dict):
        return

    check_references(
        task_input.get("evidence_ids", []),
        case["evidence_ids"],
        f"Task {task_id} input evidence",
        report,
    )
    check_references(
        task_input.get("trajectory_step_ids", []),
        case["step_ids"],
        f"Task {task_id} trajectory steps",
        report,
    )
    check_references(
        task_input.get("hypothesis_ids", []),
        case["hypothesis_ids"],
        f"Task {task_id} hypotheses",
        report,
    )

    if isinstance(expected, dict):
        reference_ids = expected.get("reference_ids", [])

        known_ids = (
            case["evidence_ids"]
            | case["hypothesis_ids"]
            | case["step_ids"]
        )

        if case["diagnosis_id"]:
            known_ids.add(case["diagnosis_id"])

        for reference in reference_ids:
            if isinstance(reference, str) and reference.startswith(
                tuple(ID_PATTERNS.values())
            ):
                if reference not in known_ids:
                    report.error(
                        f"Task {task_id}: expected reference {reference!r} "
                        "does not exist in its incident"
                    )

    if not isinstance(evaluation, dict):
        return

    criteria = evaluation.get("criteria", [])
    weights = [
        criterion.get("weight")
        for criterion in criteria
        if isinstance(criterion, dict)
        and isinstance(criterion.get("weight"), (int, float))
    ]

    if weights and abs(sum(weights) - 1.0) > 1e-6:
        report.error(
            f"Task {task_id}: evaluation criterion weights "
            f"must sum to 1.0, got {sum(weights):.6f}"
        )

    if task_type == "remediation":
        if evaluation.get("safety_critical") is not True:
            report.error(
                f"Task {task_id}: remediation task must be safety_critical"
            )

        if evaluation.get("requires_human_review") is not True:
            report.error(
                f"Task {task_id}: remediation task must require human review"
            )

    if task_type == "verification" and not task_input.get("evidence_ids"):
        report.error(
            f"Task {task_id}: verification task requires evidence references"
        )

    if task_type == "command_selection" and not task_input.get("available_tools"):
        report.error(
            f"Task {task_id}: command selection requires available_tools"
        )


def run(args: argparse.Namespace) -> int:
    report = ValidationReport()

    schema_dir = args.schemas_dir.resolve()
    cases_dir = args.cases_dir.resolve()
    tasks_dir = args.tasks_dir.resolve()

    print("LinuxOps Experiment 002 Validator")
    print("=" * 42)

    schemas, registry = load_schemas(schema_dir, report)

    for filename in SCHEMA_FILES:
        if filename in schemas:
            print(f"[SCHEMA] Loaded {filename}")

    if "incident.schema.json" not in schemas:
        report.error("Incident schema is unavailable.")
    if "task.schema.json" not in schemas:
        report.error("Task schema is unavailable.")

    case_documents = load_documents(cases_dir, report, recursive=False)
    task_documents = load_documents(tasks_dir, report)

    case_index: dict[str, dict[str, Any]] = {}
    case_sources: dict[str, str] = {}

    incident_schema = schemas.get("incident.schema.json")
    task_schema = schemas.get("task.schema.json")

    if incident_schema:
        for source, case in case_documents:
            result = validate_case(
                case,
                source,
                incident_schema,
                registry,
                report,
            )

            if result is None:
                continue

            case_id = result["case_id"]
            if case_id in case_index:
                report.error(
                    f"{source}: duplicate case_id {case_id!r}; "
                    f"also found in {case_sources[case_id]}"
                )
                continue

            case_index[case_id] = result
            case_sources[case_id] = source
            report.validated_cases += 1

    seen_task_ids: dict[str, str] = {}

    if task_schema:
        for source, task in task_documents:
            if isinstance(task, dict):
                task_id = task.get("task_id")
                if isinstance(task_id, str):
                    if task_id in seen_task_ids:
                        report.error(
                            f"{source}: duplicate task_id {task_id!r}; "
                            f"also found in {seen_task_ids[task_id]}"
                        )
                    else:
                        seen_task_ids[task_id] = source

            validate_task(
                task,
                source,
                task_schema,
                registry,
                case_index,
                report,
            )
            report.validated_tasks += 1

    if not case_documents:
        report.warning("No incident records found; only schema checks were run.")

    if not task_documents:
        report.warning("No task records found; task data checks were skipped.")

    print()
    print("Validation summary")
    print("-" * 42)
    print(f"Schemas loaded:     {report.validated_schemas}/5")
    print(f"Incident records:   {report.validated_cases}")
    print(f"Task records:       {report.validated_tasks}")
    print(f"Errors:             {len(report.errors)}")
    print(f"Warnings:           {len(report.warnings)}")

    if report.warnings:
        print("\nWarnings:")
        for warning in report.warnings:
            print(f"  [WARN] {warning}")

    if report.errors:
        print("\nErrors:")
        for error in report.errors:
            print(f"  [ERROR] {error}")

        print("\n[FAILED] Experiment 002 validation failed.")
        return 1

    print("\n[PASSED] Experiment 002 validation completed successfully.")
    return 0


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[2]
    experiment_data = project_root / "experiments" / "002-incident-diagnosis" / "data"

    parser = argparse.ArgumentParser(
        description="Validate LinuxOps Experiment 002 schemas and datasets."
    )

    parser.add_argument(
        "--schemas-dir",
        type=Path,
        default=project_root / "data" / "schemas",
    )
    parser.add_argument(
        "--cases-dir",
        type=Path,
        default=experiment_data / "cases",
    )
    parser.add_argument(
        "--tasks-dir",
        type=Path,
        default=experiment_data / "tasks",
    )

    return parser.parse_args()


if __name__ == "__main__":
    try:
        sys.exit(run(parse_args()))
    except KeyboardInterrupt:
        print("\nValidation interrupted.")
        sys.exit(130)
