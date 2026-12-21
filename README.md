# BookSaver Agent

![BookSaver Agent logo](assets/booksaver-logo.png)

BookSaver is a self-hosted Python agent that watches refundable Booking.com hotel
reservations and free-cancellation car rentals for a cheaper equivalent offer. It re-runs the
search with the original dates, occupancy or rental details and alerts the right user.
Reservation changes happen independently in Booking.com; BookSaver never cancels, books, pays,
or runs a rebooking workflow.

> [!WARNING]
> BookSaver is experimental personal-use software, not a hosted service. Booking.com UI changes,
> account state, and datacenter-IP controls can break live checks even when the test suite passes.
> Automated access may violate Booking.com's terms. Read the [full disclaimer](docs/DISCLAIMER.md)
> and validate the tool with your own refundable booking before relying on it.

## Project status: maintenance mode

All planned features are shipped: hotel reservations and free-cancellation car rentals. Since
2026-12-04 BookSaver is in maintenance mode: no new features are planned, Dependabot security
updates are on, and bug reports go to the
[issue tracker](https://github.com/romkagribok/booksaver-agent/issues).

## What it includes

- price checks in a local Chromium opened through a pinned Browser Use browser session, with
  TypeSafe's Jev as the only model provider;
- same-property, dates, occupancy, room-type, currency, and refundability checks;
- car rental checks: same supplier, desk, local times, transmission, extras and payment timing,
  unlimited mileage, and the same or a better class. A separate alert shows each verified
  same-airport terminal alternative at least five units below the booked price, even when
  the original desk is cheaper. These alternatives stay out of savings history. The check
  reads up to three deals from signed-in mobile web. App and checkout totals can differ.
  The local check trace lists anonymous card prices, decisions, and search limits.
- local SQLite history, redacted traces, and savings alerts;
- automatic authenticated-account reservation discovery with visible eligibility reasons;
- a private Telegram interface with owner-issued, single-use invites and per-user isolation;
- encrypted, user-scoped Booking.com sessions;
- Docker Compose deployment and an opt-in HTTPS `/connect` login flow for a trusted server;
- a noVNC-compatible, deny-by-default login viewer with native mobile-keyboard controls;
- immediate same-user `/connect` recovery after a viewer is closed or abandoned;
- complete user purge across SQLite and encrypted sessions, plus Booking.com-only login navigation.

The [story index](memory-bank/story-index.md) records the delivery history and the
[decision index](memory-bank/standards/decision-index.md) the accepted architecture.

## How it works

1. You connect your Booking.com account; BookSaver synchronizes positively observed reservations,
   preserves unseen saved rows when a refresh is partial or fails, and uses only current-run,
   upcoming, refundable observations for monitoring.
2. Three times per UTC day by default, BookSaver gives each user one randomized slot in a different
   broad part of the day. At each slot it synchronizes that user's account once, then opens a fresh
   authenticated mobile Chromium context for every eligible booking. `/checknow` remains available
   for an immediate check.
3. Every price check runs in a fresh local Chromium profile, opened through the pinned Browser
   Use browser session. BookSaver's code builds the search and reads the page. TypeSafe's Jev
   only chooses among options that code offers it, such as which control to click, which line
   names the room, and which amount is the whole-stay total; code parses every amount.
   Car-rental checks click nothing: Jev compares car classes and code reads each deal page.
   Every physical action is code-authorized; reservation, checkout, payment, cancellation,
   credential, MFA/captcha, arbitrary navigation, shell, clipboard, upload, and download
   capabilities are absent.
4. Only a cheaper, currency-aligned, still-refundable equivalent offer becomes a savings result.
5. Telegram or email reports the result. You independently review and make any change in
   Booking.com; the next synchronization observes the updated account state.

Every check is locally traceable with `booksaver checks trace <CHECK_ID>`.

Agentic price traces include a versioned `price_validation` event for successful and rejected
observations. It records query/terminal rejection, all failed per-offer evidence checks, actual
room-match/selection outcomes, and bounded lexical room hints. Inspect `offers[].selection` for
room mismatch or other exclusions, and `offers[].evidence_rejections` for missing/conflicting
all-in, refundability, completeness, or currency evidence. Up to 20 offers are detailed; the total
and omitted counts are explicit. Room hints are recognized words, not semantic equivalence
claims; missing words mean unmentioned, not absent. Raw room labels, page text, screenshots,
refundability prose, and secrets are not added to these diagnostics. This instrumentation does
not change which offers are accepted or invoke additional models.

Send `/status` to see your next regular UTC slot. BookSaver tracks results separately for each
reservation. If one page stalls, it continues with the others when it can verify the same trip.
After 24 hours without a conclusive check, BookSaver sends a stall notice. A verified price,
confirmed unavailability or a confirmed lack of matching offers can end a stall. An uncertain
price leaves the last verified saving and its timestamp unchanged.

BookSaver can retry missed or inconclusive checks in up to two extra batches per user per UTC
day. The first waits at least two hours and the second at least four. Each retry refreshes
the account and checks only eligible, unchanged targets. Regular slots take priority. Retries
share the existing check and Jev spending limits. Regular slots, retry claims and daily check
counts survive restarts.

TypeSafe's Jev (`BOOKSAVER_TYPESAFE_API_KEY`) is the only model provider and is required for
price checks and for the reservation-facts part of account syncs. The only `[agent]` setting is
`max_job_cost_usd` (USD 1.00 by default); keys from older config files are ignored. Every active
user uses Jev:

```toml
[agentic_browser]
price_executor = "jev"
disclosure_version = "typesafe-visible-booking-page-v1"
```

The Docker build installs the exact resolved runtime graph from `requirements.lock`; this is
intentional because Browser Use 0.11.13 has broad transitive dependency ranges. Telemetry, cloud
sync, external version checks, downloads, persistent screenshots, and stock Browser Use actions are
disabled by the BookSaver adapter.

### Jev as the price method

`[agentic_browser] price_executor = "jev"` (ADR-056) runs Jev behind the provider-neutral price
port. Browser Use opens a fresh local Chromium, and BookSaver injects encrypted Booking.com
cookies through a code-owned local CDP connection. On hotel pages BookSaver performs only
guarded clicks and scrolls; it constructs the trusted search URL and proves authentication
independently. The executor returns observations only. BookSaver still verifies property, dates,
occupancy, authentication, Genius evidence, currency, all-in totals, explicit refundability, room
equivalence, and the cheapest valid offer before any savings alert, and an executor failure is
terminal for that check. Invited users always require current versioned `/connect` disclosure
consent.

The result is what check history, session refresh, and savings alerts are based on. Jev needs
`BOOKSAVER_TYPESAFE_API_KEY` and is bounded by the model pin, per-check call cap, and daily cost
cap in `[jev_comparison]`, a section that keeps its old name so existing configs still load.
Each run's provider cost and a content-free diagnostic are kept in `jev_price_runs`
(`booksaver comparison report`).

## Recommended setup: private Telegram bot on your server

### Prerequisites

- a host that runs Linux containers with Docker Compose v2 (tested on a Linux server and on
  macOS with Colima; Windows with WSL2 should work but is untested), 2 GB RAM minimum for the
  containers, and a DNS name if `/connect` is enabled;
- a private Telegram bot token from BotFather and your numeric Telegram chat ID;
- a TypeSafe API key (`BOOKSAVER_TYPESAFE_API_KEY`), required for price checks and account syncs;
- acceptance of the trust boundary: the server runs the temporary login browser and must be under
  your control.

### Install

```bash
git clone https://github.com/romkagribok/booksaver-agent.git
cd booksaver-agent

cp .env.example .env
cp config.toml.example config.toml
chmod 600 .env config.toml
```

Fill in `.env`, set `owner_chat_id` in `config.toml`, and set the same HTTPS hostname in
`BOOKSAVER_AUTH_DOMAIN` and `remote_auth.public_url`. Then start and verify the stack:

```bash
docker compose --profile remote-auth up -d --build
docker compose ps
docker compose logs -f booksaver
```

The `remote-auth` profile starts Caddy for HTTPS and `booksaver-login`, a separate container
that runs the temporary `/connect` login browser with no secret, configuration or volume
(ADR-067). `config.toml.example` already points the daemon at it with
`remote_auth.browser_worker_url`.

In a private chat with the bot, send `/start`, then `/connect`. BookSaver discovers your
Booking.com reservations automatically. Use `/bookings` to refresh the account inventory and see
why any reservation is ineligible for price-drop checks. Bare `/checknow` immediately shows saved
caller-owned choices; selecting one runs a single fresh inventory verification and immediate price
check through the coordinator.
The first real Booking.com check is a required deployment test; datacenter IPs can encounter bot
walls (cars.booking.com CAPTCHA-walled a VPS address where a home connection was not).

After a `/connect` login, code checks the signed-in Booking.com page before saving the session.
If that page no longer matches what the code expects, BookSaver opens a content-free maintenance
incident and alerts only the configured owner. Inspect encrypted local evidence with
`booksaver incidents list` and `booksaver incidents inspect <INCIDENT_ID>`; bundles expire after
seven days and are never sent through Telegram.

The owner's deployment runs on a home server set up from
[romkagribok/home-server](https://github.com/romkagribok/home-server) (Colima, Tailscale Funnel,
shared Caddy). BookSaver's part of it, including deploys, nightly copies and liveness pings, is in the
[home-server runbook](memory-bank/operations/home-server-runbook.md). The
[VPS deployment runbook](memory-bank/operations/vps-deployment-runbook.md) is retired and kept as
history only: its config examples are out of date, so follow this README, `config.toml.example`
and `.env.example` instead.

## Local development and desktop operation

Python 3.11+ is required.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium

booksaver init
booksaver config validate
booksaver --help
```

`booksaver init` creates `~/.booksaver/config.toml` with mode `0600`. For a desktop operator,
enable the Telegram bot in that file, export the required `BOOKSAVER_*` values, and run
`booksaver run`. `/connect` needs the remote-auth stack from the Docker setup above: a public
HTTPS name plus Xvfb, x11vnc, websockify and noVNC, which the image provides. Without it, give
each admitted user a session with `booksaver auth import FILE --telegram-user-id <ID>`, using
cookies exported from their own browser.

Useful CLI commands include `bookings list`, `checks list`, `checks trace`, `savings list`,
and `auth status|delete|import`. Run any command with `--help` for its full arguments.

## Data, model, and security boundaries

- Configuration, SQLite data, encrypted sessions, and traces stay in the configured
  local data directory. Backups contain sensitive booking data and must be protected.
- Secrets are read from environment variables, never from committed configuration:
  `BOOKSAVER_TELEGRAM_BOT_TOKEN`, `BOOKSAVER_TYPESAFE_API_KEY`, `BOOKSAVER_SECRET_KEY`, and
  optional `BOOKSAVER_SMTP_PASSWORD`.
- BookSaver does not intentionally send cookies, passwords, MFA codes, or raw API keys to the model.
  It sends bounded rendered page text to TypeSafe's Jev. Rendered content can include account or
  booking details; use a provider/data policy you accept.
- `/connect` keeps credentials out of Telegram and BookSaver forms, but the browser executes on the
  server. With the setup above it runs in its own secret-less container (ADR-067) whose worker
  the owner is alerted about if it stops recycling (ADR-071); a compromised host could still
  observe login input. If `remote_auth.browser_worker_url` is unset, the login browser runs
  inside the main container instead.
- Telegram access is owner/invite only. There is no public-bot mode and no BookSaver-operated
  backend.

## Development

Install the Python development extras and existing Node validation dependencies before running
the repository quality gate:

```bash
python3 -m pip install -e ".[dev]"
npm ci
python3 -m ruff check src tests
python3 -m mypy src
python3 -m pytest
npm run test:aidlc-validator
npm run validate:aidlc
```

Accepted requirements, decisions, and delivery history live in [`memory-bank/`](memory-bank/).
The installed specs.md AI-DLC framework lives in [`.specsmd/aidlc/`](.specsmd/aidlc/). Tool-specific
agent files are discovery adapters; the framework and memory bank are the authoritative sources.

## License and disclaimer

Released under the [MIT License](LICENSE). BookSaver is not affiliated with, endorsed by, or
sponsored by Booking.com or Booking Holdings Inc. See [`docs/DISCLAIMER.md`](docs/DISCLAIMER.md).
