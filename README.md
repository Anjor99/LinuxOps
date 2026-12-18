# LinuxOps

**Evidence-Grounded Linux Incident Diagnosis Using Compact Language Models**

LinuxOps is a research and engineering project exploring whether compact language models (3B–8B parameters) can perform reliable, evidence-grounded Linux incident diagnosis.

Rather than treating incident diagnosis as a binary classification problem, LinuxOps investigates how language models can interpret system telemetry, correlate logs and operational evidence, identify plausible root causes, request additional diagnostic information, and recommend safe remediation.

The ultimate goal is to build an end-to-end Linux incident investigation system that reasons from available evidence instead of generating unsupported conclusions.

## Research Objective

**Primary Research Question:**

Can a compact, fine-tuned 3B–8B parameter language model perform useful evidence-grounded Linux incident diagnosis and multi-step investigation?

The system aims to:

- Interpret reported Linux incidents and their symptoms.
- Analyze system telemetry, logs, processes and resource utilization.
- Correlate multiple sources of operational evidence.
- Identify and rank plausible root causes.
- Distinguish confirmed facts, hypotheses and unknowns.
- Recognize insufficient evidence and request additional diagnostics.
- Recommend appropriate diagnostic commands.
- Interpret command outputs and refine its hypotheses.
- Recommend safe, conditional remediation.
- Verify whether remediation resolves the incident.

## Research Approach

LinuxOps follows an evidence-driven investigation loop:

```text
Incident Report
      |
      v
Initial Evidence Collection
      |
      v
Evidence Interpretation
      |
      v
Hypothesis Generation
      |
      v
Missing Evidence Identification
      |
      v
Diagnostic Command Selection
      |
      v
Command Output Analysis
      |
      v
Diagnosis Refinement
      |
      v
Root Cause Identification
      |
      v
Safe Remediation
      |
      v
Resolution Verification
```

The investigation may iterate through evidence collection and hypothesis refinement multiple times.

The system must not treat correlations, telemetry anomalies or suspicious log entries as independently confirmed root causes.

## Dataset Strategy

LinuxOps will investigate multiple data sources:

| Source | Intended contribution |
|---|---|
| NGcpu | Linux telemetry and failure patterns |
| LogHub | System and application log interpretation |
| RCAEval | Root-cause reasoning research and benchmark insights |
| Controlled Linux Fault Injection | Reproducible incidents with verified ground truth |

Controlled fault injection will be a major component of dataset development.

Each incident should capture its environment, injected fault, initial symptoms, telemetry, logs, diagnostic commands, command outputs, investigation trajectory, confirmed cause, remediation and verification result.

All external datasets and derived artifacts will be subject to provenance, licensing and redistribution checks.

## Model Development

The target model family is approximately 3B–8B parameters.

Candidate families include:

- Qwen
- Gemma
- Phi

Model selection will be based on experimental evaluation rather than popularity alone.

Relevant criteria include:

- Root-cause diagnosis quality.
- Evidence grounding.
- Multi-turn investigation.
- Structured output reliability.
- Uncertainty handling.
- Inference requirements.
- Fine-tuning compatibility.
- Licensing and redistribution conditions.

Fine-tuning will begin only after dataset construction and benchmark design are sufficiently mature.

## Experiments

### Experiment 001 — Telemetry Failure Classification

Status: Completed preliminary experiment.

This experiment used the `jrcampos/linux-ofp-dataset` dataset to investigate telemetry-based failure classification.

Key characteristics:

- 614 original telemetry columns.
- 55 selected features.
- 120,196 successfully parsed records.
- Group-aware stratified data splitting.
- LoRA adaptation using `google/gemma-4-31B-it`.
- Training performed using Adaption SDK 0.21.0.

The training platform reported a baseline win rate of 28% and an adapted win rate of 72%.

These are platform-reported results and must not be interpreted as independently measured root-cause diagnosis accuracy.

**Important limitation:** The dataset's injected fault labels do not independently establish observed root causes. Experiment 001 is therefore a telemetry classification experiment, not a completed Linux incident diagnosis system.

Its datasets, training artifacts, configuration and results will be preserved separately.

### Experiment 002 — Evidence-Grounded Incident Diagnosis

Planned research experiment.

This experiment will focus on actual incident diagnosis, evidence interpretation, multi-turn investigation and verified root causes.

It will use a separately constructed dataset and held-out benchmark.

## Evaluation

The benchmark will evaluate:

| Dimension | Evaluation metric |
|---|---|
| Root-cause diagnosis | Top-1 accuracy |
| Candidate diagnosis | Top-3 recall |
| Evidence reasoning | Evidence precision and grounding |
| Investigation | Diagnostic command utility |
| Uncertainty | Calibration and unsupported-claim rate |
| Safety | Unsafe-action rate |
| Efficiency | Latency, memory and model size |
| Generalization | Performance on unseen incidents and environments |

Evaluation will compare base and fine-tuned models under consistent conditions.

Incident-level and environment-level separation will be used to reduce data leakage.

## Project Deliverables

1. **GitHub Repository:** Source code, documentation, tests and reproducibility instructions.
2. **Kaggle Dataset:** Versioned incident diagnosis dataset and benchmark.
3. **Hugging Face Model:** Fine-tuned model or LoRA adapter with model card.
4. **Evaluation Report:** Baseline comparisons, quantitative results and error analysis.
5. **Training Pipeline:** Reproducible data preparation, fine-tuning and evaluation.
6. **LinuxOps Demo:** Interactive incident investigation and diagnosis.
7. **Technical Research Report:** Methodology, experiments, results and limitations.

## Repository Structure

```text
LinuxOps/
├── configs/
├── data/
│   ├── schemas/
│   └── sources.md
├── linuxops/
│   ├── data/
│   ├── diagnosis/
│   ├── evidence/
│   ├── tools/
│   ├── safety/
│   └── inference/
├── scripts/
├── experiments/
│   ├── 001-telemetry-classification/
│   └── 002-incident-diagnosis/
├── evaluations/
├── notebooks/
├── demo/
├── docs/
├── examples/
└── tests/
```

## Research Principles

- Evidence before conclusions.
- Verified ground truth over assumed labels.
- Explicit uncertainty rather than fabricated confidence.
- Safe diagnostic and remediation procedures.
- Reproducible experiments.
- Transparent evaluation and error analysis.
- Clear separation between preliminary results and validated capabilities.

## Current Status

**Phase 0 — Foundation and Preservation**

Establishing the repository, documenting preliminary experiments and preserving existing artifacts.

Subsequent phases will cover dataset research, incident schema design, dataset construction, model selection, training, evaluation and publication.

See [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) for project progress.

## License

License and dataset redistribution terms will be established after reviewing the applicable source licenses and publication requirements.