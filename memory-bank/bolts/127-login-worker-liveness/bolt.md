---
id: 127-login-worker-liveness
unit: 001-login-worker-liveness
intent: 047-login-worker-liveness
type: simple-construction-bolt
status: complete
stories:
  - 001-worker-cannot-be-jammed
  - 002-owner-told-when-worker-stuck
created: "2026-12-03T00:46:09Z"
started: "2026-12-03T00:47:40Z"
completed: "2026-12-03T01:20:48Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-03T00:47:40Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-03T01:06:08Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-03T01:06:08Z"
    artifact: test-walkthrough.md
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

# Bolt: 127-login-worker-liveness

## Overview

A request timeout and a boot identifier in the login worker, and a recycle check in the daemon
that alerts the owner.

## Objective

After this bolt a stalled control request cannot block the worker, and a worker that did not
recycle after an attempt produces one Telegram message to the owner.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [x] US-297: A half-sent request cannot jam the login worker (001-worker-cannot-be-jammed; Must)
- [x] US-298: The owner is told when the login worker did not recycle (002-owner-told-when-worker-stuck; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [x] **3. Test**: Complete → test-walkthrough.md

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
