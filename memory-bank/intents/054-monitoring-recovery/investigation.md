# Local investigation on a8e9a8b

## What the baseline did

The incident report describes two completed slots with five and three reads among seven
active reservations. The replay below supplies those subsets. It explains the consequences
of a partial sync. It cannot establish why inventory was partial, which price checks ran
in production, or whether a production exception, false recovery or lost opportunity occurred.

For each scenario, use a disposable SQLite database, an active synthetic invitee and a ready
test session. Seed five distinct eligible hotels and two eligible cars first seen 72 hours
ago via `SqliteAccountReservationRepository.reconcile`. Use the fixtures in
`tests/integration/test_car_bookings_persistence.py` and `tests/unit/daemon/test_check_coordinator.py`.
Insert regular slots three hours apart. Replace the sync boundary with reconciliation of
the stated subset plus agentic metrics for that run. Run `run_scheduled_slot` with
a fake browser context, request-matched fake price results and captured notification calls.
Keep the real validation, monitor, history, savings, stall and slot repositories.
Network and subprocess calls were blocked.

| Synthetic input | Observed on the baseline |
|---|---|
| Incomplete sync with five hotels, then only the first three. Four hotels have otherwise valid rates with unknown all-in evidence. The fifth reports explicit unavailability. | Both slots completed. Five then three price attempts wrote eight `no_equivalent_offer` rows. The four ambiguous hotels never stalled. Only the two cars got `sync_failing`, once each. |
| Recreate the coordinator between those slots against the same database. | The check counter went from five to zero. The two recorded car notices survived and did not repeat. |
| Deliver seven stalls before the first partial run. | Five user recoveries, four without adequate evidence. The fifth established unavailability, with no verified price. |
| First slot verifies four lower prices. Second observes three of those hotels with unknown all-in evidence. | Current savings fell from four to one. The other three were hidden by later history, without a proven change in availability. |
| Add a fully evidenced different room to each of the four ambiguous hotels. | All five results still recorded as no equivalent. Changing the single validation rejection mapping would miss this case. |
| Complete inventory, inject an exception on booking two just before or just after the original booking handler. | Two handler entries and five unvisited bookings in both runs. One or two history rows respectively. The exception propagated and the slot was marked completed in both cases. |
| Fail the first user stall delivery with seven stalls due. | Only one send attempted and no delivery recorded. Later reservations waited for another pass. |

The existing targeted suite passed 189 tests across the coordinator, stall rules, schedule
dispatcher, agentic monitor, validation diagnostics, savings repository, car persistence and
terminal alerts. These baseline tests include expectations that need review.

### Minimal reproduction of the two hotel classification paths

Run from the repository root with the local test dependencies on a8e9a8b. Both lines
end in `no_equivalent_offer`. Only the first has a top-level validation rejection.
These assertions characterize the defect and should change after a fix.

```bash
env -i PATH="$PATH" HOME="$HOME" PYTHONPATH=src python3 -B - <<'PY'
from dataclasses import replace
from tests.unit import test_browser_executor as fake
from tests.unit.monitor import test_price_validation_diagnostics as diagnostics
from booksaver.application.browser_executor import PriceExecutionOutcome
from booksaver.domain.browser_executor import AllInEvidence, validate_price_observation
from booksaver.domain.check_result import FailureCode

booking = diagnostics.make_booking()
request = fake._request()
query = replace(request.query, property_name=booking.property.name,
                property_reference=booking.property.booking_com_ref,
                stay_dates=booking.stay_dates, occupancy=booking.occupancy)
request = replace(request, query=query)
base = diagnostics._outcome().result
possible = replace(base.offers[0], all_in=AllInEvidence.UNKNOWN)
different = replace(base.offers[0], room_label="Other Suite")
for offers in [(possible,), (possible, different)]:
    result = replace(base, offers=offers)
    validation = validate_price_observation(request, result)
    check, details, _ = diagnostics._run(PriceExecutionOutcome(result, validation))
    assert validation.rejected_offer_count == 1
    assert details["offers"][0]["evidence_rejections"] == ["all_in_not_explicit"]
    assert check.failure_reason.code is FailureCode.NO_EQUIVALENT_OFFER
    print(len(offers), validation.rejection, check.failure_reason.code.value)
PY
```

## Where the decisions happen

- `daemon/check_coordinator.py` filters active bookings by exact-run positive IDs before
  planning. This protects unseen rows from stale checks but leaves no per-slot skip record.
  The production loop lacks a per-booking exception boundary. The slot closes in `finally`.
  The monitor already handles executor exceptions. Browser setup, persistence and later
  effects can still escape. A batch-wide time, action or cost ceiling can also stop dispatch.
- `domain/browser_executor.py` groups rejected offers under one rejection.
  `monitor/search_check_job.py` maps that rejection and an empty selection to the same
  code as explicit unavailability. `domain/offer.py` distinguishes unknown from worse meals.
  `infrastructure/telegram/plain_text.py` infers availability from detail text.
- `infrastructure/persistence/monitoring_stall.py` and the current-opportunity query in
  `sqlite_store.py` both treat success and any no-equivalent code as decisive. The latest
  user sync can change the reported cause independently of the affected booking's slot.
  The reporter can also recover on a cleared reason alone or send recovery and stall
  together after an old result. The owner recovery text always claims a verified price.
- `monitor/user_limits.py` deliberately keeps the check count in memory. The Jev ledger
  is separate. A persisted retry queue alone cannot enforce a restart-safe daily check cap.

## Candidate fix for discussion

**Classify evidence once.** Retain separate structured outcomes for skipped work, attempted
but unverifiable checks, proven no equivalent, explicit unavailability and verified price.
Use bounded reason codes for technical failures and missing evidence. Keep a verified
qualifying candidate even if another rate is unreadable. With no winner, require an
identity-checked negative or decisive exclusions of all possible matches. An unreadable
candidate or missing required meal leaves the result open. Preserve existing car decision
and terminal-alternative rules. Share the classification across manual and scheduled
history, status text, stall evaluation and savings. No parsing prose or guessing totals.

**Record coverage separately from prices.** At slot claim, persist expected monitored
account keys for that user. Merge newly observed keys after synchronization. Record
one disposition per user, slot, reservation and attempt, linked to the run and actual
check when present. Separate unseen, held, retired, limited, interrupted and failed
work. Preserve unseen rows on partial sync. Never create a price observation for an
unseen reservation. Keep existing explicit cap history distinguishable from a read.
Close the slot with counts of expected, attempted, conclusive and skipped work.

**Isolate failures.** Use a stable attempt identity before dispatch. After an exception,
roll back unfinished writes and re-read committed state on a clean connection. Preserve
a committed result even if a later effect failed. Continue independently safe bookings.
If ownership, budget, cleanup or storage cannot be verified, stop dispatch, mark the
remainder blocked where possible and surface a content-free batch error. Recover
unfinished dispositions on restart. Do not catch shutdown as a retryable price failure.

**Notify only on evidence.** Preserve the existing 24-hour clock from first observation
or last conclusive result. Report the latest applicable cause, including skipped sync,
held facts and unverified checks. Require a newer, still-current conclusive result for
the same user, reservation and booking version after a delivered stall. A negative can
say checks resumed without a match. Only a verified price can claim price recovery.
Suppress stale recovery followed by immediate re-stall. Retire ended monitoring silently.
Isolate each send. Keep owner lines limited to the approved user label and generic
cause or recovery after user delivery. Persist delivery per episode. A crash between
external delivery and recording it can still duplicate a message.

**Bound retry cost.** One option uses only regular slots, prioritizing unresolved work.
The faster option below changes the scheduling and counter tradeoffs in intent 020,
ADR-029 and intent 036. It needs a human decision before design.

- Coalesce transient sync misses, incomplete observations and recoverable execution
  failures by user. Exclude conclusive checks, access or safety failures, auth challenges,
  exhausted limits and permanent ineligibility. No retry from a manual request.
- Allow at most two extra batches per user per UTC day, with delays of two then four
  hours after the preceding attempt, each at least the configured spacing. Expire at
  the next regular slot or UTC midnight, whichever comes first. Skip extras that could
  crowd a regular slot, respecting spacing and the full job deadline. Never move a
  regular slot. A new regular slot supersedes pending retries.
- Use the adaptive dispatcher after due regular work. Acquire the coordinator gate
  before an atomic durable claim. Busy leaves work pending within expiry. Combine due
  keys into one new inventory sync. Recheck access, session, ownership, lifecycle,
  current-run positive identity and unchanged booking terms before each target. Never
  use the recent inventory cache. Drop superseded work after a newer conclusive check,
  cancellation, revision change or revocation. Do not fan out to unrelated bookings.
- Persist UTC daily check reservations across manual, regular and retry paths and reserve
  retry batches before work. Preserve the per-user Jev ledger and shared job caps.
  Fail closed on unreadable accounting. A claimed interrupted attempt consumes its
  allowance and cannot replay on restart. No budget increases or independent workers.
- Use additive SQLite storage with user purge and schedule retention. Historical
  no-equivalent codes mix multiple meanings. Avoid rewriting history, reviving old
  savings, or sending recovery from those rows. Consider a one-time 24-hour observation
  window for ambiguous legacy rows without an open notice. Preserve open notices.

## Proposed acceptance tests after approval

| Case | Expected assertion |
|---|---|
| Two slots as above, no intervening retry | Seven dispositions each. First has two unseen, four unverifiable, one unavailable. Second has four unseen and three unverifiable. Eight actual price attempts, no savings. The first pass sends four verification and two sync stalls. The second sends no duplicates, even after restart. |
| Exact threshold with a fake clock | First observe seven eligible rows at time zero. Supply the first partial result just before 24 hours. At 23h59 there are no stalls. Evaluate again at 24h and expect six stalls. The freshly unavailable hotel has a conclusive result and stays clear. |
| Mixed results | An uncertain possible match plus a verified mismatch stays unverifiable. A verified eligible match wins. All decisive mismatches give no equivalent. Missing required meal differs from known worse meal. Wrong currency, identity or occupancy never proves a negative. |
| History and recovery | After a verified saving, ambiguity preserves its original check and time. A proven negative supersedes it. Only a fresh negative or verified price after a notice closes the episode once, with accurate wording. An old success, sync alone, or a replaced booking cannot claim recovery. |
| Failure isolation | Fail booking two before history, after commit and during cleanup separately. If safe, bookings three through seven each run once. At most one history result per attempted check. Unsafe cleanup or failed accounting leaves explicit blocked outcomes. One failed send does not block six others. |
| Retry and restart | Use a fake clock before, at and after each delay. Busy, duplicate wakes, competing claims, crash after claim, midnight, regular slot overlap and newer manual success never duplicate work. A still-unseen car gets zero price executions. A freshly matched target gets one. |
| Limits and privacy | With one check left, admit one across all paths and none after restart that day. Refuse missing spend ledger or exhausted cap. Keep a second user's quota and state unchanged. Verify redacted owner text, no owner echo, no notices for revoked or unready users, purge and retention. |
| Upgrade | Open a populated v28 fixture with ambiguous history and an open notice. No new recovery or resurrected saving on migration. New typed observations govern subsequent decisions. |
