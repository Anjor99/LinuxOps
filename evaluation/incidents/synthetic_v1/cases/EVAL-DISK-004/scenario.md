# EVAL-DISK-004 — Filesystem remounted read-only

## Incident
A service cannot write to its data directory although capacity and inode usage are normal.

## Host
- Hostname: `storage-06`
- Platform: synthetic Linux host
- Observation window: six sequential samples

## Available evidence
- `telemetry.jsonl`: host and process measurements.
- `events.jsonl`: operational timeline.
- `workload.log`: selected log and diagnostic excerpts.

## Task
Return the incident category, most likely root cause, supporting evidence, confidence, uncertainties, and next diagnostic checks. Use only supplied evidence. Do not invent measurements or claim certainty beyond what the evidence supports.
