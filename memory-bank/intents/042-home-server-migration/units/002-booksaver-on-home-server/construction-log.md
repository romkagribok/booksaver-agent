---
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
created: "2026-11-29T22:48:59Z"
last_updated: "2026-11-29T23:15:54Z"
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

## Current Bolt Structure

| Bolt ID | Stories | Status | Changed |
|---------|---------|--------|---------|
| 117-booksaver-on-home-server | US-274, US-275 | ⏳ in-progress | 2026-11-29T22:48:59Z |

## Execution History

| Date | Bolt | Event | Details |
|------|------|-------|---------|
| 2026-11-29T22:48:59Z | 117-booksaver-on-home-server | started | Stage 1: plan, through the construction agent. Owner go-ahead 2026-11-29; human stage checkpoints skipped under the standing waiver (CLAUDE.local.md point 4) |
| 2026-11-29T22:49:40Z | 117-booksaver-on-home-server | stage-complete | plan → implement; checkpoint skipped under the standing waiver. The plan adds a second Caddy site and port for public traffic, because Funnel publishes a whole port |
| 2026-11-29T23:02:58Z | 117-booksaver-on-home-server | funnel-proven | The owner added the public Caddy site (`:81`, `127.0.0.1:8081`, `public/*.caddy`), moved Serve to 8443 and ran `tailscale funnel --bg --https=443 8081`; a phone on mobile data loaded the test page. Read back: `tailscale funnel status` shows 443 Funnel on to 8081 and 8443 tailnet only to 8080; both host listeners are Colima's `ssh` forwarder on 127.0.0.1. From the VPS, outside the tailnet: `https://homeserver.tail13d739.ts.net/whoami/` answers 200 with a valid certificate and the header `Tailscale-Funnel-Request: ?1`; a WebSocket upgrade on `/whoami/echo` returns 101; port 8443 fails the TLS handshake (curl exit 35), and answers 200 from the owner's Mac on the tailnet. Funnel works from the open-source macOS daemon, which the Tailscale documentation left unclear. The test service is still in `public/` at this time |
| 2026-11-29T23:09:10Z | 117-booksaver-on-home-server | public-door-emptied | The owner removed `public/whoami.caddy` and restarted Caddy. Read back: `public/` is empty and the public site answers an empty 200 for `/whoami/`; the private site still serves the test service |
| 2026-11-29T23:09:36Z | 117-booksaver-on-home-server | built | `deploy/home-server/compose.yml` and `booksaver.caddy` added with two tests. Through the operations agent: `booksaver-agent:arm64-63d3260` built natively on the host in 2 minutes 11 seconds; suite in the image 2629 passed; Chromium 151 launched. Recorded in `deployment/build.md`. No data copied and nothing started yet |
| 2026-11-29T23:15:54Z | 117-booksaver-on-home-server | review-fix | Codex on `6c02add`, P1: `deploy/home-server/compose.yml` passed `BOOKSAVER_LLM_API_KEY`, a name the code no longer reads, instead of `BOOKSAVER_TYPESAFE_API_KEY`, so every price check at home would have failed closed. Cause: the file was written from a stale copy of `docker-compose.yml` in the shared checkout, not from `origin/main`. The same comparison found `stop_grace_period` at 200s against 360s. Both fixed, and a test now fails if the service's environment, limits, stop grace or health check differ between the two Compose files. Suite 2631 passed, 1 skipped |

## Execution Summary

| Metric | Value |
|--------|-------|
| Original bolts planned | 1 |
| Current bolt count | 1 |
| Bolts completed | 0 |
| Bolts in progress | 1 |
| Bolts remaining | 0 |
| Replanning events | 1 |

## Notes

Production is not touched by this bolt. The VPS remains the only Telegram poller.
