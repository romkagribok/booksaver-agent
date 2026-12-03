---
unit: 001-isolated-login-browser
intent: 043-isolated-login-browser
created: "2026-12-02T02:59:56Z"
last_updated: "2026-12-03T00:31:11Z"
---

# Construction Log: 001-isolated-login-browser

## Original Plan

**From Inception**: 1 bolt planned
**Planned Date**: 2026-12-02

| Bolt ID | Stories | Type |
|---------|---------|------|
| 121-isolated-login-browser | US-283, US-284, US-285 | simple-construction-bolt |

## Replanning History

| Date | Action | Change | Reason | Approved |
|------|--------|--------|--------|----------|
| 2026-12-02T03:15:01Z | amend-criteria | FR-1 and US-283: "no `BOOKSAVER_` variable" becomes "no secret; no `BOOKSAVER_` variable in any browser or display process"; "`/data` does not exist" becomes "`/data` is an empty root-owned `tmpfs`" | The home-server probe showed the image's `ENV BOOKSAVER_CONFIG` path cannot be unset per service, and the image's `VOLUME /data` created an anonymous writable volume that survives restarts (now overlaid) | Engineering, under the standing waiver |

## Current Bolt Structure

| Bolt ID | Stories | Status | Changed |
|---------|---------|--------|---------|
| 121-isolated-login-browser | US-283, US-284, US-285 | ✅ complete | 2026-12-03T00:31:11Z |

## Execution History

| Date | Bolt | Event | Details |
|------|------|-------|---------|
| 2026-12-02T02:59:56Z | 121-isolated-login-browser | started | Stage 1: plan, through the construction agent. Owner go-ahead 2026-12-02 ("you can proceed to minimal implementation"); human stage checkpoints skipped under the standing waiver (CLAUDE.local.md point 4) |
| 2026-12-02T02:59:56Z | 121-isolated-login-browser | stage-complete | plan → implement; checkpoint skipped under the standing waiver. Playwright's remote protocol was proven locally before the plan was written, so the CDP fallback is not needed |
| 2026-12-02T03:13:30Z | 121-isolated-login-browser | integration-probe | Home server, throwaway image `isolation-test-3a119c2` and network: the real runner reached the sign-in page in about 6 s with a real signed-out baseline from the local headless browser; no `BOOKSAVER_` variable in any Chromium, node, Xvfb, x11vnc or websockify process (a planted canary was stripped); the container restarted after each attempt; the viewer handshake through the passthrough answered 101 with the RFB banner for the right token and nothing for a wrong one. Found and fixed the anonymous `/data` volume. Test resources removed |
| 2026-12-02T03:15:01Z | 121-isolated-login-browser | stage-complete | implement → test; checkpoint skipped under the standing waiver. Worker, remote runner, passthrough, setting, Compose service, ADR-067, runbook section. Full suite 2663 passed, 1 skipped; ruff and mypy clean |
| 2026-12-02T03:18:02Z | 121-isolated-login-browser | stage-complete | test complete; checkpoint skipped under the standing waiver. Production criteria (`docker inspect`, iPhone login, saved session) remain for the operations read-back; the bolt is closed with `bolt-complete.cjs` after it |
| 2026-12-02T03:22:41Z | 121-isolated-login-browser | review-fix | Codex review of PR #140 (P2): the worker's lifetime was frozen at the initial expiry, but viewer activity slides the attempt's deadline up to `ATTEMPT_LIFETIME_CEILING` (30 min), so an active login would be killed after about 11 minutes. The worker's watchdog is now always the ceiling plus 60 s; the daemon keeps enforcing the live deadline and ends the attempt. Test updated; remote-auth tests pass |
| 2026-12-03T00:31:11Z | 121-isolated-login-browser | completed | Production read-back recorded in `memory-bank/operations/releases/a7b133f-isolated-login-browser.md` (status live): container isolation, recycle per attempt, owner iPhone login, session verified and saved, scheduled slots as before. The per-process environment check was not repeated during the owner's login (covered by the integration probe). Paste reliability found in the read-back is handled by intent 045. Closed with `bolt-complete.cjs` |
