---
intent: 047-login-worker-liveness
phase: inception
status: units-decomposed
created: "2026-12-03T00:46:09Z"
updated: "2026-12-03T00:46:09Z"
---

# The login worker cannot be jammed, and a stuck one is reported - Unit Decomposition

## Units Overview

### Unit 1: 001-login-worker-liveness

**Description**: The worker's request timeout and boot identifier, and the daemon's recycle check
with the owner alert (FR-1 to FR-4).

**Stories**: US-297, US-298. **Bolt**: `127-login-worker-liveness`.

**Estimated Complexity**: S

## Requirement-to-Unit Mapping

| FR | Requirement | Unit | Story |
|----|-------------|------|-------|
| FR-1 | Control requests time out | 001-login-worker-liveness | US-297 |
| FR-2 | The worker reports which boot it is | 001-login-worker-liveness | US-297 |
| FR-3 | The daemon checks the worker recycled and alerts the owner | 001-login-worker-liveness | US-298 |
| FR-4 | Records and the issue | 001-login-worker-liveness | US-297, US-298 (bolt outputs) |
