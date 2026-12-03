---
id: 121-isolated-login-browser
unit: 001-isolated-login-browser
intent: 043-isolated-login-browser
type: simple-construction-bolt
status: complete
stories:
  - 001-fresh-locked-down-login-container
  - 002-daemon-drives-remote-login-browser
  - 003-daemon-decides-login-success
created: "2026-12-02T02:44:31Z"
started: "2026-12-02T02:59:56Z"
completed: "2026-12-03T00:31:02Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-02T02:59:56Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-02T03:15:01Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-02T03:18:02Z"
    artifact: test-walkthrough.md
requires_bolts: []
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 2
  avg_uncertainty: 2
  max_dependencies: 3
  testing_scope: 3
---

# Bolt: 121-isolated-login-browser

## Overview

Run the `/connect` display stack and login Chromium in a second, locked-down container that holds
no secrets and is recycled after every attempt. The daemon drives it remotely and makes the
deciding session check in its own headless browser.

## Objective

After this bolt the repository has the `login-worker` subcommand, the `booksaver-login` Compose
service, the remote runner with the websocket passthrough and daemon-side verification, tests for
each, the ADR and the runbook section. Production is changed only later, through the operations
agent.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [x] US-283: The login browser runs in a fresh, locked-down container with nothing to steal (001-fresh-locked-down-login-container; Must)
- [x] US-284: The daemon drives the remote login browser and pulls only cookies (002-daemon-drives-remote-login-browser; Must)
- [x] US-285: Only the daemon's own browser decides that a login worked (003-daemon-decides-login-success; Must)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md (checkpoint skipped under the standing waiver)
- [x] **2. Implement**: Complete → implementation-walkthrough.md (checkpoint skipped under the standing waiver)
- [x] **3. Test**: Complete → test-walkthrough.md (checkpoint skipped under the standing waiver). The bolt is closed with `bolt-complete.cjs` after the production read-back of the remaining criteria

## Expected Outputs

- `booksaver login-worker` and the shared display-process module
- Remote runner, websocket passthrough, `browser_worker_url` setting
- `deploy/home-server/compose.yml` with the `booksaver-login` service and network
- Tests: worker lifecycle, remote runner sequence and failures, daemon-side verification, deployment drift
- ADR replacing ADR-026's trust-boundary statement; home-server runbook isolation section

## Dependencies

### Bolt Dependencies
- None

### Enables
- None
