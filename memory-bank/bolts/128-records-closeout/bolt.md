---
id: 128-records-closeout
unit: 001-records-closeout
intent: 048-maintenance-closeout
type: simple-construction-bolt
status: in-progress
stories:
  - 001-shipped-work-closed
  - 002-stranded-evidence-merged
  - 003-docs-match-today
created: "2026-12-03T23:41:53Z"
started: "2026-12-03T23:46:28Z"
completed: null
current_stage: test
stages_completed:
  - name: plan
    completed: "2026-12-03T23:46:28Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-03T23:54:23Z"
    artifact: implementation-walkthrough.md
requires_bolts: []
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 1
  avg_uncertainty: 1
  max_dependencies: 1
  testing_scope: 1
---

# Bolt: 128-records-closeout

## Overview

Records and docs close-out before maintenance mode.

## Objective

After this bolt every shipped artifact is closed, stranded release evidence is on `main`, and the docs describe what runs today.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-299: Every shipped piece of work is closed in the records (001-shipped-work-closed; Must)
- [ ] US-300: Release evidence left outside main is merged (002-stranded-evidence-merged; Must)
- [ ] US-301: The README and deployment docs describe what runs today (003-docs-match-today; Should)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [ ] **3. Test**: In progress → test-walkthrough.md

## Expected Outputs

- Closed intents, units, stories, bolts; final release statuses; story-index sync
- Committed release records from worktrees
- README, VPS runbook banner, Dockerfile header

## Dependencies

### Bolt Dependencies
- None

### Enables
- None
