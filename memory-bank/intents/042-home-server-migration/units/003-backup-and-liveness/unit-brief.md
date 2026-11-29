---
unit: 003-backup-and-liveness
intent: 042-home-server-migration
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T20:24:01Z"
---

# Unit Brief: Backup and liveness

## Purpose

Make loss of the laptop survivable and its silence visible: encrypted off-site backups proven by a restore, and an alert when the server stops reporting.

## Scope

### In Scope
- Nightly backup of the whole `/data` volume (SQLite through the backup API, encrypted session files, schedule slots), `.env` and `config.toml`, encrypted on the host, stored off-site; restore drill.
- A periodic liveness signal tied to BookSaver's heartbeat file, sent to an outside monitor that alerts the owner.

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
| US-276 | A lost or dead laptop loses at most a day of data | Must | 118-backup-and-liveness |
| US-277 | The owner is alerted when the server goes dark | Must | 118-backup-and-liveness |

## Success Criteria

- [ ] Three nightly backups exist off-site and a restore drill reproduces the row counts and every user's session file.
- [ ] Stopping the container and unplugging the network each alert the owner within 30 minutes.
