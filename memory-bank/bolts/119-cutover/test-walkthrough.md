---
stage: test
bolt: 119-cutover
created: "2026-11-30T14:40:58Z"
---

## Test Walkthrough: cutover

| Criterion | Result |
|-----------|--------|
| VPS stopped before home started | 02:23:01Z before 02:23:46Z |
| Completed scheduled slot at home | Three: 08:42:51Z, 13:03:36Z, 14:09:53Z |
| Delivered message | `/checknow` result and post-login refresh message to the owner, sent by the daemon at home; the two alert messages went through the same bot from GitHub |
| `/connect` login at home | 02:43Z, owner, phone on mobile data |
| Row counts match the stop | Identical at 02:23:30Z |
| Session status per user, before vs after first check at home | All three `ready` before and after |
| Owner's decision on the VPS | Cancel after the window ends 2026-12-14 |

### Issues found

US-281 (fixed). The liveness workflow's schedule is unreliable (finding in the release record).
