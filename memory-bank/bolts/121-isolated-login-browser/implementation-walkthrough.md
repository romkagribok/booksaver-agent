---
stage: implement
bolt: 121-isolated-login-browser
created: "2026-12-02T03:15:01Z"
---

## Implementation Walkthrough: 001-isolated-login-browser

### Summary

The `/connect` display stack and login Chromium can now run in a second container that holds no
secrets. The daemon starts one attempt on the worker, drives the browser over Playwright's remote
protocol, decides success with its own headless browser, and passes the viewer stream through
unread. Without `browser_worker_url` the in-process runner is unchanged.

### Structure Overview

The worker, its HTTP client and the byte passthrough live in one module next to the existing
runner. The runner picks where the login browser comes from (worker or local) and keeps its
loop, guards and verification flow as they were. The display commands and the process helpers
are shared module functions, used both by the in-process path and by the worker.

### Completed Work

- [x] `src/booksaver/infrastructure/remote_auth/login_worker.py` - worker (one attempt, deadline, exit), input validation, environment stripping, daemon-side client, byte passthrough
- [x] `src/booksaver/infrastructure/remote_auth/browser_runner.py` - remote mode (worker start, `chromium.connect` without environment, local headless verifier, liveness by connection, worker end); display commands and process helpers moved to module functions
- [x] `src/booksaver/infrastructure/remote_auth/runtime.py` - passthrough on the websocket port and a recycle of any stale worker attempt at startup, both only in remote mode
- [x] `src/booksaver/domain/remote_auth.py` - `browser_worker_url` setting with origin validation
- [x] `src/booksaver/application/load_config.py` - parses `remote_auth.browser_worker_url`
- [x] `src/booksaver/cli/commands.py` - `booksaver login-worker` subcommand; `config show` prints the worker setting
- [x] `deploy/home-server/compose.yml` - `booksaver-login` service (no secret, no volume, read-only, `tmpfs` for `/tmp` and `/data`, all capabilities dropped, `no-new-privileges`, limits, `restart: always`) and the private `booksaver-login` network
- [x] `memory-bank/bolts/121-isolated-login-browser/adr-067-isolated-login-browser-container.md` and `memory-bank/standards/decision-index.md` - ADR-067
- [x] `memory-bank/operations/home-server-runbook.md` - isolation section with read-only checks

### Key Decisions

- **Playwright's remote protocol, not CDP**: proven locally before the plan; it keeps device emulation, `route` and CDP window control, and needs no proxy for a headed browser.
- **`--unsafe` on `run-server`**: the daemon must pass kiosk arguments; only the daemon can reach the port.
- **Worker exit instead of a Docker socket**: recycling without giving the daemon root on the VM.
- **`/data` overlaid with `tmpfs`**: the image's `VOLUME /data` would otherwise give the login container an anonymous writable volume that survives restarts (found by the home-server probe).
- **Stale attempt recycled at daemon start**: a daemon restart mid-attempt would otherwise refuse the next login until the deadline.

### Deviations from Plan

- The display helpers stayed in `browser_runner.py` as module functions instead of moving to a new
  `display.py`. The existing tests patch them on the runner class, so this keeps the diff smaller.
- `/data` `tmpfs` added after the integration probe; FR-1 and US-283 wording amended (recorded in the
  requirements and the construction log).

### Dependencies Added

- None.

### Developer Notes

- The worker logs no request lines and no tokens. Its children's output is discarded, as before.
- `browser_runner.py` imports the client; the worker imports the display helpers lazily to avoid a
  circular import.
