---
intent: 051-car-offer-coverage
phase: inception
status: context-defined
created: "2026-12-17T15:07:27Z"
updated: "2026-12-17T15:07:27Z"
---

# Car offer context

The traveler triggers a check or the daemon runs a scheduled slot. The session belongs to the
booking owner. Jev sees class labels and returns bounded choices. Code verifies all prices and
terms. A local operator can diagnose omissions from the existing SQLite check trace.

```mermaid
flowchart LR
  Booking[Booking.com mobile web] --> Parser[Read cards and deals]
  Parser <--> Jev[Class comparison]
  Parser --> Gates[Validate evidence]
  Gates --> Trace[Local check trace]
  Gates --> Strict[Equivalent offer]
  Strict --> History[Check and savings history]
  Strict --> Delivery[Owner notifications]
  Gates --> Alternatives[Terminal alternatives]
  Alternatives --> Delivery
```

Only the existing configured channels deliver messages. The browser stops before checkout.
