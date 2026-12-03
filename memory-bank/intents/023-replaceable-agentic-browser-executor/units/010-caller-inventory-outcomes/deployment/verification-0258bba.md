---
version: inventory-0258bba
commit: 0258bba3b00f5956c5745d0a424aa89dacabe548
created: 2026-09-08T22:26:39Z
status: passed
---

# Verification: 0258bba

## Final development and image checks

**1,844 tests passed**, 52 existing warnings, 44.10 seconds. Ruff and mypy across **117** source
files passed. The filtered-view presentation correction had five reproductions and 58 targeted
passing tests before the full gate.

Final image: `booksaver-agent:inventory-0258bba`, immutable ID
`sha256:59740dfc836f97af145503c78f332b09cabaf54ac9fc9c684415d76ec861aa9c`. It reinstalls final source
into the qualified 908f459 base using `/opt/booksaver-releases/0258bba/Dockerfile.qualified-base`;
locked dependencies and browser are unchanged. All offline checks passed, including four installed
source hashes (three unchanged inventory runtime files and the corrected readonly-command file),
clean `pip check`, and Chromium startup/close.

## Staging evidence and limits

The final image's explicit-empty caller replay passed: **EMPTY**, no failure, **zero model cost**,
**29,218 ms**. The outcome remains informational/incomplete and never removes saved records or
creates a price-check receipt from absence.

Father and owner were qualified on the prior exact image 908f459. Inventory-source hashes are
identical in the final image; these two live calls were **not repeated on 0258bba**:

| Prior-image caller | Result | Duration | Model cost |
| --- | --- | --- | --- |
| Father | OBSERVED; 1 accepted/discovered; 0 eligible; incomplete; no failure | 135,661 ms | USD 0.469008 |
| Owner | OBSERVED; 1 accepted/discovered; 1 eligible; incomplete; no failure | 110,314 ms | USD 0.362544 |

The earlier production-image-plus-candidate-source replays (father two accepted records; separate
empty caller) remain historical evidence in `verification-908f459.md`. Different runs' accepted
counts must not be combined or represented as one result. Inventory acceptance is distinct from
price eligibility, actual price comparison, and user Telegram delivery.

## Baseline restoration verified

Before promotion, production revision was `3fa2487`. After staging, the daemon was restored healthy with zero
restarts and OOM false. Internal and public health returned HTTP 200; heartbeat was six seconds old.
SQLite quick check passed, schema was 18, foreign-key violations were zero, required secret presence
was confirmed without exposing values, and backup gzip integrity passed. This is restored-baseline
verification, not candidate production deployment.

## Release gate and production verification: passed

Current-head Cursor Bugbot succeeded for `0258bba`; the merge gate passed with one successful check
and one resolved Cursor thread. PR #50 merged at **2026-09-08T22:26:40Z** as
`98c6c7319d09ee8279417b2e73c5d836f3c97278`. The VPS checkout fast-forwarded to that merge. The exact
staging-tested image `sha256:59740dfc836f97af145503c78f332b09cabaf54ac9fc9c684415d76ec861aa9c`,
labeled source `0258bba3b00f5956c5745d0a424aa89dacabe548`, was promoted at approximately
**2026-09-08T22:27:00Z**; a different merge-labeled image is not implied.

Post-promotion checks passed:

- Runtime healthy, zero restarts, OOM false, heartbeat four seconds old; internal/public HTTP 200.
- SQLite quick check OK, schema 18, zero foreign-key violations; configuration valid, `pip check`
  clean, and required secret presence confirmed without exposing values.
- Caddy up six weeks; only 80/443 public, BookSaver 8080/6080 internal. No Chrome, Xvfb, or VNC
  processes remained after verification.
- Configuration and environment files compared unchanged against backup.
- `data-pre-promotion.tgz` in the existing protected backup directory has mode 0600 and passed
  gzip integrity; the original data archive and rollback image tag are retained. Production data
  was not restored from backup.

Build, development checks, staging, final-head review, merge, and production runtime verification
are complete under the user's standing conditional authorization. Existing monitoring continues.
Native Telegram `/bookings` acceptance remains pending the user's normal interaction; the empty
account does not need another reconnect. This report does not claim a live Telegram interaction,
price comparison, or price eligibility for the father's reservations.

Final release/runtime verification recorded: 2026-09-08T22:29:01Z.
