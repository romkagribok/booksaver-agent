---
id: 125-reliable-mobile-paste
unit: 001-reliable-mobile-paste
intent: 045-reliable-mobile-paste
type: simple-construction-bolt
status: complete
stories:
  - 001-paste-arrives-whole
created: "2026-12-03T00:24:10Z"
started: "2026-12-03T00:24:10Z"
completed: "2026-12-03T23:47:17Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-03T00:24:10Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-03T00:29:31Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-03T00:30:02Z"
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

# Bolt: 125-reliable-mobile-paste

## Overview

Raise the viewer's paste key gap from 50 ms to 150 ms and replace silent paste drops during a
reconnect with a status message.

## Objective

After this bolt `viewer.py` paces pasted keys at 150 ms and every paste path that cannot insert
while the viewer is reconnecting says so. Production is changed only later, through the
operations agent. Human stage checkpoints skipped under the owner's standing waiver
(CLAUDE.local.md point 4).

## Stories Included

- [ ] US-295: A pasted code arrives whole, and a dropped paste says so (001-paste-arrives-whole; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md (checkpoint skipped under the standing waiver)
- [x] **2. Implement**: Complete → implementation-walkthrough.md (checkpoint skipped under the standing waiver)
- [x] **3. Test**: Complete → test-walkthrough.md (checkpoint skipped under the standing waiver). Closed with `bolt-complete.cjs` after the release read-back

## Expected Outputs

- `viewer.py` pacing and messages; gateway page test assertions; home-server probe at the new pacing

## Dependencies

### Bolt Dependencies
- None

### Unit Dependencies
- None

## Success Criteria

- [ ] All US-295 criteria met (the real-login criterion in the release read-back)
- [ ] Full suite, ruff and mypy pass

## Notes

- Evidence for the pacing value: the home-server probe in the intent's requirements.
