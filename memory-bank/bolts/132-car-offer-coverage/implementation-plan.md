---
stage: plan
bolt: 132-car-offer-coverage
created: "2026-12-17T15:07:56Z"
---

# Implementation plan

Extend the car runtime, the existing observation contract, check trace and owner notification
path in one bolt. No new dependency, migration, service, booking action or checkout navigation.

1. Classify each depot conservatively. Only a recognized terminal suffix on the same named
   airport can produce an alternative. Require matching evidence from the deal and all remaining
   ADR-070 rules. Preserve strict priority while allowing both categories within existing limits.
2. Parse explicit final prices and any visible reward breakdown. Fail closed on contradictions.
   Preserve Booking’s approximate booked-currency equivalent and identify the charge currency.
3. Keep bounded, structured candidate decisions on the local check trace. Keep sensitive
   details out of operator summaries, messages to other users and model prompts.
4. Split validated offers before strict selection. Carry alternatives transiently and notify
   through the booking resolver even on an alternative-only check. Apply the minimum against
   the reservation price for each, independently of the best strict price.

## Acceptance

- [x] Replay generic airport, T2, conflicting locations, class limits and missing extras.
- [x] Verify safe diagnostics on successful and unsuccessful checks.
- [x] Test discounted totals, dual currencies and ambiguity.
- [x] Test multiple and alternative-only alerts, unchanged strict history and hotel behavior.
