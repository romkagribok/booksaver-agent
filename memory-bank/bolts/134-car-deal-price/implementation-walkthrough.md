---
stage: implement
bolt: 134-car-deal-price
created: "2026-12-21T01:39:15Z"
---

# Implementation walkthrough

## Summary

Deal reads now reject clipped or stale pages and wait for two matching complete samples.
The observed mobile breakdown supports an explicitly identified USD charge beside the
original EUR display. The provider's final EUR amount remains the only comparison input.

## Structure overview and completed work

- [x] `src/booksaver/infrastructure/browser/car_price_runtime.py` owns snapshot integrity,
  bounded readiness and unread outcomes.
- [x] `src/booksaver/infrastructure/browser/car_deal_price.py` verifies rows and currency
  evidence and reports bounded failure categories.
- [x] `src/booksaver/monitor/price_diagnostics.py` allowlists the extra local reason codes.

## Key decisions

The price checker retains only comparable component amounts between polls. Verify the
displayed discount in each currency independently when the two views are rounded. Do
not mark a reward confirmed without fully shared arithmetic evidence. No new ADR is
needed because the proof and eligibility rules of intents 044 and 051 remain binding.

## Deviations and dependencies

The authorized staging read identified a previously unsupported charge and reward layout.
The synthetic split-sign hypothesis was not observed and remains unsupported.
No new dependencies, migrations, provider calls in the product or changes to budgets.
