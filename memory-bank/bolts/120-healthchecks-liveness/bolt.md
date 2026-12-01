---
id: 120-healthchecks-liveness
unit: 003-backup-and-liveness
intent: 042-home-server-migration
type: simple-construction-bolt
status: complete
stories:
  - 003-healthchecks-dead-man
created: "2026-11-30T14:53:25Z"
started: "2026-11-30T14:53:25Z"
completed: "2026-12-01T00:57:16Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-11-30T14:53:25Z"
    artifact: implementation-plan.md
requires_bolts:
  - 118-backup-and-liveness
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 1
  avg_uncertainty: 1
  max_dependencies: 1
  testing_scope: 1
---

# Bolt: 120-healthchecks-liveness

## Overview

Replace the GitHub Actions liveness check with a healthchecks.io dead-man check pinged from the home server.

## Objective

Pings every five minutes while BookSaver is healthy; the owner receives healthchecks.io's Telegram alert when the container stops and its recovery message when it returns; the workflow and its secrets are removed.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [x] US-282: healthchecks.io tells the owner when the server goes dark (003-healthchecks-dead-man; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [ ] **2. Implement**: Pending → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md
