# EVAL-SVC-002 — Downstream database unavailable

## Incident
An API process remains running but returns errors. Determine whether the API or dependency is failing.

## Host
- Hostname: `orders-02`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
