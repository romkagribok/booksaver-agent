---
id: 126-login-worker-liveness
unit: 001-login-worker-liveness
intent: 046-login-worker-liveness
type: simple-construction-bolt
status: in-progress
stories:
  - 001-worker-cannot-be-jammed
  - 002-owner-told-when-worker-stuck
created: "2026-12-03T00:46:09Z"
started: "2026-12-03T00:47:40Z"
completed: null
current_stage: implement
stages_completed:
  - name: plan
    completed: "2026-12-03T00:47:40Z"
    artifact: implementation-plan.md
requires_bolts: []
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 1
  avg_uncertainty: 1
  max_dependencies: 2
  testing_scope: 2
---

# Bolt: 126-login-worker-liveness

## Overview

A request timeout and a boot identifier in the login worker, and a recycle check in the daemon
that alerts the owner.

## Objective

After this bolt a stalled control request cannot block the worker, and a worker that did not
recycle after an attempt produces one Telegram message to the owner.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-296: A half-sent request cannot jam the login worker (001-worker-cannot-be-jammed; Must)
- [ ] US-297: The owner is told when the login worker did not recycle (002-owner-told-when-worker-stuck; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [ ] **2. Implement**: In progress → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md

## Expected Outputs

- Worker timeout, `/health`, client `health()` and `confirm_recycled()`
- Runner recycle check and `on_worker_stuck`; runtime owner alert
- Tests and a home-server probe
- ADR-071 and a runbook section

## Dependencies

### Bolt Dependencies
- None

### Enables
- None
