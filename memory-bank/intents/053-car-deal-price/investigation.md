# Car deal extraction investigation

## What the incident tells us

The supplied account of the 2026-12-19 runs at 13:20 and 22:02 UTC reports failures on both
rentals. The last cycle had 48 and 32 parsed cards, 28 and 15 plausible cards, and two and
three opened deals respectively. All five were unread with reason `price`. Neither check
produced an offer. No production access or original page captures were used here.

At `a8e9a8b`, [the runtime](../../../src/booksaver/infrastructure/browser/car_price_runtime.py)
polls up to 25 times per deal, sleeping one second between attempts. It returns on the first
parseable price and terms, sign-out or verification wall. On exhaustion it keeps only the
last sample. For a nonempty snapshot, `price` means the last call to
[parse_deal_price](../../../src/booksaver/infrastructure/browser/car_deal_price.py) returned
`None`. Earlier prices, the presence of terms, the rejection branch and text truncation
cannot be recovered. A missing final snapshot can even end up classified as `terms`.
The December 2 wait fix is already present. More time alone cannot resolve a static conflict.

## Local evidence

The [offline replay](#repeat-the-investigation) uses invented fixture data. A split minus
sign in a reward reproduces both reported count patterns with 25 reads per opened deal,
zero offers and `no_valid_observation`. The stub deliberately selects two or three cards.
Matching these counts does not identify the production layout or class decisions.

| Synthetic input | Observed at the baseline |
|---|---|
| Two incomplete headings, then a valid breakdown | Accepted on read 3 |
| Only a heading, only foreign money, contradictory footer, or reward mismatch | Each ends in the same unread `price` result |
| Adjacent inline minus and reward amount versus separate block elements | Offline Chromium gives `-€10` versus `-\n€10`. Only the first parses |
| `Total: US$110 (approx. €100)` for an EUR booking | Unread. The parenthesized equivalent must be money alone |
| Valid price with conflicting transmissions, then only a heading | Ends as `price` despite earlier price evidence |
| Lean valid total, then inconsistent reward breakdown | Accepted on read 1. The conflicting frame is never read |
| Valid €100 breakdown and footer `Total Approx. €101` | Accepted. The case-sensitive prefix filter skips the footer before the case-insensitive approximation parser runs |

**Separate false-savings risk.** The browser slices body text at 20,000 UTF-16 code units
without indicating clipping. In offline Chromium, padding before a final €100 quote made
the slice end at €1. With otherwise valid terms the actual monitor saved €1 as the live
price in temporary SQLite and sent one fake notification. The uncut control saved €100.
A second placement hid a contradictory footer and a third lost the entire price. These
results establish local failure mechanisms only. No live clipping or false alert is proven.

### Baseline checks

- 228 tests passed with `PYTHONPATH=src python3 -m pytest -q tests/unit/test_car_*.py tests/integration/test_car_*.py tests/unit/test_browser_executor.py`.
- Both replay snippets ran locally. The Chromium fixture made zero page requests.
- `npm run validate:aidlc` reported zero errors, zero status inconsistencies and the same
  471 warnings as the baseline. The integrity check scans intents with bolts. This draft
  has no bolt or story yet.

## Proposed scope for discussion

1. Have the existing browser snapshot flag clipping before slicing. Treat a clipped deal
   or absent snapshot as unread, even if its prefix parses. Keep the current size and
   navigation limits. This can lose long valid pages but prevents partial amounts.
2. Keep one internal price evaluation per snapshot with a closed rejection code and the
   existing public parser result. Reuse it for readiness and diagnostics. Recognize the
   same approximation prefixes in the row filter and parser, without making ISO codes
   case-insensitive. Keep duplicate, reward arithmetic and currency consistency checks.
3. Consider two consecutive complete, matching snapshots of the price, reward, currency
   and rental terms within the current 25 polls. Reset on missing or incomplete data.
   Keep immediate auth and wall stops. This costs about one extra second per stable deal,
   can miss a first success on poll 25 and cannot rule out later changes. Never combine
   amounts or terms across snapshots.
4. Preserve `unread` and the broad reason. Add only bounded, code-owned detail to the
   existing local per-card trace. The [projection](../../../src/booksaver/monitor/price_diagnostics.py)
   drops unknown codes. Test the allowlist and persistence together. No new general logs.
   Defer new row syntax until a specific layout is evidenced. A split negative reward
   sign is a candidate for a narrow rule only within a verified reward row.

### Candidate regression tests after approval

- **Parser** — Keep the lean total and consistent repeated total. Verify an explicit
  provider equivalent in the booked currency and exact arithmetic for every shared
  currency. A one-cent mismatch, conflicting `Approx.` footer, foreign-only amount,
  ambiguous dollar, multiple charge notices, subtotal, card-only price or missing final
  amount must never yield a quote. Never compute FX or subtract a reward from the total.
- **Runtime** — Replay both counts below. Distinguish clipping, absent snapshot, missing
  total, bad row, currency, duplicate conflict, reward conflict and missing terms.
  Reject cuts inside a number and before a conflict. Exercise late success, unstable
  totals, 25 attempts, sign-out and wall after an earlier valid frame. No offer without
  free cancellation or after any ADR-070 failure. Keep one search, 60 cards, 12 class
  labels, two stub calls and at most three deal navigations.
- **Monitor and trace** — All unread gives extraction failure and preserves prior
  savings. A verified alternative plus unread strict deal stays inconclusive for strict
  savings. With a cheaper strict deal and two qualifying terminal options, emit both
  alternatives separately and store only strict savings. Inject sentinel text and URLs
  and check the owner-scoped trace for leaks, unknown codes and size bounds.

### Optional staging evidence, separate authorization required

Use one isolated, read-only staging check with notifications and writes to production
disabled. Stay within the existing deal budget. For each opened deal retain only an
ordinal, capped poll count, clipping flag, recognized section and row flags, whether
the requested currency, price and terms ever appeared, and first and last closed failure
codes. For a bad row, capture only the row category and fixed shape flags such as
standalone sign or parenthesized approximation. No text, amounts, identifiers, URLs,
screenshots, cookies, raw DOM or model output. Keep the report owner-local and discard
after review. If inconclusive, keep failing closed. This could characterize a recurrence
but cannot reconstruct historical pages. This was the initial proposal. See the [subsequent authorized staging report](../../bolts/134-car-deal-price/staging-investigation.md).

## Repeat the investigation

Run these historical characterizations only at `a8e9a8b` from the repository root with local dependencies.
They describe current behavior, including the defects. The first uses fake navigation,
a class stub and simulated sleeps. The second uses installed Chromium with networking
blocked, temporary SQLite and a fake notifier.

```bash
PYTHONPATH=src python3 - <<'PY'
from collections import Counter
from types import SimpleNamespace

from tests.unit.test_car_price_runtime import CARD, DEAL, DEAL_HREF, run, search_page

prefix = DEAL.split("Car price breakdown")[0]
valid = "Car price breakdown\nCar rental charge: €110\nBooking reward: -€10\nTotal: €100\nContinue"
split = valid.replace("-€10", "-\n€10")
bad = valid.replace("€110", "€111")


class Classes:
    async def ask(self, state, questions):
        def choice(key):
            return SimpleNamespace(choice="same" if key == "c0" else "neither", confidence=0.99)

        return SimpleNamespace(choice=choice)


def replay(frames, n=1, plausible=1, opened=1):
    cards = []
    for i in range(n):
        card = CARD if i < opened else CARD.replace("Stelvio", "Other")
        if i >= plausible:
            card = card.replace("Automatic", "Manual")
        cards.append((DEAL_HREF + str(i), card))
    reads = Counter()

    def page(url):
        if not url.startswith(DEAL_HREF):
            return search_page(url, cards)
        reads[url] += 1
        return {"text": prefix + frames[min(reads[url], len(frames)) - 1], "signIn": False}

    result, visits, steps = run(page, Classes())
    assert steps[:2] == [f"cards:{n}", f"plausible:{plausible}"]
    assert len(visits) == opened + 1
    unread = [d for d in result.car_decisions if d.outcome == "unread"]
    assert all(d.inconclusive and d.reasons == ("price",) for d in unread)
    return result.status.value, list(reads.values()), len(unread), steps[-1]


for counts in [(48, 28, 2), (32, 15, 3)]:
    opened = counts[2]
    assert replay([split], *counts) == ("no_valid_observation", [25] * opened, opened, "offers:0")
for frames in [
    ["Total"], ["Total: US$100"], [valid + "\nTotal: €101"], [bad], [split],
    ["Total: US$110 (approx. €100)"], [valid + "\nManual", "Total"],
]:
    assert replay(frames) == ("no_valid_observation", [25], 1, "offers:0")
assert replay(["Total", "Total", valid]) == ("observed", [3], 0, "offers:1")
for frames in [[valid], ["Total: €100", bad], [valid + "\nTotal Approx. €101"]]:
    assert replay(frames) == ("observed", [1], 0, "offers:1")
PY
```

```bash
PYTHONPATH=src python3 - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from booksaver.infrastructure.browser.car_price_runtime import CAR_PAGE_JS, decode_page
from tests.integration.test_car_terminal_alerts import _check
from tests.unit.test_car_price_runtime import CARD, DEAL

prefix = DEAL.split("Car price breakdown")[0]
body = prefix.ljust(19990, "x") + "\nTotal: €100\nContinue"
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--disable-background-networking"])
    context = browser.new_context(offline=True, service_workers="block")
    context.route("**/*", lambda route: route.abort())
    page = context.new_page()
    requests = []
    page.on("request", lambda _: requests.append(True))
    page.set_content("<pre>" + body + "</pre>")
    snapshot = decode_page(page.evaluate(CAR_PAGE_JS))
    assert not requests and snapshot["text"] == body[:20000]
    browser.close()

for text, expected in [(body, 100), (snapshot["text"], 1)]:
    with TemporaryDirectory(dir=".") as root:
        result, savings, sent, _ = _check(Path(root), [(CARD, text)])
        assert result.live_price.currency == "EUR" and result.live_price.amount == expected
        assert len(savings) == len(sent) == 1
        print(text[19990:].splitlines()[1], result.live_price, len(savings), len(sent))
PY
```
