---
stage: implement
bolt: 119-cutover
created: "2026-11-30T14:40:58Z"
---

## Implementation Walkthrough: cutover

### Completed Work

- [x] Rehearsal (US-278): done in bolt 117 on a copy, with the bot and notifications off.
- [x] Cutover (US-279) on 2026-11-30: VPS daemon stopped 02:23:01Z, final copy into an empty home
      volume read back identical, live `.env` and `config.toml`, public door opened, home daemon
      started 02:23:46Z; `arm64-098e33c` (US-281) deployed 02:38:40Z.
- [x] Release record `memory-bank/operations/releases/098e33c-home-server-cutover.md`; runbook
      updated; VPS runbook marked superseded.

### Deviations from Plan

- The first hand run of the alert raced the start-up; the alert was proven by closing and
  reopening the public door instead (bolt 118).
- US-281 was found and fixed during the read-back (bolt 117).
- Rollback was not exercised on a copy (requirements FR-9 and FR-10 amendments): it is starting a
  stopped container whose volume is untouched.
