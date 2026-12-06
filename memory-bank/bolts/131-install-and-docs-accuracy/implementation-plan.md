---
stage: plan
bolt: 131-install-and-docs-accuracy
created: 2026-12-06T18:09:44Z
---

## Implementation Plan: install-and-docs-accuracy

### Objective

The recommended install isolates the login browser as the docs say, and the docs and comments state only what is true.

### Deliverables

- `docker-compose.yml`: `booksaver-login` service (profile `remote-auth`, hardening copied from `deploy/home-server/compose.yml`), `booksaver` on `default` + `booksaver-login`, comments cleaned (US-305, US-307).
- `config.toml.example`: `browser_worker_url = "http://booksaver-login:7000"` (US-305).
- `src/booksaver/infrastructure/remote_auth/runtime.py`: host-neutral stuck-worker alert text (US-305).
- `tests/unit/test_remote_auth_deployment.py`: root login service held to the home one's isolation assertions (US-305).
- `README.md`: eleven corrections plus rewrap to 100 characters (US-306).
- `.env.example`, `deploy/booksaver.service`, `_SAMPLE_CONFIG` in `src/booksaver/cli/commands.py`, `pyproject.toml` description, `AGENTS.md` wording (US-307).

### Dependencies

- ADR-067, ADR-071 (accepted; no new ADR). `deploy/home-server/compose.yml` is the reference service.
- No schema change, no production deploy, no release record (production already runs this container).

### Technical Approach

Copy the home login service definition verbatim into the root compose, then change text only.
Parametrize the existing deployment test over both compose files. Verify with `pytest`
(`PYTHONPATH=src`), YAML parsing, greps for the stale phrases and a line-length check on
README.md. No live `docker compose up`: the local Docker daemon is off and the home server is
unreachable (Tailscale off), so the root compose is checked by unit tests and YAML parsing only.

### Out of Scope

Dead-code removal, renaming `[jev_comparison]`, rewriting the retired VPS runbook, any deploy.

### Acceptance Criteria

- [x] Root compose login service passes the isolation assertions; `Caddyfile` unchanged
- [x] Greps for the stale phrases in the named files find nothing stale
- [x] README.md has no line over 100 characters
- [x] Unit tests, `npm run validate:aidlc`, `npm run test:aidlc-validator` and `status-integrity.cjs` pass
