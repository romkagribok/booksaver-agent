---
version: arm64-a4e8ef1
environment: home-rehearsal
verified: "2026-11-30T00:50:36Z"
status: passed
---

## Verification Report: arm64-a4e8ef1

Outbound address of the home server during these runs: 208.38.237.87 (the provider's shared
address). Every signed-in step used the owner's session only, on a clone of the copy that the
probe throws away; nothing was written to the copy and no message was sent.

### Signed-in check of the owner's booking

`scripts/price_check_probe.py`, which enters through the same method as `/checknow`.

- ❌ **On `arm64-63d3260`** (00:37:51Z): accepted, then `unavailable` after 13 seconds with
  `provider_failure`; no page read, no model call. Cause below; fixed by US-280.
- ✅ **On `arm64-a4e8ef1`** (00:44:44Z to 00:46:48Z): the saved session was verified; the
  reservations refresh ended `observed` with 3 accepted, 0 rejected, 12 actions, in 82 seconds;
  the price run read the property page (15 rooms, 15 rates) with 17 model calls in 40 seconds.
- **Verdict**: `no_equivalent_offer`, the property shows no availability for the dates. This is
  the same verdict production reached for the same booking at 17:54Z on 2026-11-29, with the
  same diagnostic line and the same 17 model calls.

### Baseline Comparison (production on the VPS, same booking, 2026-11-29T17:54Z)

- **Reservations refresh**: 116 s → 82 s, same 3 reservations accepted.
- **Price run**: 27 s → 40 s, same rooms, rates and verdict.

### Why the first run failed

The application's cookie-less account probe, three requests from each machine at 00:40Z:

| From | Status | Server | `x-amzn-waf-action` | `content-type` | Classified |
|------|--------|--------|--------------------|----------------|------------|
| VPS | 202, empty | CloudFront | `challenge` | `text/html` | pending |
| Home | 302 to `account.booking.com/auth/oauth2` | nginx | none | none | retry later |

Booking.com does not challenge this page from the home address, where it does from the VPS. The
classifiers demanded `text/html` on the redirect and so could not read the cleaner answer.

### Car-rental probe (issue #1), anonymous, the application's mobile Chromium, 00:47Z

| URL | VPS | Home |
|-----|-----|------|
| `cars.booking.com/` | 405, `x-amzn-waf-action: captcha`, "Let's confirm you are human" | 200, no challenge, the car-rental landing page |
| `cars.booking.com/search-results?...` | 405, `captcha` | 200, no challenge; the page shows the searched place and dates, then "Oops - something went wrong" where results belong |

No challenge was met at home, and none was attempted on the VPS. Whether the results list
loads in this browser is not established: the query was written from the spike's notes, and a
missing parameter and a refusal look the same from here. That question belongs to issue #1.

### Production after these runs

- ✅ **The owner's session on the VPS still works.** The next scheduled check there ran at
  01:16:05Z: reservations refresh `complete`, 3 accepted in 79 seconds, the same verdict as
  before. Two signed-in runs from the home address with a copy of the session did not sign
  production out. One user and one day; it does not show how long two addresses can share a session.

### Not verified

- **A verified price.** The owner has one active booking and its property is sold out for the
  dates, in production as well. US-274's criterion asks for a verified price; what is shown is
  that the home server reaches the same verdict as production. A priced check waits for a
  booking with availability or for the rehearsal in bolt 119.
- **Other users' sessions** from the home address: not used, by the owner's instruction.
- **The login through the public door** (US-275): not started, see the construction log.

### Conclusion
passed: the fixed image runs a signed-in check from the home address with the same result as
production, and the car-rental pages are reachable from home without a challenge.
