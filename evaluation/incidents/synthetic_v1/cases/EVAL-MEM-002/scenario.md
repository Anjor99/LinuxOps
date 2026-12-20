# EVAL-MEM-002 — Long-running worker memory growth

## Incident
A background worker slows over several hours as available memory declines. No OOM event has occurred.

## Host
- Hostname: `jobs-02`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
