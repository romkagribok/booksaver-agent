---
unit: 001-home-server-host
intent: 042-home-server-migration
phase: construction
status: in-progress
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T21:58:49Z"
---

# Unit Brief: Home server host

## Purpose

Turn the MacBook into a host that stays up with the lid closed, recovers by itself, is administered only over Tailscale, and runs containers under one layout that further services can reuse.

## Scope

### In Scope
- Power, restart, login, screen lock and SSH settings; the accessory setting for the lock screen.
- Tailscale as a system daemon; router check (no port forward, UPnP off); isolation if the router allows.
- Colima start at login, its memory cap and its single read-only mount; the service directory layout; Caddy as the front door, bound to localhost.
- `memory-bank/operations/home-server-runbook.md`, started here.

### Out of Scope
- BookSaver itself (unit 002); backups and monitoring (unit 003); any other service.
- A custom domain; a fixed LAN address.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Host baseline | Must |
| FR-2 | Private admin access | Must |
| FR-3 | Containers start unattended | Must |
| FR-4 | One layout for every service | Must |
| FR-11 | Home-server runbook | Must |

## Stories

| Story | Title | Priority | Bolt |
|-------|-------|----------|------|
| US-271 | The server stays up with the lid closed and recovers by itself | Must | 116-home-server-host |
| US-272 | The owner administers the server from anywhere without an open port | Must | 116-home-server-host |
| US-273 | Containers start unattended behind one front door | Must | 116-home-server-host |

## Success Criteria

- [ ] Seven days lid-closed with no sleep event and one unattended restart that comes back healthy.
- [ ] SSH and Screen Sharing work from outside the house over the tailnet; an outside port scan finds nothing.
- [ ] A test container is healthy again within 10 minutes of a restart with nobody touching the machine.
- [ ] The runbook reads back every host setting.
