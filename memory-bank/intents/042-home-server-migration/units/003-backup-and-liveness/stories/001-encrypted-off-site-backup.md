---
id: 001-encrypted-off-site-backup
unit: 003-backup-and-liveness
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 118-backup-and-liveness
implemented: true
---

# Story: US-276 A bad command or a dead VM disk loses at most a day of data

## User Story

**As** the owner
**I want** a copy of BookSaver's data taken every night onto the Mac's own disk
**So that** a mistaken command, a bad update or a corrupted VM disk does not cost users their history

## Acceptance Criteria

- [x] **Given** the first night has passed, **When** the copy directory is listed, **Then** it holds a copy at most 26 hours old.
- [x] **Given** a copy, **When** it is extracted into a scratch volume, **Then** the database's `integrity_check` is `ok` and its counts of users and bookings match production at that time, and the session files are present.
- [x] **Given** the copy directory, **When** its permissions are read, **Then** it is mode 700 and each copy mode 600.
- [x] **Given** more than 14 copies, **When** the job runs, **Then** the oldest are deleted.

## Technical Notes

Amended 2026-11-30 by the owner: no off-site copy, no encryption service, no restore drill
beyond the extraction above. The file keeps its original name. The copy is made by
`deploy/home-server/export_data.py` through `docker compose exec` in the running container, so
SQLite goes through the backup API. It lands in the host user's home directory, outside the
Colima VM, so it survives `docker compose down -v` and a broken VM disk; it does not survive the
laptop. The database inside is not encrypted, like the volume it copies; FileVault is off on this
machine (bolt 116 decision), so the copy adds no new exposure. `BOOKSAVER_SECRET_KEY` should be
kept in the owner's password manager: without it every saved session is unreadable.

## Dependencies

### Requires
- US-273

### Enables
- US-279

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| BookSaver is not running at copy time | The job fails, writes nothing, and the next night retries |
| The disk fills | The job fails; 14 copies of about 25 MB each make this unlikely |

## Out of Scope

- Backups of other services; point-in-time recovery.
