---
id: 117-booksaver-on-home-server
unit: 002-booksaver-on-home-server
intent: 042-home-server-migration
type: simple-construction-bolt
status: planned
stories:
  - 001-runs-natively-on-arm64
  - 002-login-page-through-funnel
created: "2026-11-29T20:17:07Z"
started: null
completed: null
current_stage: null
stages_completed: []
requires_bolts: [116-home-server-host]
enables_bolts: [119-cutover]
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

- [ ] **1. Plan**: Pending → implementation-plan.md
- [ ] **2. Implement**: Pending → implementation-walkthrough.md
- [ ] **3. Test**: Pending → test-walkthrough.md
