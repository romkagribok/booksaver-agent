---
unit: 002-device-adaptive-login-browser
intent: 016-device-aware-remote-auth-viewer
bolt: 069-device-adaptive-login-browser
release: 0ca8b8f8b5ed488bdea1a8351ce70f85c95f747e
environment: production
verified: 2026-09-06T22:17:35Z
status: verified
---

# Release 0ca8b8f — Device-adaptive login browser

## Authorization and delivery

The owner explicitly requested merge and VPS redeployment to test the completed implementation.
The earlier exception permits skipping Bugbot only when its usage limit is reached.
PR [48](https://github.com/romkagribok/booksaver-agent/pull/48) merged at
2026-09-06T22:15:30Z. Final head:3a27f9ac1892758713a7e85bffa1bd6336b81ffb.
Bugbot's final-head check was neutral and the [usage-limit comment](https://github.com/romkagribok/booksaver-agent/pull/48#issuecomment-5562553726)
confirmed the exception condition. The mandatory merge-gate script rejected the missing successful
review; zero review threads were present. This is an authorized exception, not a clean Bugbot review.

Integrated upstream production4b52ea3 (PR47 diagnostics); renumbered the new work from068/US174–176
to069/US175–177 to avoid upstream IDs. Final full suite:2020 passed,55 existing warnings,40.06s;
Ruff, mypy131files, independent review and AI-DLC artifact/status validation passed.

## Build and staging

Development validation included real local Chromium and automated viewer/lifecycle tests.
The committed candidate tree was streamed to Docker on the VPS, building locked dependencies and
packaged Chromium151 from the repository Dockerfile. Candidate2e2db50 passed viewer discovery but
headed staging found real cropping: desktop emulation1280x800 caused native1288x885 bounds.

Corrected desktop-only behavior uses a native viewport and fixed CDP internal fullscreen before
login navigation. This changes the VPS browser window, not Telegram popup fullscreen. A source-only
application rebuild atop the locked candidate reinstalled the final package with no dependency
changes; pip check passed. Final staged image:sha256:bc50243b4f0bbc82b8ff0644ef47936100956ff0b878c6b3146196f2105e8c3e.

The final installed package passed an isolated network-disabled container smoke with no production
volume or credentials. Six native/web/mobile/unknown discovery cases passed with exact bounded
exchange payloads. Real headed desktop Chromium used screen1280x800, native window/viewport1279x799,
fullscreen, DPR1, no touch, Linux desktop UA. XGetImage sampled all four magenta page-corner markers
inside the actual framebuffer, confirming no cropping. Mobile retained Pixel7 viewport412x839,
DPR2.625, Android Mobile UA and touch. Its preexisting display/window behavior was unchanged.
Packaged noVNC assets, production config validation, Compose and Caddy validation passed.
The smoke container needed a writable temporary home for Chromium crashpad; production already
has a writable container home. No runtime change was needed for that harness restriction.

The merged executable tree matched the staged source. A metadata-only image layer recorded the
merge revision. Production image:sha256:2796dfbe4da781ded933aca7df15e0c89681c0e5f4e2400dc6c157b98216f17c,
tagged booksaver-agent:staging-0ca8b8f8b5ed488bdea1a8351ce70f85c95f747e and promoted to latest.

## Backup and deployment

Previous source:4b52ea3ab6423a581464c5177b4c80a53c819861.
Previous image:sha256:aa67ef15c0ac13f911256696027bb7a87560080018995b304c865c86237db94d.
Rollback tag:booksaver-agent:rollback-4b52ea3-20260906T221549Z.
Encrypted backup:/opt/booksaver-backups/20260906T221549Z-device-login/state.tar.gz.fernet.
Backup bytes:5133540; SHA256:26d023411e96a906bcb079b1fd8763594e767be2ec9245049cad103fa8cb1f63.

BookSaver stopped gracefully before backup. The data/config/environment archive uses the existing
Fernet key, mode0700 directory and mode0600 file. Decrypt round-trip, restored SQLite integrity and
foreign-key checks passed in an isolated temporary container without persisting plaintext archives.
The VPS checkout fast-forwarded with operator files preserved. Only BookSaver was recreated,
starting2026-09-06T22:16:05.31397427Z; Caddy retained its existing container.

## Production verification and monitoring

- Running and healthy; zero restarts; no OOM; heartbeat age13.4seconds.
- Internal HTTP and public TLS /healthz200; exact served viewer matches installed source and CSP,
  no-store and unauthenticated401 behavior preserved. Packaged noVNC modules returned200.
- Installed hashes of all five changed runtime modules match the final local source.
- Schema18; SQLite quick_check ok; no foreign-key violations.
- Read-only Telegram getMe passed; no test message or live login was submitted.
- Startup logs:4lines, zero error/critical/traceback matches.
- Existing heartbeat, Docker health/restart policy and log monitoring remain active.

## Acceptance and rollback

User acceptance remains: fresh desktop /connect, complete login, then run /checknow to qualify
reuse by the unchanged mobile verification/check profiles. Device discovery selects VPS Chromium
presentation, not the user's actual browser. No live login or price-check acceptance is claimed.

Runtime rollback: retag booksaver-agent:rollback-4b52ea3-20260906T221549Z as booksaver-agent:latest,
then from /opt/booksaver-agent run docker compose --profile remote-auth up -d --no-deps --no-build booksaver
and repeat health checks. No schema migration or database restore is needed. Restoring the archive
would discard later state and requires separate approval.
