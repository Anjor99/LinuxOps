
# LinuxOps Independent Evaluation Methodology

## 1. Research Question

Does domain-specific SFT with LoRA improve Qwen3-4B's ability to investigate Linux incidents?

## 2. Experimental Conditions

Two configurations are compared:

### Baseline
Original Qwen3-4B-Base.

### Fine-Tuned
Qwen3-4B-Base with the LinuxOps LoRA adapter.

The base model must be identical between configurations.

## 3. Evaluation Data

Evaluation incidents are collected independently through Linux virtual machine experiments.

The evaluation dataset must not reuse training examples.

Each incident contains:

- A scenario description.
- Raw diagnostic evidence.
- Independently established ground truth.

Original evidence files should remain unchanged.

## 4. Input Control

Both models receive the same:

- Incident scenario.
- Evidence contents.
- Investigation instructions.
- Generation configuration.

The prompt hash and evidence hashes are recorded for reproducibility.

Ground truth must not be included in model input.

## 5. Evaluation Dimensions

Responses are scored on:

1. Root-cause correctness.
2. Evidence grounding.
3. Hypothesis ranking.
4. Uncertainty handling.
5. Remediation safety.
6. Verification quality.

The full scoring rubric is documented in `metrics/rubric.md`.

## 6. Evaluation Procedure

For each incident:

1. Load the scenario and evidence.
2. Construct the investigation prompt.
3. Generate the baseline response.
4. Generate the fine-tuned response.
5. Save both responses.
6. Score responses against the independently established ground truth.
7. Record safety and evidence-related failure flags.

## 7. Analysis

Report:

- Average score by model.
- Average score by evaluation dimension.
- Per-incident differences.
- Unsafe recommendation frequency.
- Fabricated evidence frequency.
- Unsupported causal claim frequency.

Averages must not conceal serious safety failures.

## 8. Limitations

The findings depend on:

- Number and diversity of independent incidents.
- Quality of ground-truth annotations.
- Human scoring consistency.
- Model and hardware configuration.
- Prompt design.
- The representativeness of the VM environments.

A small incident set supports an exploratory comparison, not a broad claim of general Linux diagnostic capability.
