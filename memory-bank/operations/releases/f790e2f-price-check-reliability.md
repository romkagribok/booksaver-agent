---
intent: 055-price-check-reliability
bolts: [136-price-check-reliability]
status: deployed-verified
created: "2026-12-25T03:24:41Z"
verified: "2026-12-25T20:20:23Z"
---

# Price check reliability on the home server

The owner approved the fixes on 2026-12-24. AI-DLC checkpoints were skipped under the owner's
standing waiver of 2026-11-09. Codex reviewed
[PR #164](https://github.com/romkagribok/booksaver-agent/pull/164) three times: two rounds found
three gaps in the tax check, all fixed, and the review of the final head `e59c21a` found nothing.
The merge gate passed without a waiver. The tree of the merge commit
`f790e2f` matches the reviewed tree.

## What changed

Taxes that a rate card lists as not included are added when the statement is complete and exact.
Each booking gets its own actions and time. The current cancelled rental page is read. A stall
alert needs 24 hours and three failed batches. No schema, configuration or Compose change.

## Verification on 2026-12-25 (UTC)

- Local checks: 3,032 tests passed and one was skipped; Ruff, mypy, CLI help and AI-DLC
  validation passed. See the [test record](../../bolts/136-price-check-reliability/test-walkthrough.md).
- Staging, 03:15 to 03:23: the release image `booksaver-agent:arm64-f790e2f`
  (`sha256:a6e3eeb76adb`) passed `pip check` and CLI help, then ran one complete batch for the
  affected account on a copy of production state with sends captured. Sync completed; six bookings
  had a verified price, one had no availability, and the cancelled rental was retired. No notice
  stayed open. All 124 rates counted as all-in. The batch took 471 seconds.
- Before the change at 03:23:46: no open batch; SQLite `quick_check` was `ok`; a data copy
  was made (`data-20261225T032346Z.tar`); the previous image was tagged for rollback. One browser
  left behind by a check that timed out two days earlier ended with the restart.
- Deploy, 03:23:46 to 03:23:49: Compose recreated both services on the release image. At 03:24:41
  the daemon was healthy with zero restarts, a 7-second-old heartbeat and no logged error. The
  login worker answered as idle after its one startup restart, with no mounts and all
  capabilities dropped. Public `/healthz` returned 200. No ports are published.

## Production read-back

Three scheduled batches for the affected account had to each end with every booking verified or
with a conclusive no availability.

| Batch | Sync | Verified | No availability | Failed | Open notices |
|---|---|---|---|---|---|
| 2026-12-25 05:53:36 to 06:00:49 | complete | 6 | 1 | 0 (cancelled rental retired) | 0, all seven closed |
| 2026-12-25 15:31:10 to 15:38:56 | complete | 6 | 1 | 0 | 0 |
| 2026-12-25 19:57:02 to 20:04:26 | complete | 6 | 1 | 0 | 0 |

All three passed: 21 results for active bookings and no failure. The second batch recorded and
sent one saving. The daemon stayed healthy on the release image and left no browser behind.
The only logged errors were brief network drops while polling Telegram, none during these batches.
A browser left behind by a timed-out check is a known older fault and is not fixed here.

## Rollback

In `/opt/srv/booksaver` on the home server, retag
`booksaver-agent:rollback-pre-price-reliability-faf48be` as `booksaver-agent:latest` and run
`docker compose up -d`. Keep the data volume.
