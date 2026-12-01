---
intent: 042-home-server-migration
bolts: [117-booksaver-on-home-server, 118-backup-and-liveness, 119-cutover]
status: live
created: "2026-11-30T02:53:29Z"
---

# Release: BookSaver production moves from the VPS to the home server

Owner go-ahead 2026-11-30 ("otherwise we can proceed with the cutover"); owner closed the move as
complete at about 02:53Z ("everything works basically and we can close this transition as
complete"). Human stage checkpoints skipped under the standing waiver.

## What runs where now

| | Before | After |
|---|---|---|
| Daemon | VPS, image built 2026-11-18 (code equal to `e6d1044`) | Home server, `booksaver-agent:arm64-098e33c` (`sha256:6cd3a40a…`), code equal to `main` at `9ad94c5` |
| Public address | `static.254.91.181.135.clients.your-server.de` | `https://homeserver.tail13d739.ts.net` through Tailscale Funnel |
| Bot poller | VPS | Home server |
| Liveness | none outside the provider | GitHub Actions workflow, `ALERT:`/`RECOVERED:` through the bot |
| Backups | none beyond release snapshots | Nightly copy on the host's disk, 14 kept |

## Timeline (UTC, 2026-11-30)

| Time | Step |
|------|------|
| 02:19 | Before-snapshot on the VPS: integrity ok; 3 users, 15 bookings, 617 checks, 1,100 refreshes, 288 slots, 6 invites, 2 consents; all three sessions `ready`, last slots completed |
| 02:19 | Repository secrets for the alert set (PR #133 merged as `3f176c1`) |
| 02:22:31–02:23:01 | `docker compose stop booksaver` on the VPS, 28 s, exit 0; restart policy `unless-stopped`, so it stays stopped. VPS Caddy left up |
| 02:23:09 | Alert workflow run by hand (raced the start-up, saw healthy; see bolt 118) |
| 02:23:14 | Home volume removed, final copy streamed in with `export_data.py` from the stopped VPS volume |
| 02:23:30 | Copy read back: identical counts both sides, integrity ok, all four session-directory files identical by SHA-256 |
| 02:23:46 | Live `.env` (production's, without `BOOKSAVER_AUTH_DOMAIN`) and `config.toml` (production's, `public_url` changed) in place; `booksaver.caddy` in `public/`; Caddy restarted; `docker compose up -d` on `arm64-a4e8ef1`. **The VPS container stopped 45 s before the home container started.** |
| 02:24 | Healthy; bot gateway enabled; `/healthz` answers `ok` from outside the tailnet |
| 02:24–02:25 | Alert proven: door closed → `ALERT:` sent; reopened → `RECOVERED:` sent |
| 02:25:48 | Nightly copy installed and run once; extraction check passed |
| 02:27 | Owner `/bookings`: refresh complete |
| 02:28 | Owner `/checknow`: result `no_equivalent_offer`, as on the VPS (the booking is sold out) |
| ~02:30 | Owner: returning from Outlook with the code broke the login → US-281 |
| 02:38:40 | `arm64-098e33c` (US-281, PR #134, merged `9ad94c5`) deployed: `docker compose up -d`, healthy; the page served from outside carries the fix |
| 02:43–02:44 | Owner's `/connect` login from a phone on mobile data through the public door completed; session re-imported 02:43:31; the refresh after it: 3 reservations, 1 eligible, message delivered |
| 02:46 | Owner `/bookings` again: complete |
| 02:53 | After-snapshot: integrity ok; counts equal to the stop plus tonight's activity (618 checks, 1,103 refreshes); all sessions `ready`; 0 restarts |

## Read-back against the acceptance criteria (US-279, FR-10)

- [x] VPS container stopped before the home container started (02:23:01 vs 02:23:46).
- [x] **Completed scheduled slots at home**: user 3 at 08:42:51Z (finished 08:43:43Z), user 4 at
      13:03:36Z (13:04:57Z), the owner at 14:09:53Z (14:12:14Z); none missed.
- [x] A delivered message: the owner received the `/checknow` result and the post-login refresh
      message; the alert's two messages went through the same bot.
- [x] A `/connect` login at home: 02:43Z.
- [x] Row counts match the VPS at the stop (02:23:30).
- [x] Each user's session status after their first check at home vs the VPS before the stop: all
      three `ready` before, all three `ready` after, each validated from the home address (user 3
      08:43:43Z, user 4 13:04:33Z, owner 14:11:51Z). Nobody has to reconnect.
- [x] The owner's decision on the VPS: cancel it after the rollback window ("i plan to get rid off
      it relatively soon to stop paying", 2026-11-30). The window ends 2026-12-14.

## Scheduled read-back (2026-11-30T14:40Z)

| User | Slot | Refresh | Check | Session |
|------|------|---------|-------|---------|
| 3 | 08:42:51Z completed | complete, 0 reservations (0 on the VPS before) | none: no booking | `ready`, validated 08:43:43Z |
| 4 (owner's dad) | 13:03:36Z completed | complete, 1 found, 1 eligible (same on the VPS) | `no_equivalent_offer`, no availability | `ready`, validated 13:04:33Z |
| 1 (owner) | 14:09:53Z completed | complete, 3 found, 1 eligible (same) | `no_equivalent_offer`, no availability | `ready`, validated 14:11:51Z |

- Container: up since 02:38:40Z, 0 restarts, healthy. Database integrity ok; 620 checks and 1,106
  refreshes, the stop's counts plus today's activity.
- Nightly copy: the scheduled run at 09:15:02Z wrote `data-20261130T091501Z.tar`, 21,125,120
  bytes, mode 600; two copies kept.
- No verified price yet: both bookings with checks are sold out for their dates, as on the VPS.

### Finding: the liveness schedule barely runs

GitHub ran `home-server-liveness.yml` on its schedule **once** between the merge (02:19Z) and
14:40Z: at 11:54:49Z, successful, no change of state. A `*/5` schedule should have run about 140
times. GitHub runs schedules best-effort and drops runs under load, so this alert would most
likely have missed a real outage today. The workflow, its state handling and the messages are
proven by the hand runs; the trigger is not reliable. Recorded against US-277 for the owner to
choose a trigger that is.

## Rollback

Until the VPS is cancelled: `docker compose stop` in `/opt/srv/booksaver` at home, then
`docker compose start booksaver` in `/opt/booksaver-agent` on the VPS. The VPS volume is exactly as
at 02:23:01; anything recorded at home after that is lost. The VPS's `public_url` and Caddy are
unchanged. healthchecks.io would then alert, because the home server stops pinging.

## Known limits

- `/healthz` does not prove the scheduler is progressing (FR-8).
- The nightly copy does not survive the laptop (FR-7, owner's choice).
- The repository is public: the home server's tailnet name is in it. The Funnel address is public
  by design; the shared home address is the provider's.

## Follow-up

- Done 2026-11-30T14:40Z: scheduled read-back above; bolt 119 closed.
- Done 2026-12-01T00:54Z: the liveness trigger was replaced by a healthchecks.io dead-man check pinged from the home server (US-282, bolt 120); the GitHub workflow and its secrets are gone. Owner received the DOWN and UP test messages.
- Owner cancels the VPS after work on 2026-11-30 (owner, 2026-11-30); record the date here when reported.
- Bolt 116 (host) stays open for the seven-day soak (read on or after 2026-12-06), the
  power-return test and removing the throwaway `whoami` service.
