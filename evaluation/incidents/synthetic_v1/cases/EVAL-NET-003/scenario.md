# EVAL-NET-003 — Socket and descriptor exhaustion

## Incident
A proxy stops accepting new connections while CPU, memory and throughput remain moderate.

## Host
- Hostname: `proxy-03`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
