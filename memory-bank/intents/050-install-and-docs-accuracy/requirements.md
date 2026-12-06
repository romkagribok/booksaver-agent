---
intent: 050-install-and-docs-accuracy
phase: inception
status: construction
created: "2026-12-06T18:09:24Z"
updated: "2026-12-06T18:09:24Z"
---

# Requirements: Make the install path and the docs match what runs

## Intent Overview

BookSaver is in maintenance mode (intent 048). An owner-requested audit on 2026-12-06 found two
kinds of drift. The recommended root install (`docker-compose.yml`) runs the `/connect` login
browser inside the main `booksaver` container, while the README and ADR-067/ADR-071 promise a
separate secret-less container; only `deploy/home-server/compose.yml` (production) has it. And
the README and a few other texts still describe retired behaviour (a Browser Use agent loop,
guarded recovery, snapshots, paired comparison, the VPS runbook). The owner approved both fixes
on 2026-12-06. No feature, no schema change, no production deploy.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| A new install gets the isolation the docs promise | Root compose has a hardened `booksaver-login` service and config example points at it | Must |
| A reader is not misled | README and the named stale texts say only what the code does | Must |

---

## Functional Requirements

### FR-1: Root install isolates the login browser
- **Description**: `docker-compose.yml` gains a `booksaver-login` service under the `remote-auth`
  profile with the same hardening as `deploy/home-server/compose.yml` (command `login-worker`, no
  `BOOKSAVER_` secret, no volume or config, read-only, tmpfs `/tmp` and `/data`, `cap_drop: ALL`,
  `no-new-privileges`, memory/cpu/pids limits, `restart: always`, private network
  `booksaver-login`); `booksaver` joins `default` and `booksaver-login`.
  `config.toml.example` sets `[remote_auth] browser_worker_url = "http://booksaver-login:7000"`.
  The stuck-worker owner alert in `remote_auth/runtime.py` no longer names the home server path.
  `tests/unit/test_remote_auth_deployment.py` holds the root login service to the same isolation
  assertions as the home one.
- **Acceptance Criteria**: Unit tests and YAML parsing pass for the root compose; `Caddyfile` unchanged.
- **Priority**: Must

### FR-2: README matches the shipped code
- **Description**: Eleven README statements are corrected (price check is not a Browser Use
  agent; security text matches the new root compose; no guarded recovery or `bookings trace`;
  DOM-drift incidents come only from the `/connect` login check; no dangling "validators";
  hotel path only clicks and scrolls; no stale "explicit gates"; "Current state" duplicate
  removed; no snapshots; `/connect` needs the Docker remote-auth stack and a plain desktop run
  uses `booksaver auth import`; retired VPS runbook marked obsolete). Lines over 100 characters
  are rewrapped.
- **Acceptance Criteria**: Each corrected statement matches the code it describes; validators pass.
- **Priority**: Must

### FR-3: Stale text outside the README is corrected
- **Description**: `.env.example`, comments in `docker-compose.yml` and
  `deploy/booksaver.service`, the `booksaver init` sample config, the `pyproject.toml`
  description and the "LLM interpretation" wording in `AGENTS.md` stop describing retired
  behaviour.
- **Acceptance Criteria**: Greps for paired comparison, `check_timeout_seconds`, snapshots, "VPS" in those files find nothing stale.
- **Priority**: Should

---

## Non-Functional Requirements

| Requirement | Metric | Target |
|-------------|--------|--------|
| No production change | Release records | None; production already runs the isolated container |
| No schema change | Migrations | None |
| Honest verification | Records | State that no live `docker compose up` ran (local Docker daemon off, home server unreachable) |

## Constraints

- The root service mirrors the one that runs in production; ADR-067 and ADR-071 already cover it, so no new ADR.

## Non-goals

| Item | Why |
|------|-----|
| Removing dead code (`bookings trace`, canary `agentic status/compare`, price-side incident resolution) | Maintenance mode; separate change |
| Renaming `[jev_comparison]` | Existing configs must keep loading |
| Rewriting the retired VPS runbook | Marked obsolete instead |
| Any production deploy | Behaviour in production does not change |
