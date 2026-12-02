---
stage: test
bolt: 121-isolated-login-browser
created: "2026-12-02T03:15:01Z"
---

## Test Report: 001-isolated-login-browser

### Summary

- **Tests**: 2663 passed, 1 skipped (full suite, `pytest -p no:randomly`); `ruff` and `mypy` clean.
  25 tests are new: 19 in `test_login_worker.py`, 4 remote-runner tests, 2 deployment tests.
- **Coverage**: not measured; the project gate has no coverage threshold.
- **Integration**: the real runner ran against a throwaway worker container on the home server
  (image `booksaver-agent:isolation-test-3a119c2`, network `booksaver-login-test`). Production
  was not touched. Test container and network removed afterwards.

### Test Files

- [x] `tests/unit/test_login_worker.py` - attempt validation (token, framebuffer, device, lifetime), environment stripping, one attempt per worker life over real HTTP (400, 204, 409, end), deadline and dead-child exit, client body, recycle on 409, unreachable-worker tolerance, byte passthrough, worker URL validation
- [x] `tests/unit/test_remote_browser_runner.py` - remote mode drives the worker browser with no environment and verifies in a separate local headless browser; fails closed on worker refusal without connecting or launching; fails on a dropped login browser; saves nothing while the local probe reads signed out
- [x] `tests/unit/test_remote_auth_deployment.py` - the login service has no secret, volume, env file or port; it is read-only, drops all capabilities, has `no-new-privileges`, limits, `restart: always`, the `/data` `tmpfs` and only the private network; the daemon joins that network; the existing home-versus-root drift check now compares only the `booksaver` service

### Integration Probe (home server, 2026-12-02)

1. Worker started with production's hardening flags plus a planted `BOOKSAVER_CANARY`. The real
   runner (`remote_auth.browser_worker_url` set) reached `on_ready` about 6 seconds after start.
   That covers the real Booking.com signed-out baseline from the local headless browser, the
   remote mobile context, the sign-in page and the full-screen window. It then cancelled as
   asked (`status: cancelled`).
2. During the attempt every process's environment was read. Chromium (26 processes),
   `chrome_crashpad_handler`, `node` (Playwright server), Xvfb, x11vnc and websockify had **no**
   `BOOKSAVER_` variable, so the canary was stripped. Only `docker-init` and the worker itself
   held the container's variables. The root filesystem refused writes; the user was
   `booksaver` (uid 1000).
3. After each attempt the container restarted (`RestartCount` 0 → 1, new `StartedAt`).
4. Viewer path, through the daemon-side passthrough into the worker's websockify: the right token
   got `HTTP/1.1 101 Switching Protocols` and the `RFB 003` banner; a wrong token got nothing.
5. **Found**: the image's `VOLUME /data` gave the worker an anonymous writable volume that would
   survive restarts. Fixed by a root-owned `tmpfs` over `/data`. Re-run: `Mounts: []`, `/data`
   unreadable and unwritable to the worker, attempt and restart as before.

### Acceptance Criteria Validation

- ✅ **US-283, second start refused; exit and fresh container after an attempt**: unit tests and probe steps 1 and 3.
- ✅ **US-283, no secret in the browser's environment; `/data` empty and unwritable**: probe steps 2 and 5.
- ✅ **US-283, deadline exit; deployment drift test**: unit tests.
- ⏳ **US-283, production `docker inspect`**: operations read-back.
- ✅ **US-284, remote drive, guards kept, fail closed, worker ended on every path**: unit tests and probe step 1.
- ✅ **US-284, websocket passthrough and token check**: unit test and probe step 4.
- ⏳ **US-284, owner's iPhone login with paste and app switch**: operations read-back.
- ✅ **US-285, verification in a separate local browser; nothing saved while signed out; foreign cookies dropped by the existing snapshot filtering**: unit tests (the foreign-cookie filtering is covered by the existing `test_remote_auth_network_session.py`).
- ⏳ **US-285, real login verified and saved in production**: operations read-back.

### Issues Found

- The anonymous `/data` volume (fixed, above). FR-1 and US-283 wording amended: the image's
  `BOOKSAVER_CONFIG` path remains in the worker's own environment. It is not a secret and is
  stripped from every child process.

### Notes

- One run of `test_login_worker.py` took 35 seconds on the admin Mac and did not reproduce in four
  later runs. It is most likely macOS proxy lookup in `urllib`, which does not happen in the Linux
  container.
