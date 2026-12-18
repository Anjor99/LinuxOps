# Experiment 002 — Evidence-Grounded Linux Incident Diagnosis

**Status:** Planning and dataset design  
**Experiment ID:** 002  
**Category:** Multi-step Linux incident diagnosis and investigation  
**Parent project:** LinuxOps

## 1. Objective

Investigate whether a compact 3B–8B language model can perform useful, evidence-grounded Linux incident diagnosis.

Unlike Experiment 001, which performed binary failure-label classification, this experiment focuses on iterative investigation, hypothesis generation, evidence interpretation, root-cause identification, safe remediation and verification.

## 2. Research Question

Can a compact language model investigate Linux incidents using available system evidence, identify likely root causes, recognize missing evidence, recommend useful diagnostic commands and produce safe, verifiable remediation steps?

## 3. Scope

The intended investigation workflow is:

1. Receive an incident description and initial system evidence.
2. Generate plausible root-cause hypotheses.
3. Rank hypotheses using available evidence.
4. Identify missing evidence and select diagnostic commands.
5. Interpret command outputs and update hypotheses.
6. Produce a root-cause diagnosis with supporting evidence.
7. Recommend safe, conditional remediation.
8. Verify the outcome and report unresolved uncertainty.

## 4. Initial Incident Categories

- CPU saturation and process contention
- Memory exhaustion and swap pressure
- Disk capacity and inode exhaustion
- Disk I/O contention
- Service crashes and startup failures
- Network connectivity and DNS failures
- Runaway and blocked processes
- File descriptor exhaustion
- Permission and configuration errors

These categories are initial coverage targets, not a finalized dataset distribution.

## 5. Dataset Design Principles

Each incident should represent an investigation case rather than a single telemetry row.

The dataset should capture:

- Incident identity and environment
- Initial symptoms
- System state and telemetry
- Relevant logs
- Known fault or root cause
- Evidence supporting or contradicting hypotheses
- Diagnostic commands and their outputs
- Investigation trajectory
- Final diagnosis and confidence
- Remediation conditions and safety constraints
- Verification procedure and outcome
- Source provenance and ground-truth verification

The canonical dataset format is JSONL. Supporting CSV files and metadata may be provided for analysis.

## 6. Ground Truth and Provenance

Ground truth must be traceable to a verified source.

Potential sources include:

- Controlled Linux fault-injection experiments
- LogHub datasets
- RCAEval and related root-cause-analysis benchmarks
- Existing Linux telemetry datasets where their labels are appropriate

Source licenses, collection methods, limitations and label semantics must be documented.

A symptom must not automatically be treated as a root cause. Correlation must not be presented as proof of causation.

## 7. Evaluation Plan

The evaluation should compare a base model with a fine-tuned model using the same held-out incident cases.

Candidate metrics:

- Top-1 root-cause accuracy
- Top-3 root-cause recall
- Evidence grounding and precision
- Diagnostic command utility
- Hypothesis ranking quality
- Uncertainty calibration
- Unsupported-claim rate
- Unsafe-action rate
- Verification correctness
- Inference latency and memory requirements

Splits must prevent leakage across related incidents, machines and experiment runs.

## 8. Experiment Boundaries

- Experiment 001 remains a preliminary telemetry classification experiment.
- Experiment 002 is the primary incident-diagnosis research direction.
- No training begins until dataset construction and evaluation design are sufficiently mature.
- No paid training runs or credits are used without explicit approval.
- No destructive remediation is executed automatically.
- All dataset sources and model artifacts must have documented provenance.

## 9. Deliverables

1. Incident diagnosis dataset and documented schema
2. Reproducible dataset construction and validation pipeline
3. Base-model and fine-tuned-model evaluation
4. Training configuration and reproducible training pipeline
5. Model artifact and model card
6. Interactive LinuxOps investigation demo
7. Technical research report

## 10. Current Status

**Current phase:** Dataset research and schema design.

No Experiment 002 training run has been conducted.

**Immediate next steps:**

1. Research and assess candidate datasets.
2. Define the canonical incident schema.
3. Establish ground-truth and evidence-quality requirements.
4. Design incident collection and validation procedures.
5. Construct a small pilot dataset before scaling.