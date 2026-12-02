---
unit: 001-isolated-login-browser
intent: 043-isolated-login-browser
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-12-02T02:44:31Z"
updated: "2026-12-02T02:44:31Z"
---

# Unit Brief: Isolated login browser

## Purpose

Move the `/connect` display stack and login Chromium into a second container that holds no
secrets and is recycled after every attempt, while the daemon keeps the gateway, the deciding
session check and the session storage.

## Scope

### In Scope
- `booksaver login-worker` subcommand: a standard-library HTTP control endpoint that starts Xvfb,
  x11vnc, websockify (with the attempt's token) and a Playwright remote server, accepts one attempt,
  then tears down and exits. The existing `_spawn`, `_wait_started`, `_terminate` and
  `_require_tools` helpers move to a module shared by the worker and the in-process runner.
- `booksaver-login` service in `deploy/home-server/compose.yml`: same image, no environment
  secrets, no volumes, `read_only`, `tmpfs`, `cap_drop: [ALL]`, `no-new-privileges`, memory, CPU
  and process limits, `restart: always`, network `booksaver-login` only; the daemon also joins
  `booksaver-login`.
- A remote runner in the daemon: start the attempt on the worker, connect with Playwright's remote
  protocol, read cookies, end the attempt. No environment is passed to the remote browser.
- A byte passthrough on the daemon's port 6080 to the worker's websockify, so Caddy stays as it
  is.
- The ADR-035 verifier running on a headless Chromium launched in the daemon for the length of the
  attempt.
- `[remote_auth] browser_worker_url` setting; when it is set, the remote runner is used and there
  is no local fallback.
- An ADR replacing ADR-026's trust-boundary statement, a runbook section with the isolation
  checks, and a comment on issue #6.

### Out of Scope
- The non-goals in `requirements.md`.
- Changes to the viewer page, paste, resume or the Telegram side.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Nothing to steal in the login container | Must |
| FR-2 | The login container is locked down | Must |
| FR-3 | Every attempt starts in a fresh container | Must |
| FR-4 | The daemon drives the remote browser and pulls only cookies | Must |
| FR-5 | Only the daemon's own browser decides | Must |
| FR-6 | Fail closed | Must |
| FR-7 | Threat model and decision record | Must |

## Stories

| Story | Title | Priority | Bolt |
|-------|-------|----------|------|
| US-283 | The login browser runs in a fresh, locked-down container with nothing to steal | Must | 121-isolated-login-browser |
| US-284 | The daemon drives the remote login browser and pulls only cookies | Must | 121-isolated-login-browser |
| US-285 | Only the daemon's own browser decides that a login worked | Must | 121-isolated-login-browser |

## Story Summary

- **Total Stories**: 3
- **Must Have**: 3
- **Should Have**: 0
- **Could Have**: 0

## Success Criteria

- [ ] In production the login container has no mounts and no secret variable, its browser and
  display processes have no `BOOKSAVER_` variable, `/data` is an empty root-owned `tmpfs`, a read-only root, every capability dropped and `booksaver-login` as its only network.
- [ ] The container restarts after every attempt.
- [ ] The owner completes `/connect` on an iPhone in Telegram, with paste and an app switch, and the
  session is saved after the daemon's own probe accepted it.
