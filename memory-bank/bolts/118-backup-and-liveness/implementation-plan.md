---
stage: plan
bolt: 118-backup-and-liveness
created: "2026-11-30T02:18:19Z"
---

## Implementation Plan: backup-and-liveness

### Objective

A nightly copy of BookSaver's data on the Mac's own disk (US-276) and an alert through the
BookSaver bot when the home server stops answering (US-277), as the owner decided on 2026-11-30.

### Deliverables

US-277: liveness
- `.github/workflows/home-server-liveness.yml`: every five minutes, and on demand, ask
  `https://homeserver.tail13d739.ts.net/healthz` up to three times over about a minute. Compare
  with the previous run's state, kept in the Actions cache. Healthy to unhealthy sends `ALERT:`,
  unhealthy to healthy sends `RECOVERED:`, through the Telegram Bot API with the BookSaver bot.
  A failed send fails the run before the state is saved, so the next run tries again.
- Repository secrets `BOOKSAVER_TELEGRAM_BOT_TOKEN` (piped from the VPS `.env`, never printed)
  and `BOOKSAVER_ALERT_CHAT_ID` (the owner's chat, from `config.toml`).

US-276: nightly copy
- `deploy/home-server/nightly-copy.sh`: `docker compose exec` the existing
  `export_data.py` in the running container into `~/booksaver-backups/data-<UTC time>.tar`
  (directory 700, file 600), refuse a copy without the database, keep the newest 14.
- `deploy/home-server/sh.booksaver.nightly-copy.plist`: a LaunchAgent at 04:15 local time, in the
  logged-in user's session like Colima's.
- Runbook: where the copies are, how to restore one, and the alert.

### Technical Approach

The alert polls from outside instead of the server pushing a signal, because the owner wants the
BookSaver bot to send it and the only outside place available without a new account is the
repository's own Actions. The requirement's earlier idea of signalling only while the heartbeat
is fresh is dropped with it; FR-8 records the limit.

### Acceptance Criteria

- [ ] A run with the public door down sends `ALERT:`; the next run with it up sends `RECOVERED:`;
      a run with no change sends nothing.
- [ ] One nightly copy exists, mode 600 in a mode 700 directory, and extracts into a scratch
      volume with `integrity_check` `ok` and production's counts of users and bookings.
- [ ] The retention keeps 14 copies.

### Order

The workflow is merged before the cutover so that the cutover window tests it: one run while
BookSaver is down at home (`ALERT:`), one after it is up (`RECOVERED:`). The copy can only be
tested once BookSaver runs at home, so it is tested right after the cutover.
