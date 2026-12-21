---
id: 004-bounded-retries
unit: 001-monitoring-recovery
intent: 054-monitoring-recovery
status: complete
priority: must
assigned_bolt: 135-monitoring-recovery
implemented: true
updated: "2026-12-21T01:41:02Z"
created: "2026-12-21T01:28:30Z"
---

# US-335 — Retry transient failures within daily limits

As a traveler, I want missed checks retried without runaway cost.

## Acceptance criteria

- [x] Allow at most two extra batches per user per UTC day after two then four hours. Prefer regular work and honor spacing.
- [x] Claim under the coordinator gate, resync and verify target identity. Preserve check counts and claims across restart. No budget increases.

Depends on FR-4 and the existing monitoring pipeline.
