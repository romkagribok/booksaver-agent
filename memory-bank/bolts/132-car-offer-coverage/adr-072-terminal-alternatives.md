---
id: ADR-072
status: accepted
created: "2026-12-17T15:07:56Z"
bolt: 132-car-offer-coverage
---

# ADR-072 — Report same-airport terminal alternatives separately

## Context

The traveler may consider a different terminal. An airport name alone cannot prove the desk.

## Decision

Preserve ADR-070 for strict offers. An identifiable same-airport terminal variation can instead
produce a separate notice after all other terms and evidence pass. Show every qualifying verified
option against the reservation even if a strict deal costs less. Use the existing bounded search.
Record anonymous candidate decisions in the local check trace. Use only explicit deal totals.

## Consequences and alternatives

Treating all airport desks as identical would inflate savings. Dropping all terminal variations
hides useful options. A bounded search can miss inventory, so record skipped candidates.
No persistent alternative savings, checkout automation or app price guarantee.
