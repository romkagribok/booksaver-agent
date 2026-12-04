---
id: 001-stays-up-and-recovers
unit: 001-home-server-host
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 116-home-server-host
implemented: true
---

# Story: US-271 The server stays up with the lid closed and recovers by itself

## User Story

**As** the owner
**I want** the MacBook to run with its lid closed and come back by itself after a restart
**So that** it can sit in a corner and I never need its screen or keyboard

## Acceptance Criteria

- [x] **Given** the lid is closed for seven days, **When** `pmset -g log` is read, **Then** it shows no sleep event in that period. Partial: read at 2026-12-03T23:48:30Z after 4 days 1 hour up (boot 2026-11-29 17:40 local), no sleep event, `SleepDisabled 1`; the owner accepted 4 of 7 days on 2026-12-03 instead of waiting for 2026-12-06.
- [x] **Given** `shutdown -r` over SSH with the lid closed, **When** five minutes have passed, **Then** SSH answers and `who` shows a console session. Clean restart 2026-11-29 read back after 84 s; `who` shows the console session from automatic login.
- [x] **Given** an SSH attempt with password authentication only, **When** it connects, **Then** it is refused with `Permission denied (publickey)`. Read back at 2026-12-03T23:48:30Z.
- [ ] **Given** the screen is locked, **When** a USB keyboard is plugged in, **Then** it types at the lock screen. Descoped 2026-12-03 (intent 048 close-out): the owner never confirmed the accessory setting; recovery works over Tailscale and Screen Sharing.
- [x] **Given** the settings above, **When** the runbook is read, **Then** each has its command and its read-back. Runbook section 7, run in full at 2026-12-03T23:48:30Z.

## Technical Notes

Most settings were made on 2026-11-29 (see the inception log); this story verifies them, sets "Allow accessories to connect: Always", decides the software-update policy, tests start-on-power after the battery empties, and writes the runbook section. `sysadminctl -autologin set` must run inside the user's session (`launchctl asuser`); as plain root it fails with error 22.

## Dependencies

### Requires
- None

### Enables
- US-272, US-273

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| A macOS update restarts the machine | It logs in by itself and services return; the stay-awake setting is read back afterwards |
| The battery empties in a long power cut | Recorded behaviour when power returns; if it does not start, FR-8 alerts the owner |
| This Mac's SSH key is lost | Screen Sharing over the tailnet or a keyboard at the machine; the runbook says how to install a new key |

## Out of Scope

- FileVault; a fixed LAN address.
