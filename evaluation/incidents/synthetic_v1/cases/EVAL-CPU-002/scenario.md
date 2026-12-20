# EVAL-CPU-002 — Concurrent batch CPU contention

## Incident
A compute node slows during a scheduled processing window. Decide whether one process or several workloads explain the load.

## Host
- Hostname: `compute-02`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
