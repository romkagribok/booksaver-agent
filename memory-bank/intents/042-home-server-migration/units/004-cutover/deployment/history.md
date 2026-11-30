---
version: arm64-098e33c
environment: prod
deployed: "2026-11-30T02:38:40Z"
deployed_by: Claude through the operations agent, owner go-ahead 2026-11-30
status: success
---

## Deployment: arm64-a4e8ef1 → prod (home server), then arm64-098e33c

- **2026-11-30T02:23:46Z**: production moved from the VPS to the home server on `arm64-a4e8ef1`.
- **2026-11-30T02:38:40Z**: `arm64-098e33c` (US-281) replaced it.
- **Previous version**: the VPS image built 2026-11-18, stopped at 02:23:01Z and kept for rollback.

Full timeline, read-back and rollback: `memory-bank/operations/releases/098e33c-home-server-cutover.md`.
