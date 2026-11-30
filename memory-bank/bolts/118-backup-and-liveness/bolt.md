---
id: 118-backup-and-liveness
unit: 003-backup-and-liveness
intent: 042-home-server-migration
type: simple-construction-bolt
status: complete
stories:
  - 001-encrypted-off-site-backup
  - 002-alert-when-dark
created: "2026-11-29T20:17:07Z"
started: "2026-11-30T02:18:19Z"
completed: "2026-11-30T02:55:35Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-11-30T02:18:19Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-11-30T02:53:29Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-11-30T02:53:29Z"
    artifact: test-walkthrough.md
requires_bolts:
  - 116-home-server-host
enables_bolts:
  - 119-cutover
requires_units: []
blocks: false
complexity:
  avg_complexity: 1
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 2
---

# Bolt: 118-backup-and-liveness

## Overview

Nightly encrypted off-site backups with a restore drill, and an outside alert when the server stops reporting.

## Objective

After this bolt three nightly archives exist off-site, a restore drill reproduces the row counts, and stopping the container or unplugging the network alerts the owner within 30 minutes. Needs the owner's choice of backup destination and monitor first.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-276: A lost or dead laptop loses at most a day of data (001-encrypted-off-site-backup; Must)
- [ ] US-277: The owner is alerted when the server goes dark (002-alert-when-dark; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [ ] **2. Implement**: Pending → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md
