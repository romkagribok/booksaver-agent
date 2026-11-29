---
id: 002-alert-when-dark
unit: 003-backup-and-liveness
intent: 042-home-server-migration
status: draft
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 118-backup-and-liveness
implemented: false
---

# Story: US-277 The owner is alerted when the server goes dark

## User Story

**As** the owner
**I want** to be told when the home server or BookSaver stops
**So that** a power cut or a hung machine does not go unnoticed for days

## Acceptance Criteria

- [ ] **Given** the BookSaver container is stopped, **When** 30 minutes have passed, **Then** the owner has an alert on a channel that does not depend on the server.
- [ ] **Given** the server is disconnected from the network, **When** 30 minutes have passed, **Then** the owner has the same alert.
- [ ] **Given** the server is restored, **When** the next signal arrives, **Then** the alert clears.

## Technical Notes

A scheduled job on the host sends the signal only while `/data/heartbeat` is fresh, the same file the container health check reads. The monitor service is the owner's decision (open question); it receives no BookSaver data.

## Dependencies

### Requires
- US-273

### Enables
- US-279

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Home internet is down briefly | No alert under the monitor's grace period |
| The monitor service itself is down | Not detected; accepted |

## Out of Scope

- Metrics and dashboards.
