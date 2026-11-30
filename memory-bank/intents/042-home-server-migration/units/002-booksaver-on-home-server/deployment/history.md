---
version: arm64-a4e8ef1
environment: home-rehearsal
deployed: "2026-11-30T00:44:44Z"
deployed_by: Claude through the operations agent, owner go-ahead 2026-11-29
status: success
---

## Deployment: arm64-a4e8ef1 → home-rehearsal

This is not a production release. Production is the VPS and was not stopped or changed. Nothing
runs at home between probes: the daemon was not started. The production release record is
written at the cutover (bolt 119).

### Details

- **Version**: `arm64-a4e8ef1` (first placed as `arm64-63d3260` at 2026-11-30T00:36:56Z, replaced
  at 00:44:44Z once the US-280 fix was built)
- **Environment**: home-rehearsal: `/opt/srv/booksaver` on `homeserver`, Compose project
  `booksaver`, volume `booksaver_booksaver-data`
- **Previous Version**: none at home

### What was placed

- `compose.yml` from `deploy/home-server/compose.yml`.
- `.env` (mode 600) from the VPS, with `BOOKSAVER_TELEGRAM_BOT_TOKEN` replaced by a placeholder
  and `BOOKSAVER_AUTH_DOMAIN` dropped. With the placeholder the copy cannot poll or send with
  production's bot token. `BOOKSAVER_SECRET_KEY` and `BOOKSAVER_TYPESAFE_API_KEY` are production's.
- `config.toml` (mode 600) from the VPS, with `[telegram_bot] enabled = false`,
  `[remote_auth] enabled = false` (the configuration refuses remote login with the bot off) and
  `public_url = "https://homeserver.tail13d739.ts.net"`.
- The `/data` volume, with `deploy/home-server/export_data.py`: SQLite through the backup API inside the production container, then every
  other file except `booksaver.pid`, `heartbeat` and the bind-mounted `config.toml`, as one tar
  stream VPS to home over SSH through the owner's Mac, never written to its disk.

### Read-back of the copy (both sides, 2026-11-30T00:37Z)

- `pragma integrity_check`: `ok`. 3 users, 15 bookings, 288 schedule slots, 24 tables.
- The four files in `booking_sessions/` identical by SHA-256 (three sessions, one revocation marker).
- 20 snapshot files. `booksaver config validate` passes at home.

### Deviations from the plan

- The daemon is not started on the copy: its scheduler would check every user's bookings from
  the home address, and the owner approved a check of their own booking only.
- The copy holds every user's encrypted session and the key that opens them. It stays on the
  home server for the rehearsal (bolt 119) and is deleted if the move is abandoned.
