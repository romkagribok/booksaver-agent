---
unit: 003-backup-and-liveness
intent: 042-home-server-migration
phase: construction
status: in-progress
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-11-29T20:17:07Z"
updated: "2026-11-30T02:15:31Z"
---

# Unit Brief: Backup and liveness

## Purpose

Make a bad command survivable and the server's silence visible: a nightly copy on the Mac's own disk, and an alert through the BookSaver bot when the server stops answering. Amended 2026-11-30 by the owner.

## Scope

### In Scope
- Nightly copy of the whole `/data` volume onto the host's disk outside the VM, 14 kept.
- A healthchecks.io dead-man check pinged from the server while BookSaver is healthy (US-282; replaced the GitHub Actions check of US-277 on 2026-11-30).

### Out of Scope
- Backups of other services (each adds its own entry later).
- Metrics, dashboards, log shipping.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-7 | Encrypted off-site backup with a proven restore | Must |
| FR-8 | The owner is told when the server goes dark | Must |

## Stories

| Story | Title | Priority | Bolt |
|-------|-------|----------|------|
| US-276 | A bad command or a dead VM disk loses at most a day of data | Must | 118-backup-and-liveness |
| US-277 | The owner is alerted when the server goes dark | Must | 118-backup-and-liveness |
| US-282 | healthchecks.io tells the owner when the server goes dark | Must | 120-healthchecks-liveness |

## Success Criteria

- [ ] Three nightly backups exist off-site and a restore drill reproduces the row counts and every user's session file.
- [ ] Stopping the container and unplugging the network each alert the owner within 30 minutes.
