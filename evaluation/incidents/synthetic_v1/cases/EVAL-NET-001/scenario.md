# EVAL-NET-001 — Interface packet drops

## Incident
Users report intermittent timeouts. DNS succeeds and the service listens locally. Identify the network issue.

## Host
- Hostname: `edge-01`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
