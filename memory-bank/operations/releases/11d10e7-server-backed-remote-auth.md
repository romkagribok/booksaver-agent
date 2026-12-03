# Release 11d10e7 — server-backed remote authentication

## Release identity

- Released at: `2026-08-16T16:15:02Z`
- Environment: owner-operated production VPS (hostname redacted)
- Source: `main` at `11d10e7b3f1d0b20953a20ca0cead79cb8f6a386`
- Feature head: `d15a5929c3fed9ffbf581fa8c19cb1f44da32303`
- Previous deployed source: `b9217a6a11a583121dcc430bb45776cfc5be2742`
- GitHub delivery: PR #25
- Release scope: remove Booking.com DOM and LLM classification from `/connect` success authority;
  verify candidate cookies twice through the versioned, isolated, read-only Booking server contract;
  and bind the exact verified snapshot to atomic encrypted finalization.

## Review and build evidence

- Cursor Bugbot completed successfully on the final feature head at `2026-08-15T23:24:59Z`.
  The executable merge gate reported one successful current-head check and zero unresolved Cursor
  threads; the pull request had no review comments.
- Pre-merge quality gate: 1,561 tests passed, Ruff clean, strict mypy clean across 118 source
  files, CLI smoke clean, AI-DLC artifact/status integrity clean, and `git diff --check` clean.
- Exact staged image: `booksaver-agent:staging-11d10e7` during validation.
- Production image ID: `sha256:d4df37520ace6a08085632bda1d4f370e23e4839707d5ca0869efb76b4112d70`.
- Image size: 633,068,294 bytes; its OCI revision label matches the merge SHA.
- Runtime imports, CLI/config, Chromium, noVNC assets, persisted qualification, and a writable
  schema-15 database clone passed staging checks.
- No live model qualification was required because this release changes no model profile, prompt,
  or qualification corpus. Persisted `browser-recovery-v4` qualification remains valid for Sonnet
  5 primary recovery and Opus 5 terminal diagnosis.

## Deployment record

The previous image was tagged `booksaver-agent:rollback-b9217a6-pre-11d10e7`. Production
`config.toml`, `.env`, and an online SQLite backup were preserved before promotion. The database
backup passed integrity and foreign-key checks at schema 15 with all baseline aggregates.

The VPS checkout was fast-forwarded to the merge SHA while preserving untracked operator files.
The exact staged image was promoted to `booksaver-agent:latest`, and only BookSaver was recreated.
Caddy stayed running. The disposable database clone, build worktree, and staging tag were removed
after verification; the active and rollback images plus production backups remain.

## Production verification

- Checkout, image label, and active BookSaver image resolve to merge `11d10e7`.
- `booksaver`: healthy, zero restarts, and not OOM-killed.
- `booksaver-caddy`: continuously running since before deployment, zero restarts, and not
  OOM-killed.
- Live Compose and Caddy configurations are valid; persisted Sonnet 5 and Opus 5 corpus-v4
  qualification is valid.
- Database schema 15, integrity `ok`, zero foreign-key violations, and pre-deployment aggregates
  are preserved: three users, four account reservations, two monitoring bookings, 20 check-history
  rows, 20 check traces, 153 scheduled slots, 141 synchronization runs, and three DOM incidents.
- Release-window logs contain only normal Telegram gateway, remote-auth gateway, and daemon startup
  lines; no error, exception, critical entry, or traceback was emitted.
- Telegram Bot API `getMe` and `getMyCommands` succeeded, including `/status`, `/bookings`,
  `/checknow`, and `/connect`.
- Public `/healthz` succeeded; Caddy configuration is valid; public TLS is valid through
  `2026-10-18T23:31:46Z`.
- Booking.com, Telegram, and Anthropic endpoints were reachable from the BookSaver container.
- Only SSH and TCP 80/443 listen publicly. Immediate resources were approximately 29 MiB for
  BookSaver and 18 MiB for Caddy.
- No startup browser burst occurred; the container held only its normal two processes.

## User acceptance

The operator should now run `/connect` and complete Booking.com sign-in. The viewer should remain
open while the fixed server contract reports signed out, then close after two independent positive
server verifications create a bound receipt and atomic finalization commits the encrypted cookie
snapshot. No reservation page structure or model output can authorize this success. Then run
`/status`, `/bookings`, and `/checknow`.

Automated verification did not impersonate a Telegram user or start a second browser coordinator.

## Rollback readiness

- Previous image tag: `booksaver-agent:rollback-b9217a6-pre-11d10e7`.
- Pre-deployment schema-15 database backup: `/data/booksaver.db.pre-11d10e7`.
- Operator backups: `config.toml.pre-11d10e7` and `.env.pre-11d10e7` in
  `/opt/booksaver-agent`.

This release does not change the database schema, so the saved previous image can be retagged as
`latest` and only BookSaver recreated. Restoring the database backup would discard post-deployment
state and therefore requires separate explicit data-loss approval.
