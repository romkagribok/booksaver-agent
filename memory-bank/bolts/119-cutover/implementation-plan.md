---
stage: plan
bolt: 119-cutover
created: "2026-11-30T02:18:19Z"
---

## Implementation Plan: cutover

### Objective

Move BookSaver production from the VPS to the home server on 2026-11-30 for all users, with the
VPS container stopped and intact for 14 days as the way back.

### Rehearsal (US-278)

Done in bolt 117: a copy of production at home with the bot and notifications off, a signed-in
check of the owner's booking from the home address with production's verdict, production's
session unaffected. Other users' sessions are not tested before the move (requirements FR-9).

### Cutover steps (US-279), all through the operations agent

1. Before: read each user's session status, the row counts and the next slots on the VPS;
   confirm the home image `arm64-a4e8ef1`, Caddy, Funnel and an empty `public/`.
2. Stop the VPS daemon with `docker compose stop booksaver` (360-second grace). Read back that
   it is stopped and that its restart policy will not bring it back. The VPS Caddy stays up.
3. Run the liveness workflow by hand: home BookSaver is down, so it must send `ALERT:`.
4. At home: `docker compose down -v`, then the final copy into the empty volume with
   `export_data.py` run in a one-off container on the VPS volume. Compare integrity, row counts
   and session file hashes.
5. At home: the real `.env` (bot token from the VPS; `BOOKSAVER_AUTH_DOMAIN` not needed, it
   only names the VPS Caddy's site) and `config.toml` with the bot and remote login on and
   `public_url = "https://homeserver.tail13d739.ts.net"`. Copy `booksaver.caddy` into
   `/opt/srv/caddy/public/`, restart Caddy, then `docker compose up -d`.
6. Read back: container healthy, bot polling, `/healthz` answers `ok` from outside (from the
   VPS), and a second hand run of the workflow sends `RECOVERED:`.
7. The owner, from a phone on mobile data: `/bookings`, `/checknow` and one `/connect` login
   through the public door.
8. Watch the first scheduled slot for each user; record each user's session status against the
   VPS's before the stop.
9. Install the nightly copy and run it once; extract it into a scratch volume and compare.
10. Release record under `memory-bank/operations/releases/`, runbook updated, merged to `main`.

### Rollback

Stop the home daemon, then `docker compose start booksaver` on the VPS. The VPS data is as it was
at the stop; anything recorded at home after the cutover is lost. Kept until 2026-12-14; then the
owner decides the VPS's fate.

### Acceptance Criteria

- [ ] The VPS container was stopped before the home container started.
- [ ] Read-back at home: a completed scheduled slot, a delivered message, a `/connect` login.
- [ ] Row counts match the VPS at the stop; each user's session status after their first check is
      recorded against the VPS's before the stop.
- [ ] The owner's decision on the VPS is recorded after 14 days.
