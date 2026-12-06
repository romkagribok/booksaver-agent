---
id: 001-root-install-isolated-login
unit: 001-install-and-docs-accuracy
intent: 050-install-and-docs-accuracy
status: complete
priority: must
created: "2026-12-06T18:09:24Z"
assigned_bolt: 131-install-and-docs-accuracy
implemented: true
---

# Story: US-305 The recommended install runs the /connect login browser in its own container

## User Story

**As** a self-hoster using the root compose
**I want** the `/connect` browser to run in a secret-less, locked-down container
**So that** a browser compromise cannot reach my API keys, session or database

## Acceptance Criteria

- [x] **Given** `docker-compose.yml`, **When** parsed, **Then** `booksaver-login` is in the `remote-auth` profile with command `login-worker`, no `BOOKSAVER_` environment, no volumes, `read_only`, tmpfs `/tmp` and `/data`, `cap_drop: ALL`, `no-new-privileges`, memory/cpu/pids limits, `restart: always`, and only the `booksaver-login` network.
- [x] **Given** the same file, **When** parsed, **Then** `booksaver` is on `default` and `booksaver-login`, and `Caddyfile` is unchanged.
- [x] **Given** `config.toml.example`, **When** read, **Then** `[remote_auth] browser_worker_url` is `http://booksaver-login:7000`.
- [x] **Given** the stuck-worker owner alert, **When** its text is read, **Then** it names no host path.
- [x] **Given** `tests/unit/test_remote_auth_deployment.py`, **When** run, **Then** the root login service meets the same isolation assertions as the home-server one.

## Dependencies

### Requires
- ADR-067 and ADR-071 (accepted); `deploy/home-server/compose.yml` as the model.

### Enables
- US-306 security text (README describes the new root compose).

## Notes

No live `docker compose up` is possible (local Docker daemon off, home server unreachable); verification is unit tests and YAML parsing only.

## Evidence

- Tests `test_login_container_holds_nothing_worth_stealing` (both compose files), `test_root_login_service_matches_the_home_one`, `test_root_daemon_reaches_the_login_container_and_config_points_at_it`: pass (full run 2750 passed, 1 skipped).
- `config.toml.example` loads through `load_config` with worker URL `http://booksaver-login:7000`; `WORKER_STUCK_MESSAGE` in `runtime.py` names no host path.
- `docker compose --profile remote-auth config` (Compose v2.35.1) accepts the file: services `booksaver`, `booksaver-login`, `caddy`.
- Not run: `docker compose up` (no local Docker daemon; home server unreachable).
