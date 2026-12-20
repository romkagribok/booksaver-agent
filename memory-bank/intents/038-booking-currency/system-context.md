---
intent: 038-booking-currency
phase: inception
status: context-defined
created: "2026-11-10T13:26:27Z"
updated: "2026-12-19T19:25:08Z"
---

# System Context

## System Overview

`JevReservationFacts` restricts the choices to the original currency shown on the confirmation.
The legacy Price section uses bare amounts. The newer summary gives priority to a labeled
original amount in the Total block. Tax and payment lines never set the summary currency.
Jev must choose the same line twice. The reader checks its amount and currency before
reconciliation updates the reservation and monitoring baseline.

## Context Diagram

```text
confirmed total options -> Jev x2 -> amount and currency checks -> saved total -> price check in saved currency
```

## External Integrations

TypeSafe (unchanged).
