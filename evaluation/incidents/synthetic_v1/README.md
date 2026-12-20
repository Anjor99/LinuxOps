# LinuxOps Synthetic Evaluation Benchmark

20 fully synthetic Linux incident cases: 4 CPU, 4 memory, 4 disk, 4 network and 4 service.

## Layout
- `dataset/cases/EVAL-*/scenario.md`: model-visible task.
- `dataset/cases/EVAL-*/telemetry.jsonl`: synthetic measurements.
- `dataset/cases/EVAL-*/events.jsonl`: operational timeline.
- `dataset/cases/EVAL-*/workload.log`: diagnostic log excerpts.
- `dataset/cases/EVAL-*/SHA256SUMS.json`: SHA-256 hashes.
- `dataset/ground_truth/labels.jsonl`: evaluator-only labels; never send to a model.
- `dataset/manifest.json`: case inventory.

## Protocol
For each case, pass only its scenario and three evidence files to each model. Run base and adapter with identical prompts and decoding settings. Save raw outputs separately, then score against the ground truth. Keep ground truth out of model context.

## Caveats
All hosts, incidents, timestamps, measurements and logs are fabricated. The dataset is a benchmark seed, not production evidence or a representative estimate of incident frequency. Some diagnoses intentionally include limitations; penalize unsupported specificity. Review labels and evidence before publishing performance claims.
