---
stage: plan
bolt: 121-isolated-login-browser
created: "2026-12-02T02:59:56Z"
---

## Implementation Plan: 001-isolated-login-browser

### Objective

Move the `/connect` display stack and login Chromium into a second container, `booksaver-login`,
that holds no secrets and exits after one attempt. The daemon keeps the gateway, the deciding
session check and the session storage (US-283, US-284, US-285).

### Deliverables

- `src/booksaver/infrastructure/remote_auth/display.py`: `spawn`, `wait_started`, `terminate`,
  the display commands (Xvfb, x11vnc, websockify) and `require_display_tools`, moved out of
  `browser_runner.py` unchanged, so the worker and the in-process runner share them.
- `src/booksaver/infrastructure/remote_auth/login_worker.py`:
  - **Worker** (`booksaver login-worker`): a standard-library HTTP endpoint on port 7000 with
    `POST /attempt` (`websocket_token`, `width`, `height`, `device`, `seconds`) and `POST /end`.
    One attempt per process. It starts the display stack and `playwright run-server` on port
    3000, then exits when the attempt is ended, when a child process dies, when the deadline
    (capped at 1860 s) passes, or on SIGTERM. Child processes get the worker's environment
    without any `BOOKSAVER_*` variable, plus `DISPLAY`.
  - **Client** used by the daemon: `start(work)` and `end()`. If the worker refuses a start
    because a previous attempt still holds it, the client ends that attempt to recycle the
    container and fails this one.
  - **Byte passthrough**: daemon port 6080 to worker port 6080.
- `browser_runner.py`: when `browser_worker_url` is set, the runner starts the attempt on the
  worker and connects with `chromium.connect` (launch options header: headed, kiosk arguments, no
  `env`). It launches a local headless Chromium for the verifier, judges liveness by
  `is_connected()`, and ends the worker attempt in `finally`. Without the setting the in-process
  path is unchanged.
- `RemoteAuthSettings.browser_worker_url` with validation; `load_config` parsing;
  `config show` line.
- `runtime.py`: the passthrough runs alongside the gateway when the worker is configured.
- `cli/commands.py`: the `login-worker` subcommand. It loads no config.
- `deploy/home-server/compose.yml`: the `booksaver-login` service and the `booksaver-login` network;
  the daemon joins it.
- Tests: worker lifecycle and input validation, client refusal and recycling, the remote runner
  sequence and each failure, daemon-side verification, the passthrough, config validation,
  deployment drift.
- An ADR replacing ADR-026's trust-boundary statement, and an isolation section in
  `memory-bank/operations/home-server-runbook.md`.

### Dependencies

- Playwright 1.62 `run-server` with `--unsafe`, so the client can pass Chromium arguments. Only
  the daemon can reach it, on the private network. Proven locally on 2026-12-02 with
  Playwright 1.61: device emulation, `route`, CDP `Browser.getWindowForTarget` and cookies all
  work over `connect`.
- Nothing new in `requirements.lock`.

### Technical Approach

- The worker is driven by one loop: `handle_request()` with a 1 s timeout, then a check of the
  deadline and child health. There are no threads.
- Validation at the worker boundary: the token must match the URL-safe pattern and be at most
  128 characters; width and height are bounded integers; device is `mobile` or `desktop`;
  seconds are bounded.
- The client and the passthrough use only `urllib.request` and `socket`. The passthrough copies
  bytes and does not parse them.
- The deployment test for the home compose compares only the `booksaver` service section with
  the root compose, so the second service does not count as drift.

### Acceptance Criteria

- [ ] US-283 to US-285 criteria that tests can cover pass with `pytest`; `ruff` and `mypy` are clean.
- [ ] The production-only criteria are read back by the operations agent and recorded in the
  release record: `docker inspect`, the Chromium environment, the restart after an attempt, and
  the owner's iPhone login.
