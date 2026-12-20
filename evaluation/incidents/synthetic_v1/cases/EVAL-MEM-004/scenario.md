# EVAL-MEM-004 — Swap thrashing

## Incident
A host has severe latency while CPU utilization remains modest. Evaluate memory and swap evidence.

## Host
- Hostname: `analytics-04`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
