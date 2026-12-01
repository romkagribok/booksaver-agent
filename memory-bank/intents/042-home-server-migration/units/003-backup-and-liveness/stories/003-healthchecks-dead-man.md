---
id: 003-healthchecks-dead-man
unit: 003-backup-and-liveness
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-30T14:53:25Z"
assigned_bolt: 120-healthchecks-liveness
implemented: true
---

# Story: US-282 healthchecks.io tells the owner when the server goes dark

## User Story

**As** the owner
**I want** an alert that reliably arrives when the home server or BookSaver stops
**So that** an outage does not go unnoticed because a scheduler outside my control skipped its runs

## Background

US-277's GitHub Actions workflow worked when run by hand, but GitHub ran its five-minute schedule
once between 02:19Z and 14:40Z on 2026-11-30. The owner chose healthchecks.io's free plan and its
own Telegram bot instead, and asked for the workflow to be removed.

## Acceptance Criteria

- [x] **Given** the BookSaver container is healthy, **When** five minutes pass, **Then** healthchecks.io has received a ping.
- [x] **Given** the container is stopped, **When** the next ping is due, **Then** a failure ping is sent and the owner gets a Telegram message from healthchecks.io.
- [x] **Given** the container is started again, **When** it is healthy, **Then** the next ping clears the alert.
- [x] **Given** the change is merged, **When** the repository is read, **Then** `.github/workflows/home-server-liveness.yml` and the secrets `BOOKSAVER_TELEGRAM_BOT_TOKEN` and `BOOKSAVER_ALERT_CHAT_ID` are gone.

## Technical Notes

`deploy/home-server/liveness-ping.sh` with LaunchAgent `sh.booksaver.liveness-ping` (every 300 s
and at login). Healthy → ping; `starting` → nothing (a deploy); anything else → `/fail`. The ping
URL lives in `~/.config/booksaver/healthchecks-url` (mode 600) on the server and is entered by the
owner through a secret prompt. The check: period 5 minutes, grace 10 minutes, Telegram integration.

## Dependencies

### Requires
- US-277 (replaced)

### Enables
- (none)

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Power or network lost | No pings; healthchecks.io alerts after period plus grace, about 15 minutes |
| Colima or Docker down | `docker inspect` fails → `/fail`, or no ping if the Mac is down |
| A deploy restarts the container | `starting` sends nothing; one skipped ping is inside the grace |

## Out of Scope

- Watching the public login door from outside.
