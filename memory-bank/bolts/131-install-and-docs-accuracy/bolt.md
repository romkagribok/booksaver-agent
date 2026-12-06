---
id: 131-install-and-docs-accuracy
unit: 001-install-and-docs-accuracy
intent: 050-install-and-docs-accuracy
type: simple-construction-bolt
status: complete
stories:
  - 001-root-install-isolated-login
  - 002-readme-matches-code
  - 003-stale-text-corrected
created: "2026-12-06T18:09:24Z"
started: "2026-12-06T18:09:44Z"
completed: "2026-12-06T18:22:14Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-06T18:09:44Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-06T18:15:40Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-06T18:15:50Z"
    artifact: test-walkthrough.md
requires_bolts: []
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 2
  avg_uncertainty: 1
  max_dependencies: 1
  testing_scope: 2
---

# Bolt: 131-install-and-docs-accuracy

## Overview

Give the root install the isolated login container and correct stale README and adjacent text.

## Objective

After this bolt the root compose matches the isolation the README and ADR-067/ADR-071 describe, and the README and named texts match the code.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [x] US-305: The recommended install runs the /connect login browser in its own container (001-root-install-isolated-login; Must)
- [x] US-306: The README matches the shipped code (002-readme-matches-code; Must)
- [x] US-307: Stale text outside the README is corrected (003-stale-text-corrected; Should)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [x] **3. Test**: Complete → test-walkthrough.md

## Expected Outputs

- Root compose, config example, alert text, deployment test, README and stale texts corrected

## Dependencies

### Bolt Dependencies
- None

### Enables
- None
