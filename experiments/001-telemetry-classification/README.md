# Experiment 001 — Telemetry Failure Classification

**Status:** Training completed
**Experiment ID:** 001
**Category:** Preliminary telemetry-based failure classification
**Dataset:** `jrcampos/linux-ofp-dataset`

## 1. Objective

The objective of this preliminary experiment was to investigate whether parameter-efficient fine-tuning could improve a language model's ability to interpret Linux system telemetry and distinguish records associated with injected failure labels.

This experiment served as an initial investigation into applying language models to Linux operational data.

It was not designed to establish verified root-cause diagnosis capability.

## 2. Dataset

**Source:** [jrcampos/linux-ofp-dataset](https://github.com/jrcampos/linux-ofp-dataset)

### Source files

The experiment used the NGcpu dataset:

- `data/v1-NGcpu/v1-NGcpu/v1-NGcpu.data.txt`
- `data/v1-NGcpu/v1-NGcpu/v1-NGcpu.headers.txt`

### Dataset characteristics

| Property | Value |
|---|---:|
| Original columns | 614 |
| Selected features | 55 |
| Approximate original records | 121,989 |
| Successfully parsed records | 120,196 |
| Unresolved record discrepancy | 1,793 |

The selected telemetry features covered Linux operational information, including:

- CPU utilization
- Memory utilization
- System load
- Process information
- Disk utilization
- Disk I/O
- Network activity
- Swap utilization

### Data parsing

The parser successfully processed 120,196 records.

A discrepancy of 1,793 records between the approximate source record count and successfully parsed records remains unresolved.

This discrepancy must be investigated before claiming complete source-data coverage.

## 3. Label Interpretation

Positive failure labels were identified using the following codes:

`{2, 3, 4, 5, 7}`

Special-only codes 8 and 9 were excluded.

An important distinction:

The `Fault` field represents an injected fault code. It does not necessarily establish an independently observed root cause.

Likewise, the absence of a positive failure label does not establish that the system is healthy.

These limitations must be considered when interpreting the experiment's results.

## 4. Dataset Preparation

The prepared dataset was divided into three JSONL files:

```text
prepared/
├── train.jsonl
├── validation.jsonl
├── test.jsonl
└── report.json
```

### Split methodology

The provisional grouping strategy extracted group identifiers using:

`run-\d+-(\d+)`

The splitting procedure used:

- `StratifiedGroupKFold`
- 10 splits
- Random seed: 42

The first fold was used for testing, the second for validation, and the remaining folds for training.

Training negatives were downsampled to a maximum 3:1 negative-to-positive ratio.

### Resulting dataset

| Split | Records |
|---|---:|
| Training | 12,048 |
| Validation | 11,834 |
| Test | 12,724 |
| Total | 36,606 |

### Class distribution

| Split | Positive prevalence |
|---|---:|
| Training | 25% |
| Validation | ~3.19% |
| Test | ~3.65% |

Training prevalence differs substantially from validation and test prevalence because of negative downsampling.

Consequently, training-distribution metrics should not be interpreted as representative of the original dataset distribution.

The grouping methodology is provisional and requires further validation against the original experiment implementation.

## 5. Model and Training

### Base model

`google/gemma-4-31B-it`

### Training platform

Adaption SDK 0.21.0

### Training configuration

| Parameter | Value |
|---|---|
| Fine-tuning method | LoRA |
| Epochs | 1 |
| Learning rate | 0.0001 |
| Batch size | Platform-configured maximum |
| LoRA rank | 8 |
| LoRA alpha | 8 |
| LoRA dropout | 0 |
| Target modules | `q_proj`, `v_proj` |

### Training run

**Run ID:**

`32a618c0-9987-498b-acf2-b85f7d6ef0bd`

**Status:** Succeeded

### Platform-reported results

| Metric | Result |
|---|---:|
| Baseline win rate | 28% |
| Adapted win rate | 72% |
| Reported relative gain | 72.3% |

These metrics were reported by the training platform.

The independent evaluation methodology, sample size and statistical uncertainty associated with these results have not yet been established.

They must not be presented as independently measured classification accuracy or root-cause diagnosis accuracy.

## 6. Model Artifacts

The downloaded adapter is stored separately from the base model.

**Artifact directory:**

`artifacts/linuxops-gemma4-31b-lora`

The extracted artifact includes:

```text
linuxops-gemma4-31b-lora/
├── adapter_model.safetensors
├── adapter_config.json
├── config.json
├── tokenizer.json
├── tokenizer_config.json
├── chat_template.jinja
├── trainer_state.json
└── README.md
```

### Adapter configuration

| Property | Value |
|---|---|
| Base model | `google/gemma-4-31B-it` |
| Architecture | `Gemma4ForConditionalGeneration` |
| LoRA rank | 8 |
| LoRA alpha | 8 |
| Target modules | `q_proj`, `v_proj` |

**Important:** This directory contains a LoRA adapter, not the complete base model.

The base model is required for adapter-based inference.

## 7. Limitations

This experiment has several important limitations.

1. **Classification versus diagnosis:** The experiment investigates telemetry-based failure classification rather than multi-step incident diagnosis.

2. **Injected fault labels:** The `Fault` field does not necessarily establish an observed root cause.

3. **Unresolved parsing discrepancy:** 1,793 records remain unaccounted for.

4. **Class imbalance:** Training data was downsampled, producing a different positive prevalence from validation and test data.

5. **Platform-reported metrics:** The reported win rate improvement has not been independently reproduced.

6. **No investigation trajectories:** The dataset does not provide verified multi-turn diagnostic command and response sequences.

7. **No verified remediation:** The experiment does not establish whether a recommended remediation resolves an incident.

## 8. Conclusions

Experiment 001 established a preliminary workflow for preparing Linux telemetry data and applying LoRA adaptation to a language model.

It provides useful groundwork for subsequent LinuxOps research in:

- Telemetry interpretation
- Dataset preparation
- Model adaptation
- Experiment tracking
- Artifact management

However, it does not answer the primary LinuxOps research question.

A separate dataset containing incident symptoms, multiple evidence sources, diagnostic investigation trajectories and verified root causes is required.

## 9. Relationship to Experiment 002

Experiment 002 will investigate evidence-grounded Linux incident diagnosis.

It will be developed independently, with:

- A redesigned incident-level dataset.
- Controlled Linux fault-injection scenarios.
- Verified ground-truth causes.
- Multi-turn investigation trajectories.
- A dedicated held-out benchmark.
- Independent baseline and fine-tuned model evaluation.

Experiment 001 will remain preserved as a preliminary research experiment.

## 10. Preservation

The following artifacts must be retained:

- Original source-data references.
- Prepared training, validation and test datasets.
- Dataset preparation report.
- Original training configuration.
- Training run identifier.
- Downloaded LoRA adapter.
- Adapter configuration and tokenizer files.
- Training platform results.

No artifacts from this experiment should be overwritten by subsequent experiments.