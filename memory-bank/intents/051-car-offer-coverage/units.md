---
intent: 051-car-offer-coverage
phase: inception
status: units-decomposed
created: "2026-12-17T15:07:27Z"
updated: "2026-12-17T15:07:27Z"
---

# Units

One CLI and daemon unit owns the car check from search through notification. This keeps
terminal classification and its treatment in history in one testable change. No new service.

| Requirement | Unit | Story |
|---|---|---|
| FR-1 | 001-car-offer-coverage | US-308 |
| FR-2 | 001-car-offer-coverage | US-309 |
| FR-3 | 001-car-offer-coverage | US-310 |
| FR-4 | 001-car-offer-coverage | US-311 |

Bolt 132 implements US-308 through US-311. The alert uses the classification and price proof.
