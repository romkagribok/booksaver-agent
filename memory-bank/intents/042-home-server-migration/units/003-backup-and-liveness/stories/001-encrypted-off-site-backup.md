---
id: 001-encrypted-off-site-backup
unit: 003-backup-and-liveness
intent: 042-home-server-migration
status: draft
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 118-backup-and-liveness
implemented: false
---

# Story: US-276 A lost or dead laptop loses at most a day of data

## User Story

**As** the owner
**I want** an encrypted backup taken every night and stored outside my house
**So that** theft, fire or a dead disk does not end the service or expose my users

## Acceptance Criteria

- [ ] **Given** three consecutive nights, **When** the off-site store is listed, **Then** it holds three archives and the newest is at most 26 hours old.
- [ ] **Given** an archive, **When** it is read without the key, **Then** it is not readable.
- [ ] **Given** the newest archive and the key, **When** it is restored into a fresh volume, **Then** the database opens at the production schema version with the same row counts for users, bookings and check history.
- [ ] **Given** the same restore, **When** `/data/booking_sessions/` is compared with production, **Then** every session file is present and decrypts with the restored `BOOKSAVER_SECRET_KEY`.
- [ ] **Given** the backup job fails, **When** the next liveness signal is due, **Then** the owner learns of it (through US-277 or a direct message).

## Technical Notes

The archive is the whole `/data` volume, as in VPS runbook section 7: sessions live in `/data/booking_sessions/user-<id>-booking-com.session`, outside SQLite, and a restore without them leaves every user's session missing. The database file in the archive comes from the SQLite backup API inside the container. The encryption key is kept in the owner's password manager, not beside the archives. Destination is the owner's decision (open question). This amends VPS runbook section 7, which forbids copying backups to a third-party host: an encrypted copy is the exception.

## Dependencies

### Requires
- US-273

### Enables
- US-279

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| The off-site store is unreachable | The archive stays local, the job reports failure, the next night retries |
| The key is lost | Backups are unreadable; the runbook says where the key lives and that it is checked at each restore drill |

## Out of Scope

- Backups of other services; point-in-time recovery.
