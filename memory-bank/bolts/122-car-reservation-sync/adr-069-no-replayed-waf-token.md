---
id: ADR-069
status: accepted
created: 2026-12-02T03:45:00Z
bolt: 122-car-reservation-sync
---

# ADR-069: The browser never replays the login's AWS WAF token; no CAPTCHA is ever solved

## Context

On 2026-12-01 every `cars.booking.com` page opened with a user's saved session returned "Human
Verification". The same pages loaded for the same browser stack logged out. With only the saved
`aws-waf-token` cookie expired, everything loaded signed in, including signed-in discounts. That
token was minted by the remote-auth login browser, which has a different fingerprint, and
replaying it looks like a stolen token to the stricter car site.

## Decision

`CodeOwnedSessionBootstrap` restores every saved Booking cookie except `aws-waf-token*`.
Booking's own silent challenge then issues a fresh token to this browser. A CAPTCHA page is never
solved or bypassed; it ends the run as a provider failure. The network guard keeps blocking
CAPTCHA hosts. Booking's WAF SDK host stays blocked: staging on 2026-12-02 loaded every car page
without it once the token was not replayed.

## Consequences

- Car pages load signed in; hotel pages are unaffected (staging check in bolt 122).
- The token the browser exports in its refreshed session is dropped again at the next start.

## Alternatives

- **Fingerprint changes or a CAPTCHA solver:** evasion, rejected.
- **Separate sessions per site:** they would not fix the replay.
