---
intent: 042-home-server-migration
phase: inception
status: units-decomposed
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T21:58:49Z"
---

# Move BookSaver production to the owner's home server - Unit Decomposition

## Units Overview

### Unit 1: 001-home-server-host

**Description**: The host itself: closed-lid power settings, unattended restart, key-only SSH,
Tailscale for admin access, Colima starting unattended, the per-service layout with Caddy
as the front door, and the runbook (FR-1, FR-2, FR-3, FR-4, FR-11).

**Stories**: US-271, US-272, US-273. **Bolt**: `116-home-server-host`.

**Estimated Complexity**: M

### Unit 2: 002-booksaver-on-home-server

**Description**: BookSaver built and qualified for ARM64 on the host, and its login page published
through Tailscale Funnel and Caddy (FR-5, FR-6).

**Stories**: US-274, US-275, US-280, US-281. **Bolt**: `117-booksaver-on-home-server`.

**Estimated Complexity**: M

### Unit 3: 003-backup-and-liveness

**Description**: Nightly encrypted off-site backup with a restore drill, and the outside liveness
alert (FR-7, FR-8).

**Stories**: US-276, US-277, US-282. **Bolts**: `118-backup-and-liveness`, `120-healthchecks-liveness`.

**Estimated Complexity**: S

### Unit 4: 004-cutover

**Description**: Rehearsal on a copy of production, then the cutover release with the VPS held as
rollback for 14 days (FR-9, FR-10).

**Stories**: US-278, US-279. **Bolt**: `119-cutover`.

**Estimated Complexity**: M

## Requirement-to-Unit Mapping

| FR | Unit |
|----|------|
| FR-1, FR-2, FR-3, FR-4, FR-11 | 001-home-server-host |
| FR-5, FR-6 | 002-booksaver-on-home-server |
| FR-7, FR-8 | 003-backup-and-liveness |
| FR-9, FR-10 | 004-cutover |

## Unit Dependency Graph

```text
001-home-server-host --> 002-booksaver-on-home-server --> 004-cutover
                    \--> 003-backup-and-liveness -------/
```

## Execution Order

Bolt 116, then 117 and 118 (independent of each other), then 119. Cutover does not start until
the restore drill of 118 and the rehearsal of 119 have both passed.
