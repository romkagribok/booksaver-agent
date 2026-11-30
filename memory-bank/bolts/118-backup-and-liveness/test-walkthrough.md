---
stage: test
bolt: 118-backup-and-liveness
created: "2026-11-30T02:53:29Z"
---

## Test Walkthrough: backup-and-liveness

| Criterion | Result |
|-----------|--------|
| Down after up sends `ALERT:` | Run 46340671462, 02:24Z, public door closed: `previous=up current=down`, send succeeded |
| Up after down sends `RECOVERED:` | Run 46340771334, 02:25Z, door reopened: `previous=down current=up`, send succeeded |
| No change sends nothing | Run 46340540931, 02:23Z: `previous=up current=up`, no send |
| A copy exists, 600 in a 700 directory | `data-20261130T022548Z.tar`, 21,125,120 bytes, `-rw-------` in `drwx------` |
| A copy extracts and matches | Into a scratch volume: `integrity_check` ok, 3 users, 15 bookings, 3 session files; scratch volume deleted |
| 14 kept | The retention rule on 17 scratch files selects the 3 oldest |

The first scheduled nightly run is at 04:15 local time on 2026-11-30 (09:15Z); its result is read
in the cutover read-back that follows the first scheduled slot.
