
"""Load and release LinuxOps evaluation models.

Supports:
- Qwen base model
- Qwen base model with a PEFT LoRA adapter
- Sequential model evaluation to reduce memory pressure
"""

from __future__ import annotations

import gc
import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class LoadedModel:
    """Container for a loaded model and its tokenizer."""

    model: Any
    tokenizer: Any
    name: str
    device: str


def get_runtime():
    """Detect available inference hardware and select a model dtype."""
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError(
            "PyTorch is missing. Install it with: pip install torch"
        ) from exc

    if torch.cuda.is_available():
        device = "cuda"
        dtype = torch.float16
        logger.info("CUDA detected: %s", torch.cuda.get_device_name(0))
    else:
        device = "cpu"
        dtype = torch.float16
        logger.warning(
            "CUDA is unavailable. CPU float16 inference may be slow."
        )

    return torch, device, dtype


def _load_tokenizer(model_id: str, revision: str | None = None):
    """Load the tokenizer associated with the base model."""
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        model_id,
        revision=revision,
        trust_remote_code=False,
    )

    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    tokenizer.padding_side = "left"

    return tokenizer


def _load_base_weights(
    model_id: str,
    revision: str | None,
    dtype,
    device: str,
):
    """Load base model weights onto the selected device."""
    from transformers import AutoModelForCausalLM

    logger.info("Loading model weights: %s", model_id)

    # Accelerate handles placement without requiring a second
    # full-sized model copy during GPU loading.
    device_map = "auto" if device == "cuda" else {"": "cpu"}

    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        revision=revision,
        torch_dtype=dtype,
        device_map=device_map,
        low_cpu_mem_usage=True,
        trust_remote_code=False,
    )

    model.eval()
    model.config.use_cache = True

    return model


def load_base_model(config: dict) -> LoadedModel:
    """Load the original Qwen base model."""
    torch, device, dtype = get_runtime()

    model_config = config["models"]["base"]
    model_id = model_config["name"]
    revision = model_config.get("revision")

    logger.info("Loading baseline model")

    tokenizer = _load_tokenizer(model_id, revision)
    model = _load_base_weights(
        model_id=model_id,
        revision=revision,
        dtype=dtype,
        device=device,
    )

    return LoadedModel(
        model=model,
        tokenizer=tokenizer,
        name="base",
        device=device,
    )


def load_adapter_model(config: dict) -> LoadedModel:
    """Load the base model and attach the trained LoRA adapter."""
    torch, device, dtype = get_runtime()

    model_config = config["models"]["finetuned"]

    base_model_id = model_config["base_model"]
    base_revision = model_config.get("base_revision")
    adapter_id = model_config["adapter"]
    adapter_revision = model_config.get("adapter_revision")

    logger.info("Loading adapter evaluation model")
    logger.info("Base model: %s", base_model_id)
    logger.info("LoRA adapter: %s", adapter_id)

    tokenizer = _load_tokenizer(
        base_model_id,
        base_revision,
    )

    base_model = _load_base_weights(
        model_id=base_model_id,
        revision=base_revision,
        dtype=dtype,
        device=device,
    )

    try:
        from peft import PeftModel

        logger.info("Attaching LoRA adapter")

        model = PeftModel.from_pretrained(
            base_model,
            adapter_id,
            revision=adapter_revision,
            is_trainable=False,
        )

        model.eval()
        model.config.use_cache = True

    except Exception:
        del base_model
        del tokenizer
        gc.collect()

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        logger.exception("Failed to load LoRA adapter")
        raise

    return LoadedModel(
        model=model,
        tokenizer=tokenizer,
        name="finetuned",
        device=device,
    )


def unload_model(loaded: LoadedModel) -> None:
    """Release model and tokenizer references and clear unused memory."""
    torch, _, _ = get_runtime()

    if loaded.model is not None:
        del loaded.model
        loaded.model = None

    if loaded.tokenizer is not None:
        del loaded.tokenizer
        loaded.tokenizer = None

    gc.collect()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()

    logger.info("Released model: %s", loaded.name)
