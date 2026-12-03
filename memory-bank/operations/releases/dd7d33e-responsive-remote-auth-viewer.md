---
unit: 001-device-aware-remote-auth-viewer
intent: 016-device-aware-remote-auth-viewer
bolt: 067-responsive-remote-auth-viewer
release: dd7d33efddf4be5ef4ab715dbe283d617d8624cb
environment: production
verified: 2026-09-06T21:30:23Z
status: verified
---

# Release dd7d33e — Responsive Telegram login viewer

## Authorization and delivery

The owner explicitly authorized merge and VPS redeployment, including skipping Cursor Bugbot
only when its usage limit was reached. PR [46](https://github.com/romkagribok/booksaver-agent/pull/46)
merged at 2026-09-06T21:25:36Z as `dd7d33efddf4be5ef4ab715dbe283d617d8624cb`.
The final proposed head was `e183f1a64a28ce4e07ae1ad9536ff9bc4e6416f2`.

Bugbot's current-head check completed neutral and its
[comment](https://github.com/romkagribok/booksaver-agent/pull/46#issuecomment-5562264030)
reported "Bugbot couldn't run - usage limit reached". The normal gate was run and rejected
the missing successful review; there were zero review threads and zero unresolved threads.
The owner's specific exception was applied. This is **not a clean Bugbot review**.

## Scope and development validation

- Intent 016, US-173, Bolt 067: supported desktop fullscreen, an explicit fullscreen toggle,
  safe-area-aware layout, and mobile-keyboard-compatible controls.
- The remote mobile framebuffer, noVNC session resizing setting, identity exchange, session
  ownership, browser lease, and Booking.com authentication remain unchanged.
- The initial Bolt 065 / US-170 labels were renumbered to avoid IDs allocated by newer upstream
  work; the fix was rebased onto existing production source `863e9b5` before release.
- **1957 tests passed**, 55 existing warnings; Ruff and strict mypy over 130 source files passed.
- AI-DLC artifact validation had zero errors/warnings; status integrity had zero inconsistencies
  across 67 bolts and 23 intents; whitespace validation passed.
- Independent review found no blocking issue. The final integrated suite includes upstream
  repairs to the six expired-fixture failures observed during initial construction.

## Build and staging

The committed tree was streamed directly to Docker on the VPS, excluding local operator state.
The candidate image was built as `booksaver-agent:staging-e183f1a` with ID
`sha256:bcffe4f2ab1e1e8b315b09b5f25f789bdf46363dbc56ac6e06510631c31886cd`.

An isolated, read-only, network-disabled container exercised the **installed** viewer package
with packaged Chromium and synthetic Telegram/noVNC fixtures. Desktop fullscreen exit/reentry
and resize, mobile explicit fullscreen and keyboard shrink, zero page errors, one signed mock
exchange and one RFB instance passed. All required packaged noVNC assets were present.
The smoke used no production volume, account session, external browser service, or live login.

The candidate validated the production config in a network-disabled one-off CLI container.
Compose and existing Caddy configuration validation passed. Runtime dependency pin checks and
`pip check` passed during the Docker build.

After merge, the executable tree was confirmed identical to the tested candidate. A metadata-only
image layer set the full merge revision; no runtime files changed. Production image:

- Tag: `booksaver-agent:staging-dd7d33e`, promoted to `booksaver-agent:latest`.
- ID: `sha256:cf9dda781419e9e2db9084235878a0a14782a16746450c73b86b4b20117ab8dd`.
- OCI revision: `dd7d33efddf4be5ef4ab715dbe283d617d8624cb`.
- Installed viewer SHA-256: `f4a0b9532a56bc9c7ded3990622c9619588c6e345edb6437c060cb3e3d1417a1`.

## Backup and deployment

- Previous source: `863e9b517b51683de02e60adbb76971c6f4b49c9`.
- Previous image: `sha256:df5b49fe8fc6ed706fb2a757f91c2e988d4aa634f36e14a170c299a66e8c6179`.
- Rollback tag: `booksaver-agent:rollback-863e9b5-20260906T212542Z`.
- Encrypted backup: `/opt/booksaver-backups/20260906T212542Z-responsive-viewer/state.tar.gz.fernet`.
- Backup size: 5,126,540 bytes; SHA-256:
  `602e82ba0916fbfe9a9e75935c493fa19a52b0af3d5ea2afb17acc341b0b3cbe`.

BookSaver was gracefully stopped before archiving its data volume, mounted configuration, and
deployment environment. The archive is Fernet-encrypted using the existing deployment secret key,
inside a mode-0700 directory with mode-0600 file permissions. Decryption round-trip and restored
SQLite integrity/foreign-key checks passed inside the disposable backup container. No state was
restored to production and no plaintext archive was persisted. Retain the current secret key to
recover this archive.

The VPS checkout fast-forwarded to the merge revision while preserving untracked operator files.
Only BookSaver was recreated with the staged image; it started at 2026-09-06T21:27:49.848028337Z.
Caddy retained container ID
`4bb136520ad5b06d22bf4d33dc423443e3941b5d135e976d5b6416fa98f93dc6`.

## Production verification and monitoring

- BookSaver healthy, zero restarts, no OOM kill, fresh heartbeat (6 seconds at verification).
- Both internal HTTP and public TLS `/healthz` returned 200.
- Both routes served the exact updated viewer for a synthetic `/connect/deploy-smoke-bolt067`
  GET after nonce normalization, with no-store and the original deny-by-default CSP.
- Unauthenticated session requests returned the expected 401; no live exchange was posted.
- Served noVNC RFB and keyboard/keysyms assets returned 200.
- Installed viewer hash matched the source/staged package exactly.
- Schema 18, SQLite quick-check `ok`, zero foreign-key violations.
- Telegram `getMe` read-only dependency check passed; no user message was sent.
- Startup log scan: four lines, zero error/critical/traceback matches.
- Initial idle memory approximately 32 MiB of 2 GiB; CPU 0.04%; no OOM or restart loop.
- Only Caddy publishes 80/443. BookSaver 8080/6080 remain private.
- Existing daemon heartbeat, Docker health checks/restart policy and logs remain the monitoring
  mechanism; no parallel service, recurring task or new notification channel was created.

## User acceptance and rollback

The deployed page and host-bridge behavior are verified. Actual native Telegram client fullscreen
behavior remains a human acceptance check: open a fresh `/connect` in Telegram Desktop and verify
the larger viewer. Older or unsupported clients retain the fallback; this release does not claim
a live Booking.com sign-in or price-check result.

For runtime rollback, retag `booksaver-agent:rollback-863e9b5-20260906T212542Z` as
`booksaver-agent:latest`, then from `/opt/booksaver-agent` run
`docker compose --profile remote-auth up -d --no-deps --no-build booksaver` and repeat health checks.
No database restore is needed for this presentation-only change. Restoring the archive would
discard later state and requires separate explicit approval.
