
# Independent Evaluation

This directory contains the executable comparison and scoring workflow for LinuxOps.

## Evaluation Pipeline

1. Load independent VM incident scenarios and evidence.
2. Construct a common investigation prompt.
3. Run Qwen3-4B-Base.
4. Run Qwen3-4B-Base with the LinuxOps LoRA adapter.
5. Save both model responses.
6. Independently score both responses using the evaluation rubric.
7. Aggregate results and inspect qualitative differences.

## Directory Layout

- `config.yaml`: Model identifiers and inference settings.
- `incidents/`: Held-out incident cases.
- `runners/`: Model inference and comparison.
- `metrics/`: Human scoring and aggregation.
- `results/`: Experiment outputs and scores.

## Run

From the repository root:

```bash
python evaluation/runners/run_comparison.py
```

Run selected incidents:

```bash
python evaluation/runners/run_comparison.py \
  --incident INC-CPU-001 INC-MEM-001
```

## Output

Each run creates a timestamped experiment directory containing:

- `experiment_metadata.json`
- `incidents/INC-CPU-001.json`
- `incidents/INC-MEM-001.json`

Each incident result includes:

- Prompt hash.
- Evidence file hashes.
- Baseline model response.
- Fine-tuned model response.
- Input and output token counts.

## Ground Truth Isolation

The runner does not read `ground_truth.json`.

Ground truth is reserved for independent scoring and analysis.

## Scoring

Use `metrics/rubric.md` to assign scores.

Enter scores in `results/scores.csv`, then run:

```bash
python evaluation/metrics/score_results.py \
  --input evaluation/results/scores.csv
```

The script creates aggregate and detailed CSV files.
