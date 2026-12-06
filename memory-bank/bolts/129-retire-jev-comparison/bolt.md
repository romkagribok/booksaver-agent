---
id: 129-retire-jev-comparison
unit: 002-retire-jev-comparison
intent: 048-maintenance-closeout
type: simple-construction-bolt
status: complete
stories:
  - 001-comparison-removed
  - 002-repository-hygiene
created: "2026-12-03T23:41:53Z"
started: "2026-12-03T23:44:38Z"
completed: "2026-12-06T01:05:03Z"
current_stage: null
stages_completed:
  - name: plan
    completed: "2026-12-03T23:44:38Z"
    artifact: implementation-plan.md
  - name: implement
    completed: "2026-12-03T23:53:47Z"
    artifact: implementation-walkthrough.md
  - name: test
    completed: "2026-12-03T23:53:47Z"
    artifact: test-walkthrough.md
requires_bolts: []
enables_bolts: []
requires_units: []
blocks: false
complexity:
  avg_complexity: 1
  avg_uncertainty: 1
  max_dependencies: 1
  testing_scope: 2
---

# Bolt: 129-retire-jev-comparison

## Overview

Remove the retired Jev comparison and tidy the repository.

## Objective

After this bolt the comparison code and tables are gone, Dependabot watches dependencies, and stale worktrees, branches and images are removed.
Human stage checkpoints skipped under the owner's standing waiver (CLAUDE.local.md point 4).

## Stories Included

- [x] US-302: The retired Jev comparison is removed from code, config and database (001-comparison-removed; Must)
- [x] US-303: The repository is tidy and watched for vulnerable dependencies (002-repository-hygiene; Should)

## Bolt Type

**Type**: simple-construction-bolt
**Definition**: `.specsmd/aidlc/templates/construction/bolt-types/simple-construction-bolt.md`

## Stages

- [x] **1. Plan**: Complete → implementation-plan.md
- [x] **2. Implement**: Complete → implementation-walkthrough.md
- [x] **3. Test**: Complete → test-walkthrough.md

## Expected Outputs

- Code, config and test removal; schema v28 migration
- Probe script removal; fixture fix
- GitHub settings; worktree, branch and image cleanup; release record

## Dependencies

### Bolt Dependencies
- None

### Enables
- None
