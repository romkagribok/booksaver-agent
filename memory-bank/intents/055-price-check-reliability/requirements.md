---
intent: 055-price-check-reliability
phase: construction
status: construction
created: "2026-12-25T02:18:24Z"
updated: "2026-12-25T02:18:24Z"
---

# Price check reliability

## Goal

Every monitored reservation gets a verified price or a true "no availability" on the live
Booking.com pages, and a user is told about a problem only when it lasts.

## Evidence

Read-only production data and notification-free replays on cloned state, 2026-12-24 and 25 UTC,
image `arm64-faf48be`:

| Finding | Evidence |
|---|---|
| Four hotels never verified since they were added on 2026-12-20 | Every rate had `all_in=0`. The live rate cards say "Not included: 12 % VAT." or "Not included: 12 % VAT, € 2 City tax per person per night." Jev answers `excluded` with confidence 1.0 and the code rejects the rate |
| The last booking of a batch fails before its page loads | The sync used 24 of 40 browser actions shared by the whole batch. The seventh booking failed with `executor action limit exhausted`; earlier batches ran out of the shared 480 seconds |
| Every sync since 2026-12-22T15:54Z is incomplete | The user replaced a car rental. The cancelled rental's page has the heading "Your cancelled booking details" and says "Your booking has been cancelled" in plain text. The reader expects the sentence as a heading, so the old rental was never retired |
| One failed check can send "isn't being checked" | The rule only measures the time since the last conclusive result, so the first failure after a pause or a changed reservation alerts at once |

## Functional requirements

### FR-1 — Compare prices shown without tax (must)

When a rate states every tax it leaves out and each one can be calculated exactly, add them to
the whole-stay price and compare the result. Any unreadable, foreign-currency or ambiguous
charge leaves the rate unverified.

### FR-2 — Give every booking its own allowance (must)

A price check never loses browser actions or time to the sync or to an earlier booking. The
per-check caps (15 actions, 180 seconds) and the shared spending cap stay.

### FR-3 — Recognise a cancelled car rental (must)

Read the current cancelled rental page, still requiring Booking.com's own cancelled status and
the visible cancellation sentence, so the rental is retired and later syncs can complete.

### FR-4 — Alert only on lasting problems (must)

Alert only after 24 hours and at least three scheduled attempts without a conclusive result.
"No availability" and "no matching offer" are conclusive. Say "isn't being checked" only when
no check ran; when checks ran without a verified price, say that instead.

## Non-functional requirements

No schema change, new dependency, model or provider. No reservation details in tests or records.
Verification replays the real reservations on cloned state before release and reads back three
scheduled batches after it.
