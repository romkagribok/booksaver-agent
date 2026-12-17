---
intent: 051-car-offer-coverage
bolts: [132-car-offer-coverage]
status: deployed-verified
created: "2026-12-17T23:03:40Z"
verified: "2026-12-17T23:03:40Z"
---

# Car offer coverage on the home server

The owner authorized commit, push, review, merge and deployment after the local AI-DLC
checkpoint waiver. Codex completed [PR #159](https://github.com/romkagribok/booksaver-agent/pull/159)
on `43ee201` with no findings. The merge gate passed without an exception. The tree at
`3a9d205f98d12e21f71123730d6f4e2664eb3c1c` matched the reviewed tree.

## What changed

The car checker reports every verified same-airport terminal alternative that meets the existing
threshold within the three-deal limit. It keeps those notices out of confirmed savings. It also
checks displayed totals against visible rewards and records bounded local evidence for accepted
and rejected offers. No change to the production configuration, Compose file or schema was needed.

## Verification on 2026-12-17 (UTC)

- Local checks passed with 2,837 Python tests passing and one skipped, Ruff, mypy, CLI help,
  16 validator tests and AI-DLC validation. See the [test report](../../bolts/132-car-offer-coverage/test-walkthrough.md).
- At 23:02:05 the host completed the ARM64 build from the merged Docker inputs. The image
  passed `pip check`, CLI help and an offline Chromium render as the service user.
- At 23:02:47 a disposable test layer over the candidate passed 146 car tests without networking
  or production data. The first attempt could not read the fixtures. Assigning them to the
  service user in the test layer fixed collection. The production image was unchanged.
- The synthetic replay recorded EUR 16.77 as same-desk savings and showed EUR 102.08 for T2
  separately. This does not establish which offers appeared in the original search. No live
  Booking.com search or test notification was triggered for this rollout.
- At 23:03:02 no scheduled check, login or browser was active. SQLite passed its preflight.
  The previous image was tagged for rollback and the host configuration and Compose file were
  copied to the restricted release directory alongside the build and test logs.
- From 23:03:03 to 23:03:08 Compose recreated both services using `booksaver-agent:arm64-3a9d205`
  (`sha256:80fd64e14a4739a999fead66c721226011cb77e6fdbdb0ca6e026548801cdea9`).
- At 23:03:17 and 23:03:39 both services ran the expected image with no published ports.
  The daemon was healthy with zero restarts and its heartbeat advanced. The login worker
  restarted once at startup and answered its internal health request as idle both times.
  Public `/healthz` returned HTTP 200. The Telegram and remote authentication gateways started,
  the Jev model and cap were unchanged, and neither service logged an error or traceback.
- Both new car modules imported in production. SQLite stayed at version 28 with `quick_check`
  reporting `ok` and zero foreign key violations. Both active car bookings remained active.

## Rollback

On the home server, in `/opt/srv/booksaver`, retag
`booksaver-agent:rollback-pre-car-offers-0d4a4f7` as `booksaver-agent:latest` and run
`docker compose up -d`. Keep the data volume. Repeat the process, health and SQLite checks above.
