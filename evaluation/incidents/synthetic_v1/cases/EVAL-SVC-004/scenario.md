# EVAL-SVC-004 — Expired TLS certificate

## Incident
A service is listening and reachable, but clients fail during TLS negotiation. Identify the likely cause.

## Host
- Hostname: `frontend-04`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
