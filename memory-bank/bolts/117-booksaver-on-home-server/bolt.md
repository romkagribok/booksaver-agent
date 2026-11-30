---
id: 117-booksaver-on-home-server
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
type: simple-construction-bolt
status: complete
stories:
  - 001-runs-natively-on-arm64
  - 002-login-page-through-funnel
  - 003-session-check-reads-home-signout
  - 004-login-survives-app-switch
created: "2026-11-29T20:17:07Z"
started: "2026-11-29T22:48:59Z"
completed: "2026-11-30T02:55:35Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-11-29T22:49:40Z"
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
  avg_complexity: 2
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 3
---

# Bolt: 117-booksaver-on-home-server

## Overview

Build and qualify BookSaver for ARM64 on the host and publish its login page through Tailscale Funnel and Caddy.

## Objective

After this bolt an ARM64 BookSaver image passes its suite and a signed-in check at home, a `/connect` login works from mobile data with no open port, and the issue #1 probe result from the home address is recorded. Production is untouched.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [ ] US-274: BookSaver runs natively on ARM64 (001-runs-natively-on-arm64; Must)
- [ ] US-275: Users reach the login page through Funnel and Caddy (002-login-page-through-funnel; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md (checkpoint skipped under the standing waiver)
- [ ] **2. Implement**: In progress → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md
