---
unit: 001-monitoring-recovery
intent: 054-monitoring-recovery
phase: construction
status: complete
unit_type: cli
default_bolt_type: simple-construction-bolt
updated: "2026-12-21T01:41:02Z"
created: "2026-12-21T01:28:30Z"
---

# Monitoring recovery

Extend the existing coordinator, history and notifications under ADR-021 and ADR-029. One local bolt owns the following requirements.

- FR-1 → US-332 — Preserve verified savings
- FR-2 → US-333 — Account for every monitored reservation
- FR-3 → US-334 — Report genuine recovery
- FR-4 → US-335 — Retry transient failures within daily limits
