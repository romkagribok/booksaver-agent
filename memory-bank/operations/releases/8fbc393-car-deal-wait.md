---
version: car-deal-wait-8fbc393
commit: 8fbc393
created: "2026-12-02T14:30:33Z"
status: deployed-verified
recorded: "2026-12-02T18:06:00Z"
---

# Car checks wait for a fully rendered deal page (intent 044 follow-up)

## Change

Bolt 123 fix, found in the production read-back of `e23436c-car-rentals`. The car check now
re-reads a deal page, for up to 25 s, until it parses: total, free-cancellation line and
pick-up/drop-off times. Before, it stopped as soon as a "Total" heading appeared.

## Artifact and verification

- **PR and review:** PR #142, head `ccee6a7`, merge `8fbc393`. The merge tree equals `ccee6a7`.
  Codex reviewed `ccee6a7`: "Didn't find any major issues".
- **Quality:** 2,733 passed, 1 skipped. Ruff and mypy clean. A new test covers a deal page that
  renders on the third read.
- **Staging:** the 14:20–14:22Z replay on fresh cloned data (release image `e23436c`) read the
  same deal and rejected it for the missing booked inclusion. The fix only lengthens the wait,
  so no further staging run was needed.
- **Image:** `booksaver-agent:arm64-8fbc393` =
  `sha256:6c632ec220d5ce6783a5d59ddef4e7e3812e3518c1c66b7ddec4479c6435f794`, built on the home
  server from `git archive 8fbc393`.
- **Promotion (2026-12-02T14:30:33Z):** container healthy, SQLite `integrity_check` ok,
  schema 27, public health 200. Bookings: 1 active car, 2 active hotels, 13 archived hotels.
- **Rollback:** `docker tag booksaver-agent:rollback-pre-dealwait-8fbc393 booksaver-agent:latest
  && docker compose up -d` (image `e23436c`, same schema).

## Production read-back

User 4's scheduled slot, 2026-12-02T17:47:26Z to 17:49:36Z, completed:
- **Car check (17:48:56Z):** `no_equivalent_offer`, "No equivalent car rental is on offer from
  the same supplier."
  - The Jev run was `cards:50 | plausible:12 | deal_rejected:inclusions`, with 2 calls costing
    USD 0.00018.
  - The deal page was read in full and rejected for the missing booked snow chains: the intended
    outcome, and no saving.
- **Hotel check (17:49:36Z):** "no availability", unchanged.
- **Bookings:** 1 active car, 2 active hotels, 13 archived hotels.
- **Logs since 14:30Z:** only retried Telegram `getUpdates` network errors.
