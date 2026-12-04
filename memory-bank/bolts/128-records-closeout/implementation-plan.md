---
stage: plan
bolt: 128-records-closeout
created: 2026-12-03T23:46:28Z
---

## Implementation Plan: records-closeout

### Objective

Close every shipped artifact honestly, merge stranded release evidence, and refresh the docs.

### Deliverables

- Intent 029 / bolt 097: stories marked superseded by ADR-061 and bolt 098 where the design
  changed; release 2938b8f verified through the d0424de and 21694ab read-backs; bolt closed.
- Intent 030 unit 004 / bolt 101: the unused `BOOKSAVER_LLM_API_KEY` line removed from
  `.env.example` (by the owner; permission rules keep agents out of `.env*`); bolt closed.
- Intent 040 / bolt 113: release 8fab90f read-back written with its limits; bolt closed.
- Intent 042 / bolt 116: implement and test walkthroughs; seven-day soak recorded as 4 of 7 days,
  accepted by the owner; criteria without evidence descoped; bolt closed.
- Intent 045 / bolt 125: owner confirmed the single-paste login; release cf125c9 verified; bolt closed.
- Intent 003: status `complete`; stale "Planned" unit wording fixed; superseded stories noted.
- Release records d19f7b5, e6452e6, 7b18adc: final status with pointers to where the outcome is recorded.
- Stranded evidence: records 0ca8b8f, 11d10e7, 65633be, dd7d33e, 4b52ea3, 3fa2487, the unit
  023-010 deployment notes, and the repository-streamlining preflight and cleanup report edits.
- README, VPS runbook banner, Dockerfile header.
- `story-index.md` in step with story files.

### Dependencies

- `bolt-complete.cjs` only closes bolts that are `in-progress`; descopes are written first because
  it marks every listed story complete.

### Technical Approach

Evidence comes from the research of 2026-12-03 (release records, construction logs, read-only
production queries). Nothing is ticked without evidence; anything unverifiable is descoped in
writing.

### Acceptance Criteria

- [ ] `status-integrity.cjs` reports no inconsistency; `validate:aidlc` has no errors
- [ ] No artifact of intents 003, 029, 030, 040, 042, 045 is open
- [ ] Every stranded item has a disposition in the walkthrough
