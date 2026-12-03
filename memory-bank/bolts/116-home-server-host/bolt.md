---
id: 116-home-server-host
unit: 001-home-server-host
intent: 042-home-server-migration
type: simple-construction-bolt
status: complete
stories:
  - 001-stays-up-and-recovers
  - 002-private-admin-access
  - 003-containers-start-unattended
created: "2026-11-29T20:17:07Z"
started: "2026-11-29T20:35:43Z"
completed: "2026-12-03T23:48:30Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-11-29T20:36:41Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-03T23:48:30Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-03T23:48:30Z"
    artifact: test-walkthrough.md
requires_bolts: []
enables_bolts:
  - 117-booksaver-on-home-server
  - 118-backup-and-liveness
requires_units: []
blocks: false
complexity:
  avg_complexity: 2
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 3
---

# Bolt: 116-home-server-host

## Overview

Harden the MacBook as a host, give the owner private access over Tailscale, and start containers unattended behind Caddy.

## Objective

After this bolt the host stays up lid-closed, recovers from a restart by itself, has no open port, runs a test container behind Caddy, and is described by the home-server runbook.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-271: The server stays up with the lid closed and recovers by itself (001-stays-up-and-recovers; Must)
- [ ] US-272: The owner administers the server from anywhere without an open port (002-private-admin-access; Must)
- [ ] US-273: Containers start unattended behind one front door (003-containers-start-unattended; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md (checkpoint skipped under the standing waiver)
- [ ] **2. Implement**: In progress → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md
