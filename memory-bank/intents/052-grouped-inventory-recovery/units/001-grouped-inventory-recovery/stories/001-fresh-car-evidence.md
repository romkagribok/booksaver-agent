---
id: 001-fresh-car-evidence
unit: 001-grouped-inventory-recovery
intent: 052-grouped-inventory-recovery
status: complete
priority: must
assigned_bolt: 133-grouped-inventory-recovery
implemented: true
created: "2026-12-21T01:27:27Z"
updated: "2026-12-21T01:27:27Z"
---

# US-312 — Read fresh car evidence

As a traveler I want my rentals read as the trip finishes rendering so that a brief
delay does not hide them.

## Acceptance criteria

- Recover delayed data within the shared retry limit. Reacquire each car independently.
- Reject missing, conflicting, truncated or unbound evidence without stale substitution.
- Keep unknown terms ineligible and preserve exact cancellation proof.

FR-1 depends on the existing guarded trip and car detail readers.
