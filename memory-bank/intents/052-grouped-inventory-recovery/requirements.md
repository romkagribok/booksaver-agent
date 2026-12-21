---
intent: 052-grouped-inventory-recovery
phase: inception
status: complete
created: "2026-12-20T18:38:13Z"
updated: "2026-12-21T01:36:28Z"
---

# Grouped inventory recovery

## Goal

Help a traveler see every independently verifiable hotel and rental in one authenticated
Booking.com inventory read when a trip's car data arrives late or one detail is unavailable.

## Scope

Investigate fresh trip data and bounded recovery within grouped traversal. Keep evidence
scoped to the same user, session, run, trip and reservation. Preserve existing navigation,
action, time and authentication limits. An incomplete read cannot retire unseen bookings.
Cancellation needs independent, matching positive evidence. Never substitute saved facts.

Scheduling, subsequent runs, offer pricing and release work are outside this intent.

## Functional requirements

### FR-1 — Read current rental evidence (Must, US-312)

Obtain fresh trip evidence for each car. Allow up to three additional passive reads per
episode for missing data. Reject ambiguous, malformed, truncated or mismatched evidence.
Never reload the trip. On the synthetic five-hotel, two-car fixture, late data on the
second sample yields seven positives. A persistent miss for one car yields six and
incomplete coverage. A disappeared node cannot be supplied by an older sample.

### FR-2 — Isolate failures on a verified trip (Must, US-313)

After a link or readiness miss, retain unresolved work. Resume only from a fresh matching
trip and membership in the original authenticated tab, via qualified history if needed.
In the fixture, a stalled fourth hotel or first car leaves six fresh positives, with
incomplete coverage. Stop on unsafe returns, identity drift or a host terminal.

## Non-functional requirements

- Preserve the host's deadline, action meter, model budget and final authentication.
  Count at most 25 unique detail targets including cars. No new provider traffic for cars.
- Keep cancellation tied to independently verified exact identity and product. Preserve
  unseen records on partial runs and never derive current evidence from saved rows.
- Emit fixed reasons and counts only. Keep raw links, identifiers and cache contents private.

## Decision

The owner authorized passive reads and same-trip recovery through local tests. The
[initial investigation](investigation.md) records the pre-change evidence and alternatives.
