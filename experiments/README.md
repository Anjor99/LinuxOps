# LinuxOps Experiments

This directory contains the project's research experiments, organized by experiment ID.

## Experiment Naming

Experiments follow this convention:

`NNN-short-description`

Examples:
- `001-telemetry-classification`
- `002-incident-diagnosis`

Experiment IDs are permanent. Completed experiments must not be overwritten or repurposed.

## Experiment Lifecycle

Each experiment should document:

1. Research objective
2. Hypothesis
3. Dataset and provenance
4. Dataset preparation methodology
5. Model and configuration
6. Training methodology, if applicable
7. Evaluation methodology
8. Results
9. Error analysis
10. Limitations and conclusions

## Artifact Management

Large datasets, model weights and checkpoints should not be committed directly to Git.

Each experiment should maintain manifests recording:
- Artifact name
- Artifact type
- Storage location
- File size
- SHA-256 checksum
- Version or provenance
- Availability status

Documentation, configurations, metadata and lightweight evaluation reports should be version-controlled.

## Reproducibility

Every experiment should preserve sufficient information to understand and reproduce its methodology.

Record software versions, random seeds, dataset versions, model identifiers, training parameters and evaluation settings where available.

## Research Integrity

- Never present platform-reported metrics as independently verified results.
- Never claim classification accuracy as root-cause diagnosis accuracy.
- Clearly distinguish observations, hypotheses and confirmed causes.
- Document unresolved data-quality issues.
- Keep training, validation and test data separated.
- Do not modify completed experiment artifacts without documenting a new version.