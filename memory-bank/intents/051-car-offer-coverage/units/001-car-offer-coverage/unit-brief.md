---
unit: 001-car-offer-coverage
intent: 051-car-offer-coverage
phase: inception
status: complete
unit_type: cli
default_bolt_type: simple-construction-bolt
created: "2026-12-17T15:07:27Z"
updated: "2026-12-17T15:20:58Z"
---

# Car offer coverage

## Purpose and scope

Enhance the existing car check and owner alerts, retaining ADR-070 for strict equivalence.
Reuse the guarded browser, validator, check trace, and booking notifier. No checkout, scheduler
changes or new persistent state for alternatives.

## Assigned requirements

| Requirement | Unit | Story |
|---|---|---|
| FR-1 | 001-car-offer-coverage | US-308 |
| FR-2 | 001-car-offer-coverage | US-309 |
| FR-3 | 001-car-offer-coverage | US-310 |
| FR-4 | 001-car-offer-coverage | US-311 |

## Story summary

Four must-have stories in bolt 132. US-308 and US-310 establish evidence, US-309 explains
the decisions and US-311 delivers the options. Acceptance requires a mixed-offer replay,
an alternative-only replay, privacy checks and the existing quality gates.
