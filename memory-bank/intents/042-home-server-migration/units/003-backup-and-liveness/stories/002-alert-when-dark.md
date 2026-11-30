---
id: 002-alert-when-dark
unit: 003-backup-and-liveness
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 118-backup-and-liveness
implemented: true
---

# Story: US-277 The owner is alerted when the server goes dark

## User Story

**As** the owner
**I want** to be told when the home server or BookSaver stops
**So that** a power cut or a hung machine does not go unnoticed for days

## Acceptance Criteria

- [x] **Given** the public `/healthz` does not answer `ok`, **When** the workflow runs after a healthy run, **Then** the owner receives a BookSaver bot message starting `ALERT:`.
- [x] **Given** it answers `ok` again, **When** the workflow runs after an unhealthy run, **Then** the owner receives a message starting `RECOVERED:`.
- [x] **Given** the state is the same as on the previous run, **When** the workflow runs, **Then** no message is sent.

## Technical Notes

Amended 2026-11-30 by the owner: the alert comes through the BookSaver bot and not from the VPS.
A scheduled GitHub Actions workflow (`.github/workflows/home-server-liveness.yml`) runs every
five minutes, asks `/healthz` up to three times over about a minute, and keeps the previous state
in the Actions cache. The bot token and the owner's chat ID are repository secrets. A power cut,
a lost connection, Tailscale or Colima stopping and the container stopping all look the same from
outside and all alert; a scheduler stuck inside a live process does not (see FR-8's known limit).

**Finding 2026-11-30:** the criteria were met by hand runs. GitHub ran the `*/5` schedule once in
12 hours, so the scheduled trigger is not reliable; see the release record
`098e33c-home-server-cutover.md`.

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
