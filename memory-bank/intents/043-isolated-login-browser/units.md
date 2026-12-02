---
intent: 043-isolated-login-browser
phase: inception
status: units-decomposed
created: "2026-12-02T02:44:31Z"
updated: "2026-12-02T02:44:31Z"
---

# Run the login browser in its own container - Unit Decomposition

## Units Overview

### Unit 1: 001-isolated-login-browser

**Description**: The login worker and its locked-down Compose service, the daemon's remote runner
with the websocket passthrough, verification in the daemon's own browser, and the decision record
and runbook (FR-1 to FR-7).

**Stories**: US-283, US-284, US-285. **Bolt**: `121-isolated-login-browser`.

**Estimated Complexity**: M

One unit, because the worker is useless without the daemon change and the daemon change cannot be
released without the worker. Splitting them would give two units that can only ship together.

## Requirement-to-Unit Mapping

| FR | Requirement | Unit | Story |
|----|-------------|------|-------|
| FR-1 | Nothing to steal in the login container | 001-isolated-login-browser | US-283 |
| FR-2 | The login container is locked down | 001-isolated-login-browser | US-283 |
| FR-3 | Every attempt starts in a fresh container | 001-isolated-login-browser | US-283 |
| FR-4 | The daemon drives the remote browser and pulls only cookies | 001-isolated-login-browser | US-284 |
| FR-6 | Fail closed | 001-isolated-login-browser | US-284 |
| FR-5 | Only the daemon's own browser decides | 001-isolated-login-browser | US-285 |
| FR-7 | Threat model and decision record | 001-isolated-login-browser | US-283, US-284, US-285 (bolt outputs) |

## Dependency Graph

```text
US-283 (worker + container) --> US-284 (daemon drives it) --> US-285 (daemon decides)
```
