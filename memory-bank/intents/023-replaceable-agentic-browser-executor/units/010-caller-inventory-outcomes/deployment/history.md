---
unit: 010-caller-inventory-outcomes
created: 2026-09-08T22:14:28Z
status: complete
---

# Deployment History

## Final candidate 0258bba

Evidence recorded 2026-09-08T22:26:39Z.

- PR #50 final candidate source: `0258bba3b00f5956c5745d0a424aa89dacabe548`.
- Image `booksaver-agent:inventory-0258bba`, ID
  `sha256:59740dfc836f97af145503c78f332b09cabaf54ac9fc9c684415d76ec861aa9c`.
- Built from the qualified 908f459 image by reinstalling final source; locked dependencies and
  browser unchanged. Recipe: `/opt/booksaver-releases/0258bba/Dockerfile.qualified-base`.
- Four installed-source hashes verified, including the corrected presentation file; offline
  dependency/browser checks passed. Final development gate: 1844 tests, Ruff, mypy117.
- Final-image explicit-empty staging passed: no failure, zero model cost, 29218 ms. Father/owner
  were qualified on 908f459 with identical inventory-source hashes; no final-image rerun claimed.
- Baseline restoration passed: healthy, zero restarts, OOM false, internal/public HTTP 200,
  heartbeat six seconds, SQLite quick check OK, schema 18, zero foreign-key violations,
  required secret presence true, and backup gzip integrity check passed. No secret values recorded.
- Final current-head Bugbot succeeded; gate passed with one successful check and one resolved
  Cursor thread. PR #50 merged at 2026-09-08T22:26:40Z as
  `98c6c7319d09ee8279417b2e73c5d836f3c97278`.
- VPS checkout fast-forwarded to `98c6c73`; the exact tested image `59740dfc...`, labeled source
  `0258bba`, was promoted at approximately 2026-09-08T22:27:00Z.
- Production runtime verification passed. Native Telegram `/bookings` acceptance remains pending
  the user's normal interaction; the empty-account caller does not need another reconnect.

## Candidate 908f459

- PR #50; source commit `908f459bb1647be9a199f48d68fa8d124f5fb15b`.
- Development verification passed: 1,839 tests, Ruff, mypy over 117 source files.
- Isolated caller verification passed on the production image plus candidate source: two current
  reservations for the father; a non-destructive explicit-empty result for the second caller.
- Image built: `booksaver-agent:inventory-908f459`, immutable ID
  `sha256:508150e8e8f7f3f63d7ae1e56554dbd804cbdd53ad73091594338ff0a7e903b3`.
- Exact-image offline development checks: passed; runtime/dependency/source/fixture/asset checks
  and Chromium 151.0.7922.34 `about:blank` launch/close passed.
- Exact-image staging: callers 3, 4, and 1 all passed serially, notifications disabled and production
  volumes read-only. Results are in `verification-908f459.md`.
- Baseline restored after staging: healthy, zero restarts, OOM false, public health OK.
- Bugbot found a filtered-view presentation edge; the fix passed 58 targeted tests, Ruff, and
  mypy117. Its full gate then passed 1844 tests (52 existing warnings, 44.10 seconds); the new final
  image/smoke and fresh current-head Bugbot result remain pending.
- Current-head Bugbot/release review: pending.
- Production deployment and candidate verification: pending; no deployment event recorded.

## Pre-promotion baseline (historical)

`3fa2487` was the production revision restored after final-image staging, before promotion. Restoration
confirmed running/healthy, zero restarts, OOM false, internal/public HTTP 200, and heartbeat six
seconds old. SQLite quick check passed at schema 18 with zero foreign-key violations; required
secret presence and backup gzip integrity checks passed. Caddy remained up; only 80/443 were published,
with BookSaver 8080/6080 internal. These checks describe the baseline restored after isolated replay,
not deployment of the new image.

## Authorization and rollback boundary

The user's standing authorization covers build, staging, and production for the verified
straightforward correction without repeated routine checkpoints. It does not waive final-head
review or staging verification. Retain the existing `3fa2487` deployment configuration/image as the
rollback baseline after promotion. Backup created at
`/opt/booksaver-backups/20260908-inventory-908f459`: directory mode 0700; config, environment, and
archive files mode 0600. `booksaver-agent:rollback-pre-inventory-908f459` retains the baseline image
with observed ID prefix `c29efd5`; the complete ID has not been supplied to this record. No schema
migration or absence authority is introduced. Append actual staging, production, and restoration
evidence as observed.

Build/offline/staging-start evidence recorded: 2026-09-08T22:17:00Z.

All-three-caller staging and restore evidence recorded: 2026-09-08T22:22:25Z.

## Production promotion and verification

Recorded 2026-09-08T22:29:01Z. PR #50 merge: `98c6c7319d09ee8279417b2e73c5d836f3c97278`.
Runtime image: `sha256:59740dfc836f97af145503c78f332b09cabaf54ac9fc9c684415d76ec861aa9c`, source
label `0258bba3b00f5956c5745d0a424aa89dacabe548`; checkout merge and image source are deliberately
recorded separately. Promotion occurred approximately 2026-09-08T22:27:00Z.

Runtime healthy, zero restarts, OOM false, heartbeat four seconds; internal/public health HTTP 200.
SQLite quick check OK, schema 18, zero foreign-key violations; config valid, `pip check` clean, and
required secret presence confirmed without values. Caddy remained up six weeks, only 80/443
published, BookSaver 8080/6080 internal. No Chrome, Xvfb, or VNC processes remained after verification.
Config and environment files matched their backups unchanged.

The original data archive remains retained. A fresh `data-pre-promotion.tgz` backup under the
existing backup directory was mode 0600 and passed gzip integrity. Production data was not restored;
the rollback image tag remains preserved. Build/dev/staging/prod runtime verification completed.
Native Telegram `/bookings` and any subsequent price-result acceptance remain explicitly pending.
