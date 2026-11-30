---
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
phase: construction
status: in-progress
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T22:48:59Z"
---

# Unit Brief: BookSaver on the home server

## Purpose

Run BookSaver natively on ARM64 on the host and publish its login page through Tailscale Funnel and Caddy, without touching production.

## Scope

### In Scope
- Native `linux/arm64` image build and qualification on the host.
- Compose and Caddy configuration for the home layout: localhost-only ports, Funnel in front.
- `public_url` and `BOOKSAVER_AUTH_DOMAIN` for the new address.
- Rerun of the issue #1 car-rental probe from the home address (result recorded only).

### Out of Scope
- Production data and the Telegram poller (unit 004).
- Car-rental checks (separate intent).

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-5 | BookSaver qualified on ARM64 | Must |
| FR-6 | Public login page without an open port | Must |

## Stories

| Story | Title | Priority | Bolt |
|-------|-------|----------|------|
| US-274 | BookSaver runs natively on ARM64 | Must | 117-booksaver-on-home-server |
| US-275 | Users reach the login page through Funnel and Caddy | Must | 117-booksaver-on-home-server |
| US-280 | The session check recognises Booking.com's sign-out answer as served at home | Must | 117-booksaver-on-home-server |
| US-281 | The login page reconnects after the user switches apps | Must | 117-booksaver-on-home-server |

## Success Criteria

- [ ] The image is `arm64`, the suite passes inside it, and a signed-in check verifies a price from the home address.
- [ ] A `/connect` login completes from a phone on mobile data while the outside port scan stays empty.
- [ ] The car-rental probe result from the home address is recorded.
