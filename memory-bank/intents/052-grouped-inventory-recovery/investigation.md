# Grouped inventory investigation

Local baseline `a8e9a8b`. These are synthetic probes and a proposal for discussion before
inception checkpoint 1. No production data, browser session, provider or network is needed.

## What the reader does

The incident report describes seven, five and three observations in separate runs. The
two-trip fixture below reproduces all three counts. It uses three hotels on the first trip
and two hotels plus two cars on the second. This layout is invented. The counts alone
cannot identify the live page state, timing, account layout or cause.

| Input | Hotels | Cars | Unresolved | Active coverage | Apollo reads |
|---|---:|---:|---:|---|---:|
| Ready | 5 | 2 | 0 | Complete | 1 |
| Nodes always missing | 5 | 0 | 2 | Incomplete | 1 |
| Nodes would arrive on second read | 5 | 0 | 2 | Incomplete | 1 |
| Hotel 4 never ready | 3 | 0 | 1 | Incomplete | 0 |
| First car never ready | 5 | 0 | 1 | Incomplete | 1 |
| Nodes would disappear after first car | 5 | 2 | 0 | Complete | 1 |

- `grouped_inventory_reader.py` lines 378–438 and 712–714. Three passive link
  resolutions and twenty readiness polls are separate limits. Either failure returns
  false from `follow`. The caller records `detail_navigation` and leaves the entire
  worklist. An exception from a guard or dispatch is a distinct terminal path.
  An ordinary desktop readiness miss already has a return path.
- Lines 477–490 and 827–873. A return accepts the parent key and body length.
  This does not establish restored card membership or cache readiness. One call to
  `read_apollo_cars` after the hotels supplies all cars, even after returning from
  the first car. One empty map can therefore produce two `car_apollo` warnings.
  A failed car follow stops the remaining work via `car_navigation`.
- Lines 197–214. A non-trip, evaluation failure, malformed result, timeout or missing
  ID can produce the same empty lookup as late data. The probe below also changes
  trip and focus during evaluation and still gets a node. This demonstrates a missing
  binding check in isolation. It does not demonstrate cross-user access.
- `car_reservation_facts.py` lines 17–79. The script silently slices at 25 nodes.
  Indexing trusts just the path of the booking URL. Conflicting statuses drop the ID,
  while same-status duplicates with differing totals select the last value. A missing
  lookup must therefore be distinguished from conflicting or truncated evidence before
  adding any polling. The visible booking number and route ID serve different purposes.
- Separate parser probes using the synthetic car fixture raised `TypeError` for an
  offset-free end time paired with an aware start and `ValueError` for January 32
  in the refund label. Neither exception is established as an incident cause.

## Proposed narrow fix for review

1. Keep the current order and worklist. Bind the trip snapshot to the original focused
   target and observed trip. On each car, including after a history return, take a fresh
   bounded reading for the current card. Check the exact source URL before, within and
   after evaluation, single tab, original target, pooled target and session, canonical
   trip identity, unchanged card membership, status and count. Re-resolve the actual
   rendered anchor through the existing guard before dispatch. Ignore tracking differences
   only where the current canonicalization already allows them.
2. Keep absence of a matching node separate from invalid, ambiguous and terminal
   outcomes. For missing data only, propose up to three extra passive reads with
   400 ms gaps **shared across the episode**, bounded by the remaining deadline and
   existing evaluation timeout. No sleep for ready data. Never merge samples, retain
   old trip facts, reuse an earlier car map or poll away contradictory evidence.
   Bound store work and detect overflow before accepting a prefix. Require a qualified
   car route, matching route ID, unambiguous node and matching status. Validate
   malformed dates locally without catching host exceptions or guessing facts.
3. For an unresolved link or detail readiness miss, mark that reservation unresolved
   once, clear any previous detail snapshot and leave it seen. Only continue from the
   same proven trip. If already there, re-read it without navigation. From the expected
   detail only, use the existing metered, qualified history return to the observed
   parent, then re-prove the original trip, cards and count. Require a fresh anchor
   for the next reservation. Apply the same rule to hotels, desktop views and cars.
   A missing parent, unexpected route, changed membership or unverifiable return stops
   traversal. No blind back, stored URL replay, repeated detail dispatch or new session.
4. Preserve the original authenticated session and all host checks around awaits.
   `verify_authentication` navigates to an account probe, so invoking it in the middle
   would leave the trip. Keep initial and final verification and the intervening
   terminal guards. Do not resume on ambiguous session continuity. Propagate safety,
   authentication, dispatch, cancellation, cost, action and deadline stops. Use the
   existing runtime callbacks and enforce the 25-detail bound for cars as well as
   hotels. Keep the 40-action and 300-second inventory ceilings or lower supplied
   limits (intent 029 FR-8 and `InventoryExecutionLimits`). No added Jev reads for cars.
5. A skipped reservation keeps coverage incomplete even after successful recovery.
   Keep the independent final root proof, cancellation checks, mobile session protection
   and current-run eligibility gates. Emit only fixed reason codes and counts, separating
   missing cache, rejected evidence, unresolved anchor, detail timeout and failed return.

**Initial recommendation.** Prefer passive reads only. The owner later approved this choice. A metered GET to the exact same trip
could help if history restoration never restores the cache, at the cost of a new
navigation permission, an action and a fresh identity and membership check. ADR-049
permits a narrowly scoped root refresh only. There is no local evidence that a trip GET
is necessary or effective. If chosen, review this extension separately before construction.

## Acceptance cases to implement after approval

| Fixture or injected fault | Expected result |
|---|---|
| Ready and delayed fixtures | Seven fresh records, no unresolved work, complete only with independent full proof. Ready path has no extra sleeps. Second car uses its own fresh read. |
| Permanent miss for both or just one car | Five or six records respectively, two or one unresolved, no navigation to an unsupported car. Within shared retry bound. |
| Second car loses its node after the first return | Five hotels and first car only, incomplete. Never fill from the first sample or saved inventory. |
| Hotel 4 times out, parent is re-proven | Hotels 1–3 and 5 plus both cars, exactly one unresolved, incomplete. Include a variant with a later trip. |
| First car times out, parent is re-proven | Five hotels and second car, one unresolved, incomplete. No prior detail reused. |
| Resolution fails while still on same verified trip | No history action. Mark only the missed reservation, resolve the next link afresh. Missing membership stops traversal. |
| Wrong target, tab, source, CDP binding, trip, redirect, history or card set | No continuation from unverified context or acceptance of its cache. No coverage or absence authority. |
| Bad host, truncated cache, contradictory status or differing duplicate terms | Reject affected evidence even if a later sample looks clean. No conflicting cancellation. Missing offsets or invalid calendar dates never abort siblings or qualify unknown facts. |
| Active and cancelled aliases, wrong detail number or ambiguous heading | No cancellation. Positive cancellation requires matching card, Apollo status, detail heading and unique visible number bound to the exact product and caller. |
| Deadline, action limit, dialog, sign-out, challenge, extra tab, final auth failure or cancellation during recovery | Existing terminal behavior wins over buffered results. No further dispatch, session export or authority. Check 25/26 mixed details and budget exhaustion during waits and returns. |
| Partial refresh with old saved rows and a second user | Unseen rows remain unchanged and outside this run's fresh results. No inferred cancellation or absence. Independently verified cancellations affect only the exact identity. No identifiers or page contents in diagnostics. |

## Local checks

The following focused suites passed on the unchanged runtime (697 tests). These cover
existing behavior. The proposed recovery cases above are pending construction approval.

```sh
PYTHONPATH=src python3 -m pytest -q \
  tests/unit/test_{grouped_inventory_reader,car_reservation_facts,grouped_inventory_runtime,inventory_root_coverage,inventory_snapshot_reader,inventory_link_resolution,inventory_history_resolution,inventory_reconciliation_authority}.py \
  tests/integration/test_{account_sync_persistence,inventory_reconciliation_authority,agentic_inventory_persistence}.py
```

## Reproduce the baseline

Run these historical blocks only on `a8e9a8b` with the existing test dependencies.
The new regression tests use the combined snapshot reader. They assert
the old behavior. The harness stubs browser I/O, waits, hotel facts and link resolution.
The second probe exercises the original Apollo reader using a fake CDP session.

```sh
PYTHONPATH=src python3 - <<'PY'
import asyncio
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from tests.unit.test_grouped_inventory_reader import (
    CAR_APOLLO, CAR_TEXT, DETAILS, ROOT, TRIPS, qualified_browser, reader, snapshot,
)

def replay(case):
    with pytest.MonkeyPatch.context() as patch:
        browser, worker, result = qualified_browser(patch)
        worker.observed_at = datetime(2026, 12, 20, tzinfo=UTC)
        first, second = TRIPS
        browser.pages[ROOT] = replace(
            browser.pages[ROOT],
            links=(reader.RenderedLink(first, "Trip", 3), reader.RenderedLink(second, "Trip", 4)),
        )
        cards = [(url, "Hotel\nConfirmed") for url in DETAILS[3:5]]
        nodes = {}
        for i in range(2):
            key = str(800000000 + i)
            url = "https://cars.booking.com/my-booking/" + key
            cards.append((url, "Car rental\nConfirmed"))
            nodes[key] = dict(CAR_APOLLO, bookingUrl=url)
            body = CAR_TEXT.replace("1234567890", str(7000000000 + i))
            browser.pages[url] = snapshot(url, text=body)
        browser.pages[second] = snapshot(second, cards)
        if case == "hotel4":
            browser.pages[DETAILS[3]] = snapshot(DETAILS[3], text="Loading")
        if case == "car1":
            browser.pages[cards[2][0]] = snapshot(cards[2][0], text="Loading")

        reads = []
        async def cache(session):
            assert session.url == second
            reads.append(len(result.reservations))
            if case == "missing" or (case == "late" and len(reads) == 1):
                return {}
            if case == "withdrawn" and len(reads) > 1:
                return {}
            return nodes
        patch.setattr(reader, "read_apollo_cars", cache)
        assert asyncio.run(worker.run())
        cars = sum(row.get("product_type") == "car" for row in result.reservations)
        assert not result.cancelled_confirmation_ids
        return (len(result.reservations) - cars, cars, result.unresolved,
                result.active_coverage_complete, reads)

for case, expected in {
    "ready":     (5, 2, 0, True,  [5]),
    "missing":   (5, 0, 2, False, [5]),
    "late":      (5, 0, 2, False, [5]),
    "hotel4":    (3, 0, 1, False, []),
    "car1":      (5, 0, 1, False, [5]),
    "withdrawn": (5, 2, 0, True,  [5]),
}.items():
    observed = replay(case)
    print(case, observed)
    assert observed == expected
PY
```

```sh
PYTHONPATH=src python3 - <<'PY'
import asyncio
import json
from types import SimpleNamespace

import pytest

from booksaver.infrastructure.browser.car_reservation_facts import apollo_cars_by_id
from booksaver.infrastructure.browser.grouped_inventory_reader import read_apollo_cars
from tests.unit.car_fixtures import CAR_APOLLO, CAR_TEXT
from tests.unit.test_car_reservation_facts import parse
from tests.unit.test_grouped_inventory_reader import TRIPS

class Session:
    agent_focus_target_id = "a"
    url = TRIPS[0]

    async def get_current_page_url(self):
        return self.url

    def get_page_targets(self):
        return [self.agent_focus_target_id]

    async def get_or_create_cdp_session(self, target, *, focus):
        async def evaluate(**kwargs):
            self.url = TRIPS[1]
            self.agent_focus_target_id = "b"
            return {"result": {"value": json.dumps([CAR_APOLLO])}}
        send = SimpleNamespace(Runtime=SimpleNamespace(evaluate=evaluate))
        return SimpleNamespace(target_id=target, session_id="c", cdp_client=SimpleNamespace(send=send))

changed = asyncio.run(read_apollo_cars(Session()))
wrong_host = dict(CAR_APOLLO, bookingUrl=CAR_APOLLO["bookingUrl"].replace(
    "cars.booking.com", "example.invalid"))
different_price = dict(CAR_APOLLO, price=dict(CAR_APOLLO["price"], amount=99))
assert len(changed) == len(apollo_cars_by_id([wrong_host])) == 1
assert list(apollo_cars_by_id([CAR_APOLLO, different_price]).values()) == [different_price]
assert not apollo_cars_by_id([CAR_APOLLO, dict(CAR_APOLLO, reservationStatus="CANCELLED")])
for error, inputs in [
    (TypeError, dict(apollo=dict(CAR_APOLLO, endDateTime="2027-02-01T18:30:00"))),
    (ValueError, dict(text=CAR_TEXT.replace("January 25", "January 32"))),
]:
    with pytest.raises(error):
        parse(**inputs)
print("Synthetic reader binding, duplicate and date baselines reproduced")
PY
```
