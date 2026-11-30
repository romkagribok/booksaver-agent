---
stage: implement
bolt: 118-backup-and-liveness
created: "2026-11-30T02:53:29Z"
---

## Implementation Walkthrough: backup-and-liveness

### Completed Work

- [x] `.github/workflows/home-server-liveness.yml` (PR #133): every five minutes from GitHub, up to
      three requests to the public `/healthz`; a change sends `ALERT:` or `RECOVERED:` through the
      BookSaver bot; state in the Actions cache; a failed send retries on the next run.
- [x] Repository secrets `BOOKSAVER_TELEGRAM_BOT_TOKEN` and `BOOKSAVER_ALERT_CHAT_ID`, piped from
      the VPS's files without being printed.
- [x] `deploy/home-server/nightly-copy.sh` and `sh.booksaver.nightly-copy.plist` (PR #133):
      `export_data.py` through `docker compose exec` into `~/booksaver-backups`, 14 kept, at 04:15
      local time. Installed on the host and bootstrapped into the user's session.

### Key Decisions

Polling from outside rather than a pushed heartbeat, because the owner wants the BookSaver bot to
send the alert and does not want the VPS involved. FR-8 records what this cannot see.
