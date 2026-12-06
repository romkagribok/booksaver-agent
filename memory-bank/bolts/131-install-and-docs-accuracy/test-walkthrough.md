---
stage: test
bolt: 131-install-and-docs-accuracy
created: 2026-12-06T18:15:50Z
---

## Test Walkthrough: install-and-docs-accuracy

### Summary

Unit tests, lint, types and YAML/config parsing. No live Compose run.

### Checks

- [x] `python3 -m ruff check src tests`: All checks passed
- [x] `python3 -m mypy src`: Success, no issues in 121 source files
- [x] `python3 -m pytest` (`PYTHONPATH=src`): 2750 passed, 1 skipped
- [x] Isolation test parametrized over `deploy/home-server/compose.yml` and `docker-compose.yml`; `test_root_login_service_matches_the_home_one` shows the root service equals the production one apart from the profile (US-305)
- [x] `config.toml.example` loaded through `load_config`: remote auth enabled, worker URL `http://booksaver-login:7000` (US-305)
- [x] `docker-compose.yml` parses as YAML with services `booksaver`, `booksaver-login`, `caddy` (US-305)

### Not Done

- No live `docker compose up`: the local Docker daemon is not running and the home server is unreachable (Tailscale off on the admin Mac). `docker compose --profile remote-auth config` (Compose v2.35.1, which needs no daemon) accepts the file and lists `booksaver`, `booksaver-login` and `caddy`; without the profile it lists `booksaver` only. The root login service is shown equal to the production one by test, not by a live run, and reuse of the image built by the `booksaver` service is untested.
- No production deploy or read-back: production uses `deploy/home-server/compose.yml`, unchanged.

Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).
