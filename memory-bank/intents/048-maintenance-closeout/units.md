---
intent: 048-maintenance-closeout
phase: inception
status: units-decomposed
created: "2026-12-03T23:41:53Z"
updated: "2026-12-03T23:41:53Z"
---

# Close out loose ends before maintenance mode - Unit Decomposition

## Units Overview

### Unit 1: 001-records-closeout

**Description**: Records and docs only: close shipped work, merge stranded release evidence,
refresh the README and deployment docs (FR-1 to FR-3).

**Stories**: US-299, US-300, US-301. **Bolt**: `128-records-closeout`.

**Estimated Complexity**: M

### Unit 2: 002-retire-jev-comparison

**Description**: Remove the comparison experiment from code, config and database, and the
repository hygiene that goes with the release (FR-4, FR-5).

**Stories**: US-302, US-303. **Bolt**: `129-retire-jev-comparison`.

**Estimated Complexity**: S

## Requirement-to-Unit Mapping

| FR | Requirement | Unit | Story |
|----|-------------|------|-------|
| FR-1 | Close shipped work in the records | 001-records-closeout | US-299 |
| FR-2 | Merge release evidence left outside main | 001-records-closeout | US-300 |
| FR-3 | Docs describe what runs today | 001-records-closeout | US-301 |
| FR-4 | Remove the retired Jev price comparison | 002-retire-jev-comparison | US-302 |
| FR-5 | Repository hygiene | 002-retire-jev-comparison | US-303 |
