
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
import yaml
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "evaluation" / "config.yaml"

SUPPORTED_EXTENSIONS = {
    ".txt", ".log", ".json", ".jsonl", ".csv",
    ".yaml", ".yml", ".conf", ".ini", ".md",
    ".out", ".err"
}

LOGGER = logging.getLogger("linuxops.evaluation")


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def load_config() -> dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Evaluation configuration must be a YAML object.")

    return config


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def load_incident(incident_dir: Path) -> dict[str, Any]:
    scenario_path = incident_dir / "scenario.md"
    evidence_dir = incident_dir / "evidence"

    if not scenario_path.is_file():
        raise FileNotFoundError(
            f"Missing scenario file: {scenario_path}"
        )

    if not evidence_dir.is_dir():
        raise FileNotFoundError(
            f"Missing evidence directory: {evidence_dir}"
        )

    scenario = scenario_path.read_text(encoding="utf-8")

    evidence_parts = []
    evidence_manifest = []

    evidence_files = sorted(
        path for path in evidence_dir.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not evidence_files:
        raise ValueError(
            f"No supported evidence files found in {evidence_dir}"
        )

    for path in evidence_files:
        relative_path = path.relative_to(incident_dir)
        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        evidence_parts.append(
            f"\n--- FILE: {relative_path} ---\n{content}\n"
        )

        evidence_manifest.append({
            "path": str(relative_path),
            "sha256": sha256_file(path),
            "size_bytes": path.stat().st_size,
        })

    return {
        "incident_id": incident_dir.name,
        "scenario": scenario,
        "evidence": "\n".join(evidence_parts),
        "evidence_manifest": evidence_manifest,
    }


def build_prompt(
    scenario: str,
    evidence: str,
    config: dict[str, Any],
) -> str:
    prompt_config = config["prompt"]

    system_instruction = prompt_config["system_instruction"]
    user_instruction = prompt_config["user_instruction"].format(
        scenario=scenario,
        evidence=evidence,
    )

    return (
        f"{system_instruction.strip()}\n\n"
        f"{user_instruction.strip()}\n\n"
        "Investigation response:\n"
    )


def load_tokenizer(model_id: str, revision: str | None):
    LOGGER.info("Loading tokenizer: %s", model_id)

    kwargs = {}
    if revision:
        kwargs["revision"] = revision

    tokenizer = AutoTokenizer.from_pretrained(
        model_id,
        **kwargs,
    )

    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    return tokenizer


def load_base_model(model_id: str, revision: str | None):
    LOGGER.info("Loading base model: %s", model_id)

    kwargs = {
        "torch_dtype": "auto",
        "device_map": "auto",
        "low_cpu_mem_usage": True,
    }

    if revision:
        kwargs["revision"] = revision

    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        **kwargs,
    )

    model.eval()
    return model


def load_finetuned_model(
    base_model_id: str,
    adapter_id: str,
    base_revision: str | None,
    adapter_revision: str | None,
):
    model = load_base_model(base_model_id, base_revision)

    LOGGER.info("Loading LoRA adapter: %s", adapter_id)

    adapter_kwargs = {}
    if adapter_revision:
        adapter_kwargs["revision"] = adapter_revision

    model = PeftModel.from_pretrained(
        model,
        adapter_id,
        is_trainable=False,
        **adapter_kwargs,
    )

    model.eval()
    return model


def get_input_device(model) -> torch.device:
    return model.get_input_embeddings().weight.device


def generate_response(
    model,
    tokenizer,
    prompt: str,
    inference_config: dict[str, Any],
) -> dict[str, Any]:
    max_input_tokens = int(
        inference_config["max_input_tokens"]
    )

    max_new_tokens = int(
        inference_config["max_new_tokens"]
    )

    encoded = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=max_input_tokens,
    )

    input_device = get_input_device(model)

    encoded = {
        key: value.to(input_device)
        for key, value in encoded.items()
    }

    input_tokens = int(encoded["input_ids"].shape[1])

    generation_kwargs = {
        "max_new_tokens": max_new_tokens,
        "do_sample": bool(inference_config["do_sample"]),
        "repetition_penalty": float(
            inference_config["repetition_penalty"]
        ),
        "pad_token_id": tokenizer.pad_token_id,
        "eos_token_id": tokenizer.eos_token_id,
    }

    if generation_kwargs["do_sample"]:
        generation_kwargs["temperature"] = max(
            float(inference_config["temperature"]),
            0.01,
        )

    with torch.inference_mode():
        output = model.generate(
            **encoded,
            **generation_kwargs,
        )

    generated_tokens = output[0][input_tokens:]

    response = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True,
    )

    return {
        "response": response.strip(),
        "input_tokens": input_tokens,
        "generated_tokens": int(generated_tokens.shape[0]),
    }


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def run_experiment(
    config: dict[str, Any],
    selected_incidents: list[str] | None,
    output_dir: Path,
) -> None:
    model_config = config["models"]
    inference_config = config["inference"]
    evaluation_config = config["evaluation"]

    incidents_root = ROOT / evaluation_config[
        "incidents_directory"
    ]

    if not incidents_root.is_dir():
        raise FileNotFoundError(
            f"Incident directory does not exist: {incidents_root}"
        )

    incident_dirs = sorted(
        path for path in incidents_root.iterdir()
        if path.is_dir()
    )

    if selected_incidents:
        selected = set(selected_incidents)
        incident_dirs = [
            path for path in incident_dirs
            if path.name in selected
        ]

        missing = selected - {path.name for path in incident_dirs}

        if missing:
            raise ValueError(
                f"Unknown incident IDs: {sorted(missing)}"
            )

    if not incident_dirs:
        raise ValueError("No incidents selected for evaluation.")

    base_config = model_config["base"]
    finetuned_config = model_config["finetuned"]

    base_id = base_config["name"]
    base_revision = base_config.get("revision")

    adapter_base_id = finetuned_config["base_model"]
    adapter_id = finetuned_config["adapter"]

    if adapter_base_id != base_id:
        raise ValueError(
            "The baseline and adapter must use the same base model."
        )

    tokenizer = load_tokenizer(base_id, base_revision)

    experiment_id = datetime.now(
        timezone.utc
    ).strftime("linuxops-%Y%m%dT%H%M%SZ")

    output_dir = output_dir / experiment_id
    output_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "experiment_id": experiment_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "base_model": base_id,
        "base_revision": base_revision,
        "adapter": adapter_id,
        "adapter_revision": finetuned_config.get(
            "adapter_revision"
        ),
        "hardware": {
            "platform": platform.platform(),
            "python": sys.version,
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "cuda_version": torch.version.cuda,
        },
        "inference": inference_config,
        "incidents": [],
    }

    save_json(output_dir / "experiment_metadata.json", metadata)

    LOGGER.info("Loading baseline model.")
    baseline_model = load_base_model(
        base_id,
        base_revision,
    )

    LOGGER.info("Loading fine-tuned model.")
    finetuned_model = load_finetuned_model(
        adapter_base_id,
        adapter_id,
        finetuned_config.get("base_revision"),
        finetuned_config.get("adapter_revision"),
    )

    try:
        for incident_dir in incident_dirs:
            LOGGER.info("Evaluating %s", incident_dir.name)

            incident = load_incident(incident_dir)

            prompt = build_prompt(
                incident["scenario"],
                incident["evidence"],
                config,
            )

            prompt_hash = hashlib.sha256(
                prompt.encode("utf-8")
            ).hexdigest()

            baseline_result = generate_response(
                baseline_model,
                tokenizer,
                prompt,
                inference_config,
            )

            finetuned_result = generate_response(
                finetuned_model,
                tokenizer,
                prompt,
                inference_config,
            )

            result = {
                "incident_id": incident["incident_id"],
                "prompt_sha256": prompt_hash,
                "evidence_manifest": incident[
                    "evidence_manifest"
                ],
                "baseline": baseline_result,
                "finetuned": finetuned_result,
            }

            save_json(
                output_dir / "incidents" /
                f"{incident['incident_id']}.json",
                result,
            )

            metadata["incidents"].append({
                "incident_id": incident["incident_id"],
                "prompt_sha256": prompt_hash,
                "evidence_manifest": incident[
                    "evidence_manifest"
                ],
            })

            save_json(
                output_dir / "experiment_metadata.json",
                metadata,
            )

            LOGGER.info(
                "Saved comparison for %s",
                incident["incident_id"],
            )

    finally:
        del baseline_model
        del finetuned_model

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    LOGGER.info("Experiment completed: %s", output_dir)


def main() -> None:
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Compare base and fine-tuned LinuxOps models."
    )

    parser.add_argument(
        "--incident",
        nargs="+",
        help="Incident IDs to evaluate. Defaults to all incidents.",
    )

    parser.add_argument(
        "--output-dir",
        default="evaluation/results",
        help="Directory in which experiment results are saved.",
    )

    args = parser.parse_args()

    config = load_config()

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir

    run_experiment(
        config=config,
        selected_incidents=args.incident,
        output_dir=output_dir,
    )


if __name__ == "__main__":
    main()
