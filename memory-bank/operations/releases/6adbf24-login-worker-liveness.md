---
intent: 047-login-worker-liveness
bolts: [127-login-worker-liveness]
status: live
created: "2026-12-03T01:20:20Z"
---

# Release: the login worker cannot be jammed, and a stuck one alerts the owner

Owner go-ahead 2026-12-03 ("do it now, main chat is finished and close the issue oin github
afterwards"; one go-ahead covers commit, merge and deploy under CLAUDE.local.md point 4). Human
stage checkpoints skipped under the standing waiver. Merge gate: Codex reviewed PR #147. It raised
one P2 on `89bd6f6` (a busy restarted worker would raise a false alert on back-to-back logins), fixed
in `ed5844f`, and found no issues on `ed5844f` (two completed runs; a third, duplicate run reported
"couldn't complete"). Merged as `6adbf24`. Deployed through the operations agent.

## What runs where now

| | Before | After |
|---|---|---|
| Image (both services) | `booksaver-agent:arm64-9ef2c52` (`sha256:f34b47c6…`) | `booksaver-agent:arm64-6adbf24` (`sha256:eb81d27c…`), code equal to `main` at `6adbf24` |
| `compose.yml`, `config.toml` | — | unchanged (backed up anyway) |

The only code between the two images is this change (`git log 9ef2c52..6adbf24 -- src Dockerfile`).

## Timeline (UTC, 2026-12-03)

| Time | Step |
|------|------|
| 01:17:36 | Before: `booksaver` healthy on `arm64-9ef2c52`, 0 restarts; `booksaver-login` 1 restart |
| 01:17–01:19 | `arm64-6adbf24` built on the host from `git archive 6adbf24` (log in `~/booksaver-releases/arm64-6adbf24/`) |
| 01:19 | No login in progress (no Chromium or display process in `booksaver-login`); `compose.yml` and `config.toml` backed up to `~/booksaver-releases/arm64-6adbf24/` (`*.before.*`) |
| 01:19:31–01:19:32 | `latest` retagged, `docker compose up -d`: both containers recreated |
| 01:19:38 | `booksaver` healthy; gateways enabled; public `/healthz` 200 |

## Read-back

- [x] **Worker reports its boot (US-297)**: `GET /health` from the daemon container answered
      `{"boot": "749ffe753670066f", "busy": false}`. `RestartCount` 1: the daemon recycled the worker
      at startup (ADR-067).
- [x] **Stalled request (US-297)**: a half-sent `POST /end` held open inside the production
      container; `/health` answered in 5.0 s and the worker did not end (`RestartCount` stayed 1).
- [x] **Recycle check, healthy worker (US-298)**: a synthetic attempt from the daemon container
      (display stack only, no browser, no Booking.com traffic) went busy, was ended, and the
      runner's real check confirmed a new boot (`784f243b1ac06a89`) in 2 s with no alert.
      `RestartCount` 2. No `did not recycle` line in the daemon log.
- [x] **Stuck worker alerts (US-298)**: shown on the home server before merge against a throwaway
      worker container with production's flags, paused mid-attempt: the callback fired after 101 s
      (bolt 127 test walkthrough). Not repeated on production, so as not to break a live login
      container on purpose.
- [x] **Login container hardening unchanged**: `Mounts: []`, `ReadonlyRootfs: true`, `CapDrop: [ALL]`,
      `no-new-privileges`, 1 GiB, 1.5 CPUs, `PidsLimit` 512, `tmpfs` on `/tmp` and `/data`, only
      network `booksaver-login`; the only `BOOKSAVER_` variable is the image's `BOOKSAVER_CONFIG`
      path; `ls /data` refused.

## Issues

- Issue #6 closed 2026-12-03 with a comment that maps each acceptance criterion to evidence
  (intents 043 and 047, ADR-067, ADR-071, this record and `a7b133f`).
- Follow-up #148 holds the rest: outbound allowlist, Chromium's sandbox, Chromium under a separate
  user, the scheduled-check browsers, and passkey, Google and Apple sign-in coverage.

## Rollback

```bash
ssh homeserver 'cd /opt/srv/booksaver && docker tag booksaver-agent:arm64-9ef2c52 booksaver-agent:latest && docker compose up -d'
```
