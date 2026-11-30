---
stage: plan
bolt: 117-booksaver-on-home-server
created: "2026-11-29T22:48:59Z"
---

## Implementation Plan: booksaver-on-home-server

### Objective

Publish a public door on the home server with Tailscale Funnel (US-275) and run a natively built
ARM64 BookSaver behind it (US-274), without touching production. The VPS stays the only Telegram
poller throughout.

### Started before bolt 116 is closed

Bolt 116 waits only on its seven-day soak and a power-return test. Recorded as a reorder in unit
001's construction log.

### What was read on 2026-11-29 before planning

- Host: Tailscale daemon 1.104.7, Serve working to Caddy on `127.0.0.1:8080`, WebSocket upgrade
  passes through Serve and Caddy. Colima 4 CPUs, 4 GiB.
- Tailscale documentation: Funnel listens only on 443, 8443 and 10000; the same port cannot be
  both Serve and Funnel; Funnel needs HTTPS certificates, MagicDNS and the `funnel` node attribute
  (approved from a link the command prints); the Funnel page contradicts itself about which macOS
  variants support it. It is in beta and has unpublished bandwidth limits.
- Repository: `Dockerfile` has no architecture pin and pins `playwright 1.62.0`; the image has no
  test tools (`dev = ["ruff", "pytest", "mypy"]` is an extra). `docker-compose.yml` carries its
  own Caddy on 80/443, which the home layout does not use. `[remote_auth] public_url` must match
  the public address. VPS: x86_64, BookSaver using about 280 MB of a 2 GB limit.

### Design decision: two doors on Caddy

Funnel publishes a whole port. If it pointed at Caddy's one site, every service behind Caddy
would become public. Caddy therefore gets two sites on two loopback ports:

| Door | Caddy site | Host port | Tailscale | Who reaches it |
|------|-----------|-----------|-----------|----------------|
| Private | `:80`, imports `sites/*.caddy` | `127.0.0.1:8080` | `tailscale serve --https=8443` | Tailnet devices only |
| Public | `:81`, imports `public/*.caddy` | `127.0.0.1:8081` | `tailscale funnel --https=443` | The internet |

A service is private unless a file for it is deliberately placed in `public/`. Private Serve moves
from 443 to 8443 so that the public address has no port in it:
`https://homeserver.tail13d739.ts.net`. TLS ends in `tailscaled` on the host; the hop to Caddy is
loopback inside the machine.

### Deliverables

US-275, step 1: prove Funnel with the throwaway test service, before BookSaver depends on it
- Caddy: second site and second published port as above; `public/whoami.caddy` for the test.
- `tailscale funnel --bg --https=443 8081`; move Serve to 8443.
- From a phone on mobile data with Tailscale off: the page loads over HTTPS. From the VPS: a
  WebSocket upgrade returns 101. From the tailnet: the private door still answers on 8443 and is
  not reachable from the VPS.
- Then remove `public/whoami.caddy`, so the public door serves nothing until BookSaver is behind it.
- If Funnel does not work from this daemon or drops the WebSocket: stop, and take the fallback
  order in the requirements to the owner.

US-274: ARM64 image
- Repository: `deploy/home-server/compose.yml` (BookSaver alone, on the `edge` network, no
  published port, 2 GB limit, the same health check and stop grace period as `docker-compose.yml`)
  and `deploy/home-server/booksaver.caddy` (`/websockify` to 6080, the rest to 8080, no access
  log). These are copied to `/opt/srv/booksaver` and `/opt/srv/caddy/public` on the host.
- Build on the host from a source archive, so no repository credential lives on the server:
  `git archive <sha> | ssh homeserver 'docker build -t booksaver-agent:home-<sha7> -'`.
- Suite inside the image: a throwaway container from the built image with the `dev` extra and
  `tests/` added, `pytest` run as the image's user.
- Through the operations agent (build, deploy and verification): a copy of the production
  `/data` volume, `.env` and `config.toml` brought to the host; `config.toml` with the Telegram
  bot and notifications off and `public_url` set to the Funnel address; one signed-in mobile-web
  check of one of the owner's bookings.
- The issue #1 car-rental probe run from the host; result recorded; a challenge is never solved.

US-275, step 2: BookSaver's login behind the public door
- `public/booksaver.caddy` in place; the owner completes a `/connect` login from a phone on
  mobile data against the home copy.

Runbook: the two doors, the Funnel and Serve commands, the build command, and BookSaver's section.

### Amendment, 2026-11-30: one story added, and how the check is run

Found by the rehearsal, recorded in the construction log.

US-280: the sign-out answer as served at home
- From the home address a cookie-less request for `secure.booking.com/myaccount.html` gets a 302
  to `account.booking.com/auth/oauth2` from `nginx` with an empty body and no `content-type`
  header. From the VPS the same request gets the edge's 202 pending answer.
- `classify_account_response` (`infrastructure/browser/session_maintenance.py`) and
  `_classify_response` (`infrastructure/remote_auth/network_session.py`) accept that redirect
  only with `content-type: text/html`. Both additionally accept an absent `content-type`. Target
  host, path and every other rule are unchanged, and any other media type is still refused.
- Tests for both classifiers: absent header is signed out; a wrong media type is not.
- Rebuild the image at home from the merged commit and rerun the check.

How the signed-in check is run
- The daemon is not started on the copy in this bolt. Its scheduler would check every user's
  bookings from the home address, and the owner approved a check of their own booking only.
- The check is `scripts/price_check_probe.py`, which ships in the image: it enters through the
  same method as `/checknow`, works on its own clone of the data, sends nothing, and refuses a
  booking that is not the owner's.
- `[remote_auth]` is off in the copy's configuration for now, because the configuration refuses
  remote login with the Telegram bot off. US-275's login therefore needs a bot the home copy can
  poll without colliding with production: a decision for the owner, asked before that step.
- The data copy is made with `deploy/home-server/export_data.py`, kept in the repository with a
  test because the cutover (bolt 119) takes the same copy again.
- The home `.env` carries a placeholder instead of the bot token, so the copy cannot poll or
  send with production's token even by mistake. The real token goes in at cutover (bolt 119).

### Dependencies

- The owner for: approving Funnel in the Tailscale admin console, the phone tests, the `/connect`
  login.
- The VPS as an outside vantage point for the public tests, and as the source of the data copy.
- Bolt 116's host, Tailscale, Colima and Caddy.

### Technical Approach

Funnel first, because it is the assumption the whole design rests on and it costs minutes to
test. The data copy contains every user's encrypted session and the secret key; it is moved over
SSH between the two machines, never through a third party, and is deleted from the home server if
the bolt is abandoned. With the Telegram section disabled the home copy cannot poll the bot token.

### Acceptance Criteria

- [ ] Funnel serves the public door over HTTPS from outside the tailnet, including a WebSocket
      upgrade; the private door is not reachable from outside the tailnet.
- [ ] With no file in `public/`, the public address serves nothing of ours.
- [ ] US-274: image architecture `arm64`; suite passes inside it; a signed-in check verifies a
      price from the home address with the bot and notifications off; the car-rental probe result
      is recorded.
- [ ] US-275: a `/connect` login completes from a phone on mobile data; the Caddy configuration
      has no access log; `docker ps` and `lsof` show nothing published beyond loopback.
- [ ] US-280: both classifiers read the home sign-out answer; the owner's saved session gets past
      verification at home.
- [ ] The runbook covers the two doors and BookSaver.
