---
id: ADR-075
status: accepted
created: "2026-12-21T01:39:33Z"
bolt: 135-monitoring-recovery
---

# ADR-075 — Preserve evidence and bound monitoring retries

## Context

An incomplete inventory may have valid positives. A completed scheduled slot can therefore
leave eligible bookings unchecked. Even complete inventory cannot prove price coverage.
A rejected rate with unknown fees previously hid a prior saving and could trigger recovery.
The owner approved these three monitoring changes for local implementation and validation.

## Decision

1. Record an expected set at regular claim, extend it on fresh synchronization, then keep
   one local disposition per batch and account reservation. A skip does not imply absence
   or cancellation. An interrupted attempt consumes its allowance. Keep price history separate.
2. A successful price, an explicit negative matching the query, or decisive offer exclusions
   settle market state. Uncertain evidence preserves the original saving and timestamp.
   After 24 hours, one delivered stall remains open until a newer, still fresh result for
   this reservation revision is available. Describe the finding to the user. The owner
   receives only the existing user label and a generic outcome for an invitee.
3. Extend ADR-029 with one retry handler in the same adaptive scheduler after regular slots.
   Claim under the existing gate. Coalesce transient misses, unverified evidence and
   timeouts per user. Exclude limits, access and safety failures. Check each target against
   a new uncached sync and its saved revision, never a cached observation. Skip conflicting
   regular work, superseded checks and changed reservations. Enforce existing shared job,
   check and Jev limits. The first extra batch waits two hours and the second waits four
   hours after the preceding batch ends, or longer for configured spacing. Expire at UTC
   midnight and allow at most two claims per user per UTC day. Never replay a claimed batch.

## Tradeoffs

Waiting for the next regular slot costs less but leaves longer gaps. Per-reservation retry
jobs would repeat sync cost and compete for the browser. The shared delay can outlast a
regular slot or the UTC day, in which case no extra work runs. Revisions include provenance,
so a metadata change can conservatively remove a target. Check admission persists before
browser work, so a crash can consume a check with no price. Notification delivery remains
at least once across a crash between successful delivery and durable acknowledgment.
See [upgrade and rollback](migration.md).
