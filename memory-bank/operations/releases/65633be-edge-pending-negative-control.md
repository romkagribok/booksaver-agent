# Release 65633be — edge-pending remote-auth negative control

## Release identity

- Released at: `2026-08-16T16:50:16Z`
- Environment: owner-operated production VPS (hostname redacted)
- Source: `main` at `65633bed3be858041c17e215eb07e750dbdc955f`
- Feature head: `07fba2b75d2cba9a5d2f9bfab95996655d28ad8e`
- Previous deployed source: `11d10e7b3f1d0b20953a20ca0cead79cb8f6a386`
- GitHub delivery: PR #26
- Release scope: advance the `/connect` server proof contract to v2 and admit Booking's exact
  cookie-free `202 text/html`, empty-body, no-redirect protected response only as negative/pending
  evidence. The two independent exact positive probes remain the sole receipt authority.

## Review and build evidence

- Cursor Bugbot passed on the final feature head. The executable merge gate reported one successful
  current-head check, no review comments, and zero unresolved Cursor threads.
- Pre-merge quality gate: 1,574 tests passed, 92 focused remote-auth/incident tests passed, Ruff was
  clean, strict mypy was clean across 118 source files, CLI smoke passed, AI-DLC artifact/status
  integrity passed, and `git diff --check` was clean.
- Exact staged image: `booksaver-agent:staging-65633be` during validation.
- Production image ID: `sha256:4c68f81647d905c7740fecda5e21faa7a183c8b2be015eaf093bc7674177cf08`.
- Image size: 633,070,226 bytes; its OCI revision label exactly matches the merge SHA.
- Runtime imports, CLI/config, Chromium, noVNC assets, and a writable schema-15 database clone passed
  staging checks.
- A fresh isolated candidate-image probe classified the live Booking response as exactly
  `signed_out / success / html / none / empty`; no body, header, query, cookie, or account data was
  emitted.
- Persisted `browser-recovery-v4` qualification remains valid for Sonnet 5 primary recovery and
  Opus 5 terminal diagnosis. No live model qualification was required because the release changes
  no model profile, prompt, corpus, or model authority.

The first disposable clone command found that a newly created named volume was not writable by the
runtime UID. It failed before validation and did not touch production. The clone was recreated with
SQLite's online backup API and assigned to UID 1000. A later aggregate audit used the obsolete
`dom_incidents` name; rerunning with native `dom_drift_incidents` passed. Both mistakes were confined
to disposable staging resources.

## Deployment record

The prior image was tagged `booksaver-agent:rollback-11d10e7-pre-65633be`. Production `config.toml`,
`.env`, and an online SQLite backup were preserved before promotion. The database backup passed
schema, integrity, and foreign-key checks and was tightened to mode 600.

The VPS checkout was fast-forwarded to the merge SHA while preserving untracked operator files. The
exact staged image was promoted to `booksaver-agent:latest`, and only BookSaver was recreated. Caddy
stayed running. The disposable database volume and staging tag were removed after verification; the
active and rollback images plus production backups remain.

## Production verification

- Checkout, OCI label, active image, and `latest` resolve to merge `65633be`.
- `booksaver`: healthy, fresh heartbeat, zero restarts, and not OOM-killed.
- `booksaver-caddy`: continuously running since before deployment, zero restarts, and not OOM-killed.
- Live Compose and Caddy configurations are valid; persisted Sonnet 5 and Opus 5 corpus-v4
  qualification is valid.
- Database schema 15, `quick_check=ok`, zero foreign-key violations, and pre-deployment aggregates
  are preserved: three users, four account reservations, two monitoring bookings, 20 check-history
  rows, 20 traces, 153 scheduled slots, 141 synchronization runs, and four DOM-drift incidents.
- Release-window logs contain only normal Telegram gateway, remote-auth gateway, and daemon startup
  lines; no error, exception, critical entry, or traceback was emitted.
- Telegram Bot API `getMe` and `getMyCommands` succeeded; `/status`, `/bookings`, `/checknow`, and
  `/connect` remain registered.
- Public `/healthz` returned `ok`; Caddy configuration is valid; TLS is valid through
  `2026-10-18T23:31:46Z`.
- Booking.com, Telegram, and Anthropic were reachable from the candidate/production environment.
- Only SSH and TCP 80/443 listen publicly. Immediate resources were approximately 30 MiB for
  BookSaver and 15 MiB for Caddy.
- No startup browser burst occurred; the container held only its normal init and daemon processes.

## User acceptance

The operator should now run `/connect`. The viewer should open while the exact edge-pending response
is negative, remain open during sign-in, and close only after the unchanged two positive server
probes issue a receipt and atomic persistence succeeds. Then run `/status`, `/bookings`, and
`/checknow`.

Automated verification did not impersonate a Telegram user or start a second coordinator.

## Rollback readiness

- Previous image tag: `booksaver-agent:rollback-11d10e7-pre-65633be`.
- Pre-deployment schema-15 database backup: `/data/booksaver.db.pre-65633be` (mode 600).
- Operator backups: `config.toml.pre-65633be` and `.env.pre-65633be` in
  `/opt/booksaver-agent` (mode 600).

This release does not change the database schema. Runtime rollback requires retagging the saved
image as `latest` and recreating only BookSaver. Restoring the database backup would discard
post-deployment state and therefore requires separate explicit data-loss approval.
