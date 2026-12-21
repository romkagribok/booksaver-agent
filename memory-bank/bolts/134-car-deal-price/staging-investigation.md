---
bolt: 134-car-deal-price
created: "2026-12-21T01:43:10Z"
---

# Controlled home-server investigation

The owner authorized read-only staging for the two affected cars. This was a diagnostic
exercise with the existing production image and a disposable candidate overlay. No
production deployment, inventory sync, account write, checkout navigation or delivery.

## Isolation and admission

- Before each run, check service health, imminent or running slots, browser activity,
  active invite, ownership, active refundable rentals, session health and maintenance,
  and the remaining per-user daily budget including previous staging use.
- Read SQLite in query-only, read-only mode. Pipe one selected reservation, its owner's
  session and the necessary runtime inputs directly on the host to a disposable non-root
  container. Use a read-only root filesystem, memory-backed scratch space, no production
  mount, no persistent logging, no inbound ports and no session refresh.
- Use the owner-bound price executor, mobile settings, destination guards, two class
  decisions per label, at most two Jev requests per search and existing time limits.
  Retain only counts, fixed categories and validation flags. Never export monetary values,
  account identifiers, navigation targets, text or browser artifacts.

## Observations

The baseline reproduced the reported failures on new, fully rendered snapshots.
All five deal pages had the requested currency, a visible total and no clipping. A
bare dollar figure followed the EUR rental charge. The page explicitly identified USD
as the payment currency and EUR as approximate. Two deals also put a Booking.com
percentage caption between the reward heading and a negative dollar amount. The generic
money reader correctly rejects ambiguous dollars for an EUR request. The original car
reader could not associate that second charge with the explicit payment notice or read
the intervening caption.

| Search | Baseline | Candidate with identity and arithmetic checks |
|---|---|---|
| 32 cards, 15 plausible | Three unread, zero offers | Three exact-desk offers validated |
| 48 cards, 28 plausible | Two unread, zero offers | One exact-desk offer and one separate terminal alternative validated |

Every candidate deal matched its exact search link and passed two consecutive readings.
No redirect relaxation was necessary. The undiscounted EUR display and total agreed.
Where a percentage was present, the USD deduction and the change in the displayed EUR
amount were consistent with the caption. The total came directly from the final EUR
row. No currency conversion or second reward deduction was performed. Without a full
same-currency breakdown, reward inclusion remains unconfirmed.

Seven live invocations used 14 Jev calls totaling 1,592,556 nano-USD. Two were baseline
checks, two deliberately stopped after collecting the first complete row classification
and three were candidate checks, including a preliminary reward-layout run. The two
early diagnostic stops surfaced as provider failures by design. An offline preflight
caught a harness syntax error before that probe could run. No such error affected the
live checks. All disposable containers were removed. Service health and heartbeat
remained good. Staging spend is separate from the production ledger.

## Limits

These are fresh staging observations, not a historical page capture. They explain the
reproduced rejection pattern. They cannot prove the exact December 19–20 render, explain
all timeouts or establish that any quote qualified for a savings alert. After releasing
staging, local review replaced normalization with typed component rows and tightened
rejection of malformed captions. Those final refinements were validated offline only.
