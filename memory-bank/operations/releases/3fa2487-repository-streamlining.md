# Release 3fa2487 — repository streamlining

## Identity and authorization

- Production start: `2026-09-06T22:35:35.095583297Z`.
- PR: https://github.com/romkagribok/booksaver-agent/pull/49
- Merge: `3fa24872d4959598fbb7fc83d0c0c76492f0d08a`, merged at `2026-09-06T22:23:05Z`.
- Tested PR head: `29859319fa5ae6d2ac3e61e2acf8240b5793a0d6`.
- Tested and merged tree: `565bb6eb0f517b36dfaee1ead10f04f26c86fb63`.
- Exact staged and production image:
  `sha256:c29efd5f0f47c583c5af0f3f095db7284276ee2898098e6eff33cc0e0627063d`.
- Staging tag: `booksaver-agent:staging-3fa2487`; OCI revision matches the merge SHA.
- AI-DLC: Intent 024, Bolts 070–072, US 178–183. Device-adaptive PR #48 was integrated.

The user explicitly authorized merge and redeployment, then explicitly waived the unavailable
Cursor Bugbot check for this release. Bugbot returned NEUTRAL because its account/team usage limit
was exhausted; it did not pass. This records a release-specific owner waiver, not a permanent
change to the repository's review gate.

## Verification before promotion

- Integrated Python suite: 1,768 passed; 52 existing deprecation warnings; 36.26 seconds.
- Ruff and strict mypy passed across 115 source files. Source CLI help and diff checks passed.
- Node policy/validator suite: 16 passed. Artifact validator: zero errors; status integrity:
  zero inconsistencies, 72 bolts/24 intents. The 471 historical warnings remain documented.
- Isolated wheel loads all six replay fixtures and excludes retired modules.
- The image was built from `git archive` of the merge SHA, excluding operator/untracked files.
- `pip check`, production config validation, Compose rendering and Caddy validation passed.
- Runtime imports and exact versions passed: browser-use 0.11.13, Playwright 1.62.0, Anthropic 0.125.0.
- All six packaged fixtures and four required noVNC assets were present.
- Real Chromium and the shared Browser Use session host passed mobile viewport, touch, user-agent,
  locale/timezone, synthetic cookie bootstrap, CDP, guards and lifecycle cleanup checks.
  This staging test had loopback-only networking, no production data mount and zero provider calls.

## Live check

After the active login finished, only BookSaver was gracefully stopped. The operator price probe
ran against a temporary database/session copy with the production volume mounted read-only, no
second daemon, and no notification adapters. Its temporary variant removed only the probe's
OWNER_CANARY override, preserving configured `consented_users` routing, Browser Use pricing and
agentic inventory routing. Production configuration was not changed.

The check was admitted and completed successfully. It produced a valid USD price observation from
`authenticated_mobile_web` under `browser-use-price-v1`, with no failure, fallback or guard violation.
The recorded price phase lasted 71,831 ms and cost 137,532 micro-USD ($0.137532); this is the price
phase's recorded cost, not a claim about total inventory-plus-price spend. The probe exited 0.

This provides one owner end-to-end price result through the configured route. It does not establish
all invited-user cases or replace broader live qualification. No booking/cancellation/payment or
final booking action was submitted. The temporary probe container was removed before promotion.

## Production verification

The exact staged image was tagged `latest`; only BookSaver was recreated. Caddy continued running
from its July 26 start time. Operator config/env and persistent data were preserved.

- Expected production image and OCI revision verified.
- BookSaver healthy, zero restarts, not OOM-killed.
- Internal and public HTTPS `/healthz`: HTTP 200. Heartbeat age 10 seconds at initial verification,
  with subsequent heartbeat advancement observed.
- Database schema 18, `quick_check` ok, zero foreign-key violations. The SQLite application version
  comes from `schema_meta`; SQLite `user_version` is unused and remains 0.
- Startup log: zero ERROR, CRITICAL or traceback entries.
- Production routing remains `consented_users`, pricing `browser_use`, inventory `agentic`.
- Deployed dependency versions match the staged checks.
- Independent read-only verification at 22:36 UTC confirmed healthy expected revision/image,
  heartbeat 13 seconds old, config/env byte-identical to backups, backup checksum valid and rollback
  tag matching the saved image. Only SSH 22 and Caddy 80/443 listen publicly, with no active orphan
  Chromium, Chrome, Xvfb, x11vnc or websockify processes anywhere on the host.

## Rollback and retained evidence

- Previous revision: `0ca8b8f8b5ed488bdea1a8351ce70f85c95f747e`.
- Previous image: `sha256:2796dfbe4da781ded933aca7df15e0c89681c0e5f4e2400dc6c157b98216f17c`.
- Rollback tag: `booksaver-agent:rollback-0ca8b8f-pre-3fa2487`.
- Restricted VPS backup directory: `/opt/booksaver-backups/3fa2487-repository-streamlining/`.
- Config/env copies, rollback metadata, quiesced data archive and restricted probe/startup logs
  are retained there. Directory mode 0700; data archive mode 0600, 3,852,245 bytes.
- Data archive SHA256: `9ffcc34c939c0e16208301ddf6a9e6ea4afbb1416781c1909bf62fc91dd6940f`.
- Backup archive listing, quiesced database integrity and foreign-key checks passed.

Rollback consists of retagging the preserved image to `latest` and recreating only BookSaver.
Do not overwrite newer user data with the old archive automatically. No schema migration was
introduced by this cleanup. No rollback was required.

The host had limited disk capacity. Bounded pruning of unused regenerable Docker build cache
reclaimed 3.057 GB before image export. No image, volume, operator file or other task's laboratory
container was removed. Approximately 3 GB remained free after the build.

This post-deployment record and the updated cleanup handoff are saved locally; operational results
are also appended to the merged PR description. The deployed source remains exactly the merge SHA.
