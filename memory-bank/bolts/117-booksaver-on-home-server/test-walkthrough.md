---
stage: test
bolt: 117-booksaver-on-home-server
created: "2026-11-30T02:53:29Z"
---

## Test Walkthrough: booksaver-on-home-server

### Automated

- Suite 2638 passed in the ARM64 image (`arm64-a4e8ef1`) and 2638 passed, 1 skipped on the admin
  Mac at the last code change (`098e33c`); `ruff` clean; the login page script passes `node --check`.

### Against the real systems

| Criterion | Result |
|-----------|--------|
| Funnel serves HTTPS from outside, WebSocket upgrade passes, private door unreachable outside | Passed 2026-11-29 (construction log) |
| Empty `public/` serves nothing of ours | Passed 2026-11-29 |
| Image `arm64`, suite passes inside | Passed |
| Signed-in check from home verifies a price | **Not met as written**: the owner's only active booking is sold out; the check from home reached production's verdict for it. Accepted by the owner when closing the move on 2026-11-30; every user's checks now run from home, so the next priced check is the evidence |
| Car-rental probe recorded | Home 200 without a challenge, VPS CAPTCHA |
| `/connect` from a phone on mobile data through the public door | Passed after cutover, 2026-11-30T02:43Z, after US-281; the refresh after it found the owner's 3 reservations (1 eligible) |
| Returning from the mail app resumes the login (US-281) | Owner: "it works now" |
| No access log in the Caddy site; nothing published beyond loopback | The site file has no `log`; `docker ps` publishes only Caddy on 127.0.0.1 |

### Issues found

US-280 and US-281, fixed.
