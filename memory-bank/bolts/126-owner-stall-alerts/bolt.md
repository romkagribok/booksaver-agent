---
id: 126-owner-stall-alerts
unit: 001-owner-stall-alerts
intent: 046-owner-stall-alerts
type: simple-construction-bolt
status: complete
stories:
  - 001-owner-hears-of-stalls
created: "2026-12-03T00:49:24Z"
started: "2026-12-03T00:50:58Z"
completed: "2026-12-03T02:33:33Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-03T00:50:58Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-03T00:55:33Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-03T00:55:33Z"
    artifact: test-walkthrough.md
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

# Bolt: 126-owner-stall-alerts

## Overview

Send the owner a content-free Telegram line when a non-owner user's stall or recovery notice is delivered.

## Objective

After this bolt `_report_monitoring_stalls` follows each non-owner user notice with one best-effort
owner line. Production is changed only later, through the operations agent. Human stage checkpoints
skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-296: The owner hears when another user's monitoring stalls or recovers (001-owner-hears-of-stalls; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md (checkpoint skipped under the standing waiver)
- [x] **2. Implement**: Complete → implementation-walkthrough.md (checkpoint skipped under the standing waiver)
- [x] **3. Test**: Complete → test-walkthrough.md (checkpoint skipped under the standing waiver). Closed with `bolt-complete.cjs` after the release read-back

## Expected Outputs

- Owner message builders, coordinator owner send, shared admin label, unit tests

## Dependencies

### Bolt Dependencies
- None

### Unit Dependencies
- None

## Success Criteria

- [ ] All US-296 criteria met
- [ ] Full suite, ruff and mypy pass

## Notes

- Origin: closed GitHub issue #5.
