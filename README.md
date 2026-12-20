
# LinuxOps

### Evidence-Grounded Linux Incident Investigation Assistant

LinuxOps is an experimental research project investigating whether domain-specific fine-tuning can improve the ability of small language models to diagnose Linux system incidents.

The project fine-tunes Qwen3-4B-Base using Supervised Fine-Tuning (SFT) with Low-Rank Adaptation (LoRA), then compares the resulting adapter against the original base model using independently generated Linux incidents.

## Research Objective

The central research question is:

> Does domain-specific fine-tuning improve the accuracy, evidence grounding, and safety of AI-assisted Linux incident investigation?

LinuxOps evaluates model behaviour across six dimensions:

1. Root-cause correctness.
2. Evidence grounding.
3. Hypothesis ranking.
4. Uncertainty handling.
5. Remediation safety.
6. Verification quality.

## Model

| Property | Value |
|---|---|
| Base model | Qwen/Qwen3-4B-Base |
| Fine-tuning method | Supervised Fine-Tuning |
| Adaptation method | LoRA |
| Training platform | Adaption Labs |
| Adapter | [LinuxOps Qwen3-4B LoRA](https://huggingface.co/Anjor99/linuxops-qwen3-4b-lora) |

The published Hugging Face repository contains the fine-tuned adapter. It is not a standalone full model.

## Training Dataset

The synthetic training dataset is hosted separately on Kaggle:

[LinuxOps Incident Investigation Dataset](https://www.kaggle.com/datasets/anjorrane/linuxops-incident-investigation-dataset)

The dataset is not duplicated in this repository.

## Independent Evaluation

The evaluation uses incidents generated independently through Linux virtual machine experiments.

The base model and fine-tuned model receive identical prompts and evidence for each incident.

Ground-truth information is held separately and is never included in model input.

See:

- [Evaluation documentation](evaluation/README.md)
- [Evaluation methodology](evaluation/methodology.md)
- [Scoring rubric](evaluation/metrics/rubric.md)

## Running the Evaluation

Create and activate a Python virtual environment, then install the dependencies:

```bash
pip install -r requirements.txt
```

Authenticate with Hugging Face if the model requires it:

```bash
hf auth login
```

Run the comparison:

```bash
python evaluation/runners/run_comparison.py
```

The default configuration is in `evaluation/config.yaml`.

To run selected incidents:

```bash
python evaluation/runners/run_comparison.py \
    --incident INC-CPU-001 INC-MEM-001
```

To change the output directory:

```bash
python evaluation/runners/run_comparison.py \
    --output-dir evaluation/results/experiment-001
```

## Results

Raw model responses and experiment metadata are saved separately from human evaluation scores.

The scoring tool produces aggregate results:

```bash
python evaluation/metrics/score_results.py \
    --input evaluation/results/scores.csv \
    --output evaluation/results/summary.csv
```

## Current Research Status

- [x] Synthetic incident investigation dataset created.
- [x] Qwen3-4B-Base fine-tuned using SFT and LoRA.
- [x] Adapter published on Hugging Face.
- [ ] Independent VM incident evaluation completed.
- [ ] Base-versus-adapter comparison completed.
- [ ] Quantitative analysis completed.

No performance improvement is claimed until independent evaluation has been completed.

## Reproducibility

Each experiment records:

- Model identifiers and revisions.
- Incident identifiers.
- Prompt and generation configuration.
- Input evidence file hashes.
- Model outputs.
- Evaluation scores.

## Author

Anjor Rane

GitHub: https://github.com/Anjor99

## License

A license will be added after confirming the licensing terms of the base model, adapter, and training data.
