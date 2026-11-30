---
id: 119-cutover
unit: 004-cutover
intent: 042-home-server-migration
type: simple-construction-bolt
status: complete
stories:
  - 001-rehearsal-on-a-copy
  - 002-cutover-with-rollback
created: "2026-11-29T20:17:07Z"
started: "2026-11-30T02:18:19Z"
completed: "2026-11-30T14:41:32Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-11-30T02:18:19Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-11-30T14:40:58Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-11-30T14:40:58Z"
    artifact: test-walkthrough.md
requires_bolts:
  - 117-booksaver-on-home-server
  - 118-backup-and-liveness
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 2
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 3
---

# Bolt: 119-cutover

## Overview

Rehearse BookSaver at home on a copy of production, then move production with the VPS held as rollback for 14 days.

## Objective

After this bolt production runs at home, the read-back is recorded, the rollback was exercised on a copy, and the release record carries the owner's decision on the VPS at the end of the window.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-278: BookSaver is rehearsed at home on a copy of production (001-rehearsal-on-a-copy; Must)
- [ ] US-279: Production moves home with the VPS held as rollback (002-cutover-with-rollback; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [ ] **2. Implement**: Pending → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md
