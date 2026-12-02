---
id: 001-fresh-locked-down-login-container
unit: 001-isolated-login-browser
intent: 043-isolated-login-browser
status: planned
priority: must
created: "2026-12-02T02:44:31Z"
assigned_bolt: 121-isolated-login-browser
implemented: false
---

# Story: US-283 The login browser runs in a fresh, locked-down container with nothing to steal

## User Story

**As** the owner
**I want** the browser users log in through to run in a container that holds no BookSaver secret or data and is replaced after every attempt
**So that** someone who takes over that browser can see only the one login they attacked

## Acceptance Criteria

- [ ] **Given** the production deployment, **When** the owner inspects `booksaver-login`, **Then** it has no mounts, no secret variable (only the image's `BOOKSAVER_CONFIG` path), a read-only root, `/data` as an empty root-owned `tmpfs`, `CapDrop: [ALL]`, `no-new-privileges`, memory, CPU and process limits, and `booksaver-login` as its only network.
- [ ] **Given** a login in progress, **When** the owner reads the login Chromium's `/proc/<pid>/environ` in the container, **Then** no `BOOKSAVER_` variable is present, and the same holds for the Playwright server and the display processes.
- [ ] **Given** a worker that has accepted an attempt, **When** a second start request arrives, **Then** it is refused.
- [ ] **Given** an attempt that succeeds, is cancelled or fails, **When** the daemon ends it, **Then** the worker stops its child processes and exits, and Compose starts a fresh container (`RestartCount` +1, `StartedAt` after the attempt ended).
- [ ] **Given** a daemon that stops mid-attempt, **When** the attempt's time limit plus the margin passes, **Then** the worker exits on its own.
- [ ] **Given** the repository's `deploy/home-server/compose.yml`, **When** any of the settings above is removed, **Then** `tests/unit/test_remote_auth_deployment.py` fails.

## Technical Notes

- New subcommand `booksaver login-worker` (same image). Control endpoint on the private network:
  start an attempt with `{websocket_token, width, height, device}`, end the attempt. Standard
  library `http.server` only.
- The worker starts Xvfb, x11vnc, websockify (TokenFile with the attempt's token) and
  `playwright run-server`. The browser launched through it inherits only the worker's environment,
  with `DISPLAY` set.
- Move `_spawn`, `_wait_started`, `_terminate` and `_require_tools` out of `browser_runner.py` into a
  shared module, unchanged.
- Compose: `restart: always`, `init: true`, `read_only: true`, `tmpfs` for `/tmp` and the
  user's home, `shm_size` for Chromium, `mem_limit: 1g`, `cpus`, `pids_limit`, `cap_drop: [ALL]`,
  `security_opt: [no-new-privileges:true]`.

## Dependencies

### Requires
- None

### Enables
- US-284

## Out of Scope

- A separate user for the worker, a host job that forces a restart, an outbound allowlist and Chromium's
  sandbox (non-goals and residual risks in the intent).
