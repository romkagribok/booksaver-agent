---
id: 002-private-admin-access
unit: 001-home-server-host
intent: 042-home-server-migration
status: draft
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 116-home-server-host
implemented: false
---

# Story: US-272 The owner administers the server from anywhere without an open port

## User Story

**As** the owner
**I want** to reach SSH and Screen Sharing on the server from my own devices wherever I am
**So that** nothing at my house has to listen on the internet

## Acceptance Criteria

- [ ] **Given** a device off the home network signed in to the tailnet, **When** it runs `ssh` to the server's tailnet name, **Then** it gets a shell; Screen Sharing connects the same way.
- [ ] **Given** a host restart, **When** nobody logs in at the machine, **Then** the server is back on the tailnet.
- [ ] **Given** a device not on the tailnet, **When** it scans the home public address, **Then** no TCP port is open.
- [ ] **Given** the router's settings, **When** they are read, **Then** there is no port forward and UPnP is off (date recorded).
- [ ] **Given** the router can isolate a wired device, **When** the server is placed there, **Then** it cannot open a connection to another home device.

## Technical Notes

Install the open-source `tailscaled` system daemon (it starts before login), not the App Store app. Key expiry is disabled for the server node only. The tailnet account uses two-factor authentication.

## Dependencies

### Requires
- US-271

### Enables
- US-273, US-275

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Tailscale's coordination service is down | Existing connections and the `.local` name at home keep working; recorded in the runbook |
| The router cannot isolate a device | Recorded; the host firewall and localhost-only ports are the remaining layers |

## Out of Scope

- Sharing the tailnet with other people; exit-node use.
