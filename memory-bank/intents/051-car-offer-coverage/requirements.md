---
intent: 051-car-offer-coverage
phase: inception
status: complete
created: "2026-12-17T15:05:38Z"
updated: "2026-12-17T15:20:58Z"
---

# Car offer coverage

## Intent overview

Help a traveler identify a cheaper rental from the same supplier at another terminal of the same airport,
understand the signed-in mobile-web price, and let a local operator explain the check without
collecting personal information. Keep equivalent savings separate from terminal alternatives.

## Scope

Extend the car search, deal verification, diagnostics and alerts. Keep existing hotel behavior,
the check schedule, the signed-in browser boundary and the prohibition on checkout actions.

## Business goals

A traveler sees every verified terminal option that clears the saving threshold. Only a strict
match can contribute to savings. A local trace explains which cards the check considered.

## Functional requirements

### FR-1 — Same-airport alternatives (Must, US-308)

Consider terminal suffixes such as T2 and Terminal 2 on the same named airport, at both ends
of a rental. Verify the deal, including all ADR-070 non-location rules. Treat a terminal change
or a newly specified terminal separately. Reject other airports, unclear locations, shuttle
changes, conflicting evidence and missing required extras. Preserve the exact-depot path.
A generic airport booking and a T2 offer must never yield a confirmed same-desk saving.

### FR-2 — Explain decisions (Must, US-309)

Retain bounded, local per-check evidence of card prices, terminal differences, filter failures,
class choices and limits, deal totals, reward evidence and final disposition. Show skipped
candidates even on a check with no accepted deal. Exclude page text, URLs, names, credentials,
account IDs and confirmation numbers from this new evidence. Keep general logs free of it.

### FR-3 — Prove the quote (Must, US-310)

Use the final explicit all-in total in the booking currency, including Booking's own displayed
equivalent when charged in another currency. Read a visible reward breakdown without double
subtraction. Reject conflicting amounts, unverifiable totals and foreign-only prices. No FX
calculation or checkout navigation. Preserve the lean single-total page.

### FR-4 — Notify the traveler (Must, US-311)

Deliver all distinct verified terminal alternatives saving at least five units of the booked
currency against the baseline, including when the exact deal is cheaper or absent. Identify
the offered pick-up and return terminals, potential difference, and need to check the desk.
Keep these separate from confirmed prices, savings, and savings history. Explain the mobile-web
source, reward evidence, charge currency and possible app or checkout differences. Use existing
booking-owner routing and retain the access check after browsing.

## Non-functional requirements

- NFR-1. Retain one search, at most three guarded deal reads, 12 distinct class labels and two
  Jev decisions per label in two calls. Prioritize both kinds of deal when available and report
  limits. Every qualifying deal within the verified set is eligible for notification.
- NFR-2. Reuse existing local storage. Keep diagnostics bounded to the 60-card snapshot.
  No database migration, hotel change, external test traffic, commits or deployment.
