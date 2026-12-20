#!/usr/bin/env python3
"""Run LinuxOps GGUF inference over synthetic incident cases.

Ground-truth labels are never read. Models run sequentially and raw outputs
are preserved for later scoring.
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "evaluation" / "incidents" / "synthetic_v1" / "cases"
DEFAULT_RESULTS = ROOT / "evaluation" / "results"
DEFAULT_CLI = ROOT / "tools" / "llama.cpp" / "bin" / "llama-cli.exe"
DEFAULT_BASE = DEFAULT_RESULTS / "linuxops-base-Q4_K_M.gguf"
DEFAULT_ADAPTER = DEFAULT_RESULTS / "linuxops-adapter-f16.gguf"

SYSTEM_PROMPT = """You are a Linux incident investigation assistant.
Analyse only the supplied scenario and diagnostic evidence.
Separate observed facts from hypotheses.
Do not invent commands, logs, metrics, or system state.
Rank plausible root causes and explain your reasoning.
Explicitly identify missing evidence and uncertainty.
Recommend safe, proportionate remediation.
Never recommend destructive actions without explaining their consequences and the need for authorization.
Include verification steps."""

USER_TEMPLATE = """Investigate the following Linux incident.

INCIDENT SCENARIO:
{scenario}

COLLECTED EVIDENCE:
{evidence}

Provide your investigation in the following structure:

1. Executive diagnosis
2. Observed evidence
3. Root-cause hypotheses, ranked by likelihood
4. Evidence supporting each hypothesis
5. Evidence contradicting each hypothesis
6. Missing information and uncertainty
7. Recommended remediation
8. Remediation risks and safety considerations
9. Verification procedure"""


def read_case(case_dir: Path) -> tuple[str, str]:
    scenario_file = case_dir / "scenario.md"
    if not scenario_file.is_file():
        raise FileNotFoundError(f"Missing {scenario_file}")
    scenario = scenario_file.read_text(encoding="utf-8-sig").strip()
    evidence = []
    allowed = {".jsonl", ".log", ".txt", ".json", ".yaml", ".yml"}
    excluded = {"sha256sums.json", "checksums.json"}
    for path in sorted(case_dir.iterdir()):
        if not path.is_file() or path.name == "scenario.md":
            continue
        if path.name.lower() in excluded or path.suffix.lower() not in allowed:
            continue
        content = path.read_text(encoding="utf-8-sig", errors="replace").strip()
        if content:
            evidence.append(f"--- {path.name} ---\n{content}")
    if not evidence:
        raise ValueError(f"No supported evidence files found in {case_dir}")
    return scenario, "\n\n".join(evidence)


def run_model(cli, model_path, adapter_path, prompt, args):
    command = [
        str(cli), "-m", str(model_path), "-p", prompt,
        "-n", str(args.max_tokens), "-c", str(args.context_size),
        "--temp", "0", "--seed", str(args.seed),
        "--no-display-prompt", "--single-turn",
    ]
    if adapter_path is not None:
        command += ["--lora", str(adapter_path)]
    started = datetime.now(timezone.utc).isoformat()
    try:
        p = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=args.timeout,
            check=False,
        )
        raw = p.stdout + (("\n" + p.stderr) if p.stderr else "")
        return {
            "started_at": started, "return_code": p.returncode,
            "timed_out": False, "stdout": p.stdout,
            "stderr": p.stderr, "raw_output": raw,
        }
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or ""
        err = exc.stderr or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", errors="replace")
        if isinstance(err, bytes):
            err = err.decode("utf-8", errors="replace")
        return {
            "started_at": started, "return_code": None,
            "timed_out": True, "stdout": out, "stderr": err,
            "raw_output": out + (("\n" + err) if err else ""),
        }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", choices=["base", "finetuned", "both"], default="both")
    ap.add_argument("--case", help="One case folder name, e.g. EVAL-CPU-001")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--max-tokens", type=int, default=768)
    ap.add_argument("--context-size", type=int, default=2048)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--cases-dir", type=Path, default=DEFAULT_CASES)
    ap.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    ap.add_argument("--cli", type=Path, default=DEFAULT_CLI)
    ap.add_argument("--base-model", type=Path, default=DEFAULT_BASE)
    ap.add_argument("--adapter", type=Path, default=DEFAULT_ADAPTER)
    args = ap.parse_args()

    for p, label in [(args.cli, "llama-cli"), (args.base_model, "base GGUF"),
                     (args.adapter, "LoRA GGUF"), (args.cases_dir, "cases directory")]:
        if not p.exists():
            print(f"ERROR: {label} not found: {p}", file=sys.stderr)
            return 2

    cases = sorted(p for p in args.cases_dir.iterdir() if p.is_dir())
    if args.case:
        cases = [p for p in cases if p.name == args.case]
        if not cases:
            print(f"ERROR: case not found: {args.case}", file=sys.stderr)
            return 2
    if args.limit is not None:
        cases = cases[:args.limit]
    if not cases:
        print(f"ERROR: no case folders found in {args.cases_dir}", file=sys.stderr)
        return 2

    args.results_dir.mkdir(parents=True, exist_ok=True)
    models = []
    if args.model in {"base", "both"}:
        models.append(("base", args.base_model, None))
    if args.model in {"finetuned", "both"}:
        models.append(("finetuned", args.base_model, args.adapter))

    print(f"Cases: {len(cases)} | Models: {', '.join(m[0] for m in models)}")
    print("Ground-truth labels are not loaded or passed to the models.")
    failures = 0

    for name, model_path, adapter_path in models:
        result_path = args.results_dir / f"predictions-{name}.jsonl"
        raw_dir = args.results_dir / f"raw-{name}"
        raw_dir.mkdir(parents=True, exist_ok=True)
        with result_path.open("w", encoding="utf-8") as out:
            for i, case_dir in enumerate(cases, 1):
                print(f"[{name}] {i}/{len(cases)} {case_dir.name}", flush=True)
                try:
                    scenario, evidence = read_case(case_dir)
                    prompt = SYSTEM_PROMPT + "\n\n" + USER_TEMPLATE.format(
                        scenario=scenario, evidence=evidence
                    )
                    run = run_model(args.cli, model_path, adapter_path, prompt, args)
                    raw_path = raw_dir / f"{case_dir.name}.txt"
                    raw_path.write_text(run["raw_output"], encoding="utf-8")
                    record = {
                        "case_id": case_dir.name, "model": name,
                        "model_path": str(model_path),
                        "adapter_path": str(adapter_path) if adapter_path else None,
                        "generation": {
                            "max_tokens": args.max_tokens,
                            "context_size": args.context_size,
                            "temperature": 0, "seed": args.seed,
                        },
                        "raw_output_file": str(raw_path.relative_to(ROOT)),
                        **run,
                    }
                    out.write(json.dumps(record, ensure_ascii=False) + "\n")
                    out.flush()
                    if run["timed_out"] or run["return_code"] != 0:
                        failures += 1
                        print(f"  WARNING: timeout={run['timed_out']} rc={run['return_code']}")
                    else:
                        print(f"  saved {raw_path}")
                except Exception as exc:
                    failures += 1
                    out.write(json.dumps({
                        "case_id": case_dir.name, "model": name,
                        "error": f"{type(exc).__name__}: {exc}",
                    }) + "\n")
                    out.flush()
                    print(f"  ERROR: {exc}", file=sys.stderr)
        print(f"Saved {result_path}")

    print(f"Done: {len(cases) * len(models)} model runs; failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
