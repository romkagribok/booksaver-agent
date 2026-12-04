---
stage: implement
bolt: 128-records-closeout
created: 2026-12-03T23:54:23Z
---

## Implementation Walkthrough: records-closeout

### Summary

Shipped work left open in the records is closed with written evidence or descopes, release
evidence found outside `main` is committed, and the README describes car rentals and the home
server. Bolts were closed only with `bolt-complete.cjs`, after the stories carried their notes.

### Structure Overview

Records only, plus README and a Dockerfile comment. Evidence comes from release records,
construction logs, read-only production reads on 2026-12-03 and two owner answers.

### Completed Work

- [x] Intent 029 / bolt 097 - US-240 and US-241 criteria descoped as superseded by ADR-061 and bolt 098; US-242 shipped criteria ticked, the rest descoped or noted as met in part; release `2938b8f` verified through the `d0424de` and `21694ab` read-backs; bolt closed
- [x] Intent 040 / bolt 113 - release `8fab90f` read-back (post-deploy syncs; ended-cancellation path not observable in production; rendering evidenced on staging); bolt closed
- [x] Intent 042 / bolt 116 - implement and test walkthroughs from the construction log; runbook section 7 read back in full; soak read after 4 days with no sleep event and accepted by the owner; USB keyboard and router isolation descoped; bolt closed
- [x] Intent 045 / bolt 125 - owner confirmed the single-paste login (`connect` 00:45:12Z); release `cf125c9` verified; bolt closed
- [x] Intent 003 - status `complete`; unit briefs 004 and 005 and two legacy story bodies no longer say Planned or Ready; US-025, US-034, US-035 note what superseded them
- [x] Release records `d19f7b5`, `e6452e6`, `7b18adc` - `deployed-verified` with pointers to where the outcome is recorded
- [x] Stranded evidence committed - `0ca8b8f`, `11d10e7`, `65633be`, `dd7d33e` (main clone), `4b52ea3` (agentic-browser-executor worktree), `3fa2487` and the preflight and cleanup-report edits that unblock it (slop-cleanup worktree), unit 023-010 `deployment/` (main clone; identical copy in invited-user-refresh)
- [x] Superseded leftovers, not committed - intent 020 draft in worktree 9955 (number collision; never left inception), unit 025 `deployment/` copies in session-continuity (older than `main`), intent 026 planning copies in jev-price-comparison-plan, 20 commits on detached `browser-use-bookings` (branch deliberately deleted, bolt 072), performance-audit worktrees (dropped by owner decision), `.codex-artifacts/` demo media (not repository content)
- [x] `README.md` - car rentals, generic server wording, home-server runbook link, login isolation per ADR-067 and ADR-071
- [x] `Dockerfile` - header no longer calls it the VPS image
- [x] `story-index.md` - rows for intents 029, 040, 042, 045 match the story files

### Key Decisions

- **Old-format release records keep their format**: 19 records without a `status:` line hold their verification in prose; adding status lines would not add evidence
- **Bolts 050 and 051 unchanged**: both already carry completion timestamps (2026-08-17); the review's flag was stale
