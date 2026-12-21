---
intent: 053-car-deal-price
phase: inception
status: complete
created: "2026-12-20T18:38:36Z"
updated: "2026-12-21T01:28:20Z"
---

# Reliable car deal prices

## Goal

Help travelers get a reliable final price from a refundable car deal and help the local
operator distinguish an incomplete page from conflicting price evidence.

## Scope supplied for investigation

Limit work to the car deal snapshot, readiness, price parser, diagnostics and their tests.
Keep the original booking currency, explicit bookable all-in total, reward and currency
checks, and ADR-070 equivalence rules. Keep every qualifying ADR-072 terminal alternative
separate from exact-desk savings. An unread deal remains inconclusive.

No inventory, scheduling, checkout, production changes or notifications. Only the approved
isolated staging investigation may use authenticated reads and bounded Jev calls.

## Functional requirements

- FR-1 (US-322). Accept only complete, consistent deal evidence. Reject clipped quotes,
  conflicting duplicates and incomplete transitions. Confirm matching terms and price twice
  within the existing budget. Keep single-total pages and verified currency equivalents.
- FR-2 (US-323). Explain unread deals with bounded local categories. Differentiate missing
  snapshots, clipping, parse failures, terms and unstable evidence without recording page
  material. Test affected layouts only with synthetic fixtures grounded in evidence.

## Non-functional requirements

Keep one search, three deal pages, 25 polls per deal, two class decisions per label for
at most 12 labels and all existing cost and timeout limits. Preserve owner isolation and
prior strict savings when evidence is incomplete. No new provider, schema or persistent
account data. See the [baseline investigation](investigation.md).
