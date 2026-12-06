---
stage: implement
bolt: 131-install-and-docs-accuracy
created: 2026-12-06T18:15:40Z
---

## Implementation Walkthrough: install-and-docs-accuracy

### Summary

The root compose now runs the login browser in its own container, as production already does; the README and the named stale texts were corrected. No schema change, no deploy.

### Completed Work

- [x] `docker-compose.yml`: `booksaver-login` service under profile `remote-auth`, identical to the home one apart from the profile; `booksaver` on `[default, booksaver-login]`; network `booksaver-login`; stale comments fixed (secrets pointer is `.env.example`, memory note, stop-grace note names `[jev_comparison] arm_timeout_seconds`; 360s unchanged)
- [x] `config.toml.example`: `[remote_auth] browser_worker_url = "http://booksaver-login:7000"`
- [x] `remote_auth/runtime.py`: `WORKER_STUCK_MESSAGE` is host-neutral ("Restart it on the server, from the folder that holds BookSaver's compose file: docker compose restart booksaver-login")
- [x] `tests/unit/test_remote_auth_deployment.py`: isolation test parametrized over both compose files, plus `test_root_login_service_matches_the_home_one` and `test_root_daemon_reaches_the_login_container_and_config_points_at_it`
- [x] `README.md`: all eleven audit points and rewrap (no line over 100 characters): step 3 says Browser Use supplies the session, code builds options, Jev chooses, cars click nothing; recovery and `bookings trace` text removed; "Current state" became "What it includes"; incident paragraph describes the `/connect` login check; install section explains `booksaver-login`; security bullet says the login browser runs in its own secret-less container with the setup above, and inside the main container if `remote_auth.browser_worker_url` is unset; desktop section ties `/connect` to the remote-auth stack, otherwise `booksaver auth import FILE --telegram-user-id <ID>`; VPS runbook "retired and kept as history only"; "Docker Compose deployment" replaces "Docker/systemd deployment"; snapshots removed
- [x] Outside README: `.env.example` (TypeSafe key described as required, paired-comparison text gone, variable empty), `deploy/booksaver.service` comments (not exercised since the VPS was retired 2026-12-01, does not install the `/connect` stack; stale text fixed; `TimeoutStopSec=200s` unchanged), `_SAMPLE_CONFIG` in `src/booksaver/cli/commands.py` (no VPS wording), `pyproject.toml` description (hotel and car bookings), `AGENTS.md` ("model interpretation")
- [x] `src/booksaver/cli/commands.py`: the `auth import` help and docstring no longer say "VPS-compatible" or point at the retired runbook's cookie-import section (found by the stale-phrase grep after the first pass).

### Key Decisions

- **No new ADR**: ADR-067 and ADR-071 already cover the isolated login container.
- **Dead code left alone**: `bookings trace`, canary `agentic status/compare` and price-side incident resolution stay; only the text about them changed.
- **Production**: `deploy/home-server/compose.yml` is unchanged; the new alert wording and sample-config text reach production only with the next deploy, if any. No release record.

### Known Limits

- The login service has no `build:` and relies on Compose reusing the image built by the `booksaver` service; untested here.

Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).
