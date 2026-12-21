---
id: 002-verified-continuation
unit: 001-grouped-inventory-recovery
intent: 052-grouped-inventory-recovery
status: complete
priority: must
assigned_bolt: 133-grouped-inventory-recovery
implemented: true
created: "2026-12-21T01:27:27Z"
updated: "2026-12-21T01:27:27Z"
---

# US-313 — Continue on a verified trip

As a traveler I want later reservations checked when one detail stalls so that the
rest of the run remains useful.

## Acceptance criteria

- Skip only the failed detail when fresh membership and the original tab are verified.
- Keep coverage incomplete. Never infer absence or cancellation.
- Stop on unsafe recovery, session changes or exhausted budgets.

FR-2 depends on the existing history resolver, meter and authentication gates.
