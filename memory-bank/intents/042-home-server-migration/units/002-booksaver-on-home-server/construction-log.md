---
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
created: "2026-11-29T22:48:59Z"
last_updated: "2026-11-30T02:53:29Z"
---

# Construction Log: 002-booksaver-on-home-server

## Original Plan

**From Inception**: 1 bolt planned
**Planned Date**: 2026-11-29

| Bolt ID | Stories | Type |
|---------|---------|------|
| 117-booksaver-on-home-server | US-274, US-275 | simple-construction-bolt |

## Replanning History

| Date | Action | Change | Reason | Approved |
|------|--------|--------|--------|----------|
| 2026-11-29T22:48:59Z | reorder | Started while bolt 116 is still open | 116 waits only on a seven-day soak and a power-return test; nothing here depends on either | Engineering, under the standing waiver |
| 2026-11-30T00:41:15Z | add-story | US-280 added to bolt 117 | The rehearsal found that the session classifiers do not recognise the sign-out redirect as the home address receives it (no `content-type`); a code change that US-274 excludes | Engineering, under the standing waiver |
| 2026-11-30T02:33:26Z | add-story | US-281 added to bolt 117 | The owner's first login through the public door failed when switching to the mail app for the code | Engineering, under the standing waiver |

## Current Bolt Structure

| Bolt ID | Stories | Status | Changed |
|---------|---------|--------|---------|
| 117-booksaver-on-home-server | US-274, US-275, US-280, US-281 | ⏳ in-progress | 2026-11-30T02:33:26Z |

## Execution History

| Date | Bolt | Event | Details |
|------|------|-------|---------|
| 2026-11-29T22:48:59Z | 117-booksaver-on-home-server | started | Stage 1: plan, through the construction agent. Owner go-ahead 2026-11-29; human stage checkpoints skipped under the standing waiver (CLAUDE.local.md point 4) |
| 2026-11-29T22:49:40Z | 117-booksaver-on-home-server | stage-complete | plan → implement; checkpoint skipped under the standing waiver. The plan adds a second Caddy site and port for public traffic, because Funnel publishes a whole port |
| 2026-11-29T23:02:58Z | 117-booksaver-on-home-server | funnel-proven | The owner added the public Caddy site (`:81`, `127.0.0.1:8081`, `public/*.caddy`), moved Serve to 8443 and ran `tailscale funnel --bg --https=443 8081`; a phone on mobile data loaded the test page. Read back: `tailscale funnel status` shows 443 Funnel on to 8081 and 8443 tailnet only to 8080; both host listeners are Colima's `ssh` forwarder on 127.0.0.1. From the VPS, outside the tailnet: `https://homeserver.tail13d739.ts.net/whoami/` answers 200 with a valid certificate and the header `Tailscale-Funnel-Request: ?1`; a WebSocket upgrade on `/whoami/echo` returns 101; port 8443 fails the TLS handshake (curl exit 35), and answers 200 from the owner's Mac on the tailnet. Funnel works from the open-source macOS daemon, which the Tailscale documentation left unclear. The test service is still in `public/` at this time |
| 2026-11-29T23:09:10Z | 117-booksaver-on-home-server | public-door-emptied | The owner removed `public/whoami.caddy` and restarted Caddy. Read back: `public/` is empty and the public site answers an empty 200 for `/whoami/`; the private site still serves the test service |
| 2026-11-29T23:09:36Z | 117-booksaver-on-home-server | built | `deploy/home-server/compose.yml` and `booksaver.caddy` added with two tests. Through the operations agent: `booksaver-agent:arm64-63d3260` built natively on the host in 2 minutes 11 seconds; suite in the image 2629 passed; Chromium 151 launched. Recorded in `deployment/build.md`. No data copied and nothing started yet |
| 2026-11-29T23:15:54Z | 117-booksaver-on-home-server | review-fix | Codex on `6c02add`, P1: `deploy/home-server/compose.yml` passed `BOOKSAVER_LLM_API_KEY`, a name the code no longer reads, instead of `BOOKSAVER_TYPESAFE_API_KEY`, so every price check at home would have failed closed. Cause: the file was written from a stale copy of `docker-compose.yml` in the shared checkout, not from `origin/main`. The same comparison found `stop_grace_period` at 200s against 360s. Both fixed, and a test now fails if the service's environment, limits, stop grace or health check differ between the two Compose files. Suite 2631 passed, 1 skipped |
| 2026-11-30T00:36:56Z | 117-booksaver-on-home-server | data-copied | Owner go-ahead 2026-11-29 ("Proceed"). Through the operations agent: `compose.yml`, `.env` and `config.toml` placed in `/opt/srv/booksaver` (mode 700; the two secret-bearing files 600). The `.env` has a placeholder for the bot token and no `BOOKSAVER_AUTH_DOMAIN`; `config.toml` has `[telegram_bot]` and `[remote_auth]` off and `public_url` set to the Funnel address. The `/data` volume was streamed VPS to home over SSH through the owner's Mac without touching its disk: SQLite through the backup API, then every other file except `booksaver.pid`, `heartbeat` and the bind-mounted `config.toml`. Read back on both sides: integrity `ok`; 3 users, 15 bookings, 288 schedule slots, 24 tables; all four session-directory files identical by SHA-256; 20 snapshots. `booksaver config validate` passes at home. Production was not stopped or changed |
| 2026-11-30T00:37:51Z | 117-booksaver-on-home-server | check-blocked | `scripts/price_check_probe.py` on the copy, owner's one active booking: accepted, then `unavailable` in 13 seconds with `provider_failure`, no page read and no model call. The daemon was not started, see the plan amendment |
| 2026-11-30T00:40:10Z | 117-booksaver-on-home-server | cause-found | A cookie-less run of the application's own account probe from both machines, three requests each. VPS: 202, `x-amzn-waf-action: challenge`, CloudFront, classified pending. Home: 302 to `account.booking.com/auth/oauth2`, `nginx`, empty body, no `content-type`, no challenge header; classified retry-later because the classifier demands `text/html` on the redirect. The home address is therefore not challenged on this page, where the VPS is; the application cannot read the cleaner answer. Routed through the master and inception agents: US-280 |
| 2026-11-30T00:42:30Z | 117-booksaver-on-home-server | fix | Through the construction agent, US-280: both classifiers accept the sign-in redirect with an absent `content-type`; any other media type and any other target are still refused. Six test cases added. Suite on the admin Mac 2637 passed, 1 skipped; `ruff` and `mypy` clean |
| 2026-11-30T00:46:48Z | 117-booksaver-on-home-server | check-passed | Through the operations agent: `arm64-a4e8ef1` built at home (suite in the image 2638 passed) and the probe rerun. Session verified, reservations refresh `observed` with 3 accepted in 82 seconds, price run read 15 rooms and 15 rates with 17 model calls; verdict `no_equivalent_offer`, identical to production's for this booking. A verified price was not obtained because the owner's only active booking is sold out for its dates, in production too. Recorded in `deployment/verification-arm64-a4e8ef1.md` |
| 2026-11-30T00:47:19Z | 117-booksaver-on-home-server | cars-probe | Anonymous, in the application's mobile Chromium. VPS: 405 with `x-amzn-waf-action: captcha` on both URLs. Home: 200 and no challenge on both; the search page shows the place and dates and then an error where results belong, cause not established. No challenge was attempted anywhere |
| 2026-11-30T01:18:03Z | 117-booksaver-on-home-server | production-read-back | The owner's next scheduled check on the VPS ran at 01:16:05Z, after the two signed-in runs from the home address: reservations refresh `complete`, 3 accepted in 79 seconds, verdict `no_equivalent_offer` as before. Using the same saved session from the home address did not sign production out. Codex review of `e37e9ef`: no findings |
| 2026-11-30T01:22:11Z | 117-booksaver-on-home-server | review-fix | Codex on `e6ed743`, P2: the runbook's refresh command extracted a new copy over the old volume, which would keep a session file that a user had deleted in production since the first copy. The refresh now removes the volume first (`docker compose down -v`), in the runbook and in the script's own instructions. The copy made on 2026-11-30 went into a new volume, so it holds nothing stale |
| 2026-11-30T02:33:26Z | 117-booksaver-on-home-server | fix | Owner's report from the phone after cutover: returning from Outlook with the verification code showed "connection was lost". noVNC 1.6.0 in the image reports a socket dropped while connected as clean, and the viewer reconnected only on unclean drops. Through the construction agent: the clean condition removed, test assertion added, page script passes `node --check`, viewer tests 23 passed |
| 2026-11-30T02:38:40Z | 117-booksaver-on-home-server | deployed | Through the operations agent: `arm64-098e33c` (PR #134, merged `9ad94c5`) built at home before the merge and confirmed equal to `main`'s code after it; production at home switched to it; healthy; the login page served from outside carries the fix |
| 2026-11-30T02:43:31Z | 117-booksaver-on-home-server | login-passed | The owner's `/connect` login from a phone on mobile data through the public door completed, including the switch to Outlook for the code ("it works now"); the refresh after it found 3 reservations, 1 eligible. US-275 and US-281 verified |
| 2026-11-30T02:53:29Z | 117-booksaver-on-home-server | completed | Implement and test walkthroughs written. US-274's verified-price criterion not met as written (the owner's only active booking is sold out); accepted by the owner when closing the move. Closed with `bolt-complete.cjs` |

## Execution Summary

| Metric | Value |
|--------|-------|
| Original bolts planned | 1 |
| Current bolt count | 1 |
| Bolts completed | 0 |
| Bolts in progress | 1 |
| Bolts remaining | 0 |
| Replanning events | 3 |

## Notes

Production is not touched by this bolt. The VPS remains the only Telegram poller.
