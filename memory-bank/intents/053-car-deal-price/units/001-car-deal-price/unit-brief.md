---
unit: 001-car-deal-price
intent: 053-car-deal-price
phase: inception
updated: "2026-12-21T01:28:20Z"
status: complete
unit_type: cli
default_bolt_type: simple-construction-bolt
created: "2026-12-21T01:28:20Z"
---

# Deal evidence and diagnostics

Maintain the interface to existing price validation, trace projection and ADR-070/072
classification. FR-1 guards the deal snapshot and final price. FR-2 explains unread offers
with closed codes. Exercise both in the existing offline browser and SQLite replay tests.
