# LinuxOps — Project Status

**Project:** LinuxOps
**Research objective:** Evidence-Grounded Linux Incident Diagnosis
**Current phase:** Phase 0 — Foundation and Preservation

## Overall Progress

| Phase | Description | Status |
|---|---|---|
| 0 | Foundation and preservation | In progress |
| 1 | Dataset research | Pending |
| 2 | Dataset design | Pending |
| 3 | Dataset construction | Pending |
| 4 | Model selection | Pending |
| 5 | Training pipeline | Pending |
| 6 | LinuxOps demo | Pending |
| 7 | Publication and research | Pending |

## Existing Experiments

### Experiment 001 — Telemetry Failure Classification

Status: Training completed.

- Dataset: jrcampos/linux-ofp-dataset
- Parsed records: 120,196
- Selected features: 55
- Base model: google/gemma-4-31B-it
- Training method: LoRA
- Training platform: Adaption SDK 0.21.0
- Training run ID: 32a618c0-9987-498b-acf2-b85f7d6ef0bd

The platform reported a baseline win rate of 28% and adapted win rate of 72%.

These results are not independently verified root-cause diagnosis metrics.

Preservation and documentation are pending.

### Experiment 002 — Incident Diagnosis

Status: Not started.

Objective: Investigate evidence-grounded Linux incident diagnosis using a separately constructed dataset and benchmark.

## Frozen Project Decisions

1. The end-to-end incident diagnosis objective remains unchanged.
2. The seven project deliverables remain in scope.
3. Experiment 001 must be preserved.
4. Experiment 002 must be independently tracked.
5. No new model training until dataset and evaluation design are ready.
6. No paid training or deployment without explicit approval.
7. Root causes must be supported by verified evidence.

## Current Next Actions

- [ ] Complete repository documentation.
- [ ] Document Experiment 001.
- [ ] Inventory and checksum existing artifacts.
- [ ] Verify Git ignore rules.
- [ ] Commit the project foundation.

## Decision Log

Decisions affecting research methodology, architecture, datasets and models should be recorded here or in a dedicated decision record under `docs/decisions/`.