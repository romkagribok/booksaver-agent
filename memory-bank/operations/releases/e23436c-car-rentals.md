---
version: cars-e23436c
commit: e23436c
created: "2026-12-02T06:16:24Z"
status: deployed-verified
recorded: "2026-12-02T18:06:00Z"
---

# Booking.com car rentals: sync, signed-in price checks and alerts (intent 044)

## Change

Bolts 122–124 (US-286 to US-294), GitHub issue #1.

- **Sync** reads confirmed car cards from the trip page's Apollo data and the car reservation
  page by code. It stores each rental as a `product_type='car'` booking with `car_facts`
  (schema v27, ADR-068).
- **Session bootstrap** no longer replays the login's `aws-waf-token` (ADR-069).
- **Price check** runs a signed-in phone search by coordinates, local times, supplier and
  `prefcurrency`:
  - code parses the cards;
  - Jev compares each car class with the booked one (twice, 0.8);
  - up to three deal pages prove the total against the car rules (ADR-070).
- **Network guard** also allows `*.edge.sdk.awswaf.com`, Booking's silent challenge, which car
  search results need. CAPTCHA hosts stay blocked.
- **Text:** car alerts and car-aware replies in `/bookings`, `/checks`, `/savings`, `/checknow`
  and stall notices.

## Artifact and verification

- **PR and review:** PR #141, head `05c544d`, merge `e23436c`.
  - Codex reviewed six rounds and every finding was fixed. The fixes covered:
    - unreadable or changed car facts;
    - unreadable searches;
    - currency mismatch;
    - deal-over-card terms, payment timing and car identity;
    - desk evidence;
    - stall holds.
  - Final review of `05c544d`: "Didn't find any major issues".
  - The merge tree equals `05c544d`.
- **Image:** `booksaver-agent:arm64-e23436c` = `sha256:6e7ed1ee5a1eb65da8ad86cc1f0cbd9dfa151629a7545a25f71ae7c5da14bd1f`,
  built on the home server from `git archive e23436c`. It is identical to the staged image of
  `05c544d`.
- **Quality:** 2,732 passed, 1 skipped (`pytest -n 8`). Ruff and mypy clean. The AI-DLC
  validators report 0 errors; the two status notes belong to intent 043.
- **Staging** (kit `/opt/srv/carstage-20261202`): cloned production data, data volume read-only,
  no notifications, daemon paused and restored healthy on every run.
  - User 4's live Malpensa rental was stored with every fact, eligible and monitored.
  - The car check on `05c544d` (06:12–06:14Z) read the signed-in search: 50 cards, 12 plausible,
    Jev matched the class, and the deal was proven and rejected for a missing booked inclusion.
    The outcome was `no_equivalent_offer`, "No equivalent car rental is on offer from the same
    supplier."
  - Hotel reservations and bookings for users 1 and 4 were identical to production.
  - Details are in the bolt 122–124 test walkthroughs.
- **Promotion** (2026-12-02T06:16:24Z):
  - Pre-deploy backup `~/booksaver-backups/pre-cars-e23436c.tar` (21,166,080 bytes, kept outside
    the nightly rotation).
  - Rollback image tag `booksaver-agent:rollback-pre-cars-e23436c` (`a7b133f`).
  - Container healthy. Schema 27 applied at 06:16:19Z. SQLite `integrity_check` ok. Public
    health 200. Caddy unchanged. Hotel bookings unchanged (2 active, 13 archived).
- **Rollback:** restore `pre-cars-e23436c.tar` with the runbook's restore steps, then
  `docker tag booksaver-agent:rollback-pre-cars-e23436c booksaver-agent:latest && docker compose up -d`.
  Schema 26 code cannot read v27 `bookings`, so restore the data before starting the old image.

## Production read-back

**User 4's scheduled slot, 2026-12-02T13:55:47Z to 13:58:08Z, completed:**
- **Sync:** stored the Malpensa rental as an active `product_type='car'` booking (Budget,
  Premium, 2027-01-27 to 2027-02-01, EUR 281.95, refund deadline 2027-01-25). Hotel bookings
  were unchanged.
- **Car check (13:57:45Z):** recorded `extraction_failed`. The Jev run was
  `cards:50 | plausible:12 | deal_unread`, with 2 calls costing USD 0.00018.
- **Diagnosis:** a staging replay of the same check on fresh cloned data (14:20–14:22Z) read the
  deal and rejected it for the missing booked inclusion (`no_equivalent_offer`), so the miss was
  intermittent. The deal wait accepted the "Total" heading before the amount and terms had
  rendered. The follow-up release `car-deal-wait` waits for a fully parsable deal page.
- **User 4's hotel check (13:58:08Z):** "no availability", as before this release.
- **Logs since 06:16Z:** only Telegram `getUpdates` network errors, retried; nothing from this
  release.

Verified under the follow-up release `8fbc393-car-deal-wait`. User 4's 17:48:56Z car check read
the signed-in search and the deal page and recorded `no_equivalent_offer` (deal rejected for the
missing booked inclusion).
