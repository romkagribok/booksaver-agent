---
id: 001-paste-arrives-whole
unit: 001-reliable-mobile-paste
intent: 045-reliable-mobile-paste
status: complete
priority: must
created: "2026-12-03T00:24:10Z"
assigned_bolt: 125-reliable-mobile-paste
implemented: true
---

# Story: US-295 A pasted code arrives whole, and a dropped paste says so

## User Story

**As** a user signing in from a phone
**I want** a pasted code or password to arrive whole, and to be told when a paste did not go through
**So that** I do not have to paste several times or guess what reached Booking.com

## Acceptance Criteria

- [x] **Given** a paste or a bulk keyboard arrival, **When** the viewer types it, **Then** keys are sent one every 150 ms.
- [x] **Given** code boxes that move focus 100 ms after each character, **When** a 6-character code is sent with the viewer's pacing, **Then** every character arrives (home-server probe).
- [x] **Given** the viewer is authorized but reconnecting, **When** the user pastes (paste event, Ctrl or Cmd+V, or the paste box), **Then** the status says nothing was pasted and to paste again once it says Connected.
- [x] **Given** a paste in progress, **When** the viewer disconnects and reconnects, **Then** the Connected status says the paste was cut off and to check the field and paste again.
- [x] **Given** the attempt has ended or been cancelled, **When** a paste arrives, **Then** no paste message replaces the final status.
- [x] **Given** a real login from the owner's phone, **When** a code is pasted once, **Then** it arrives whole (release read-back: `connect` at 2026-12-03T00:45:12Z, owner confirmed one paste).

## Technical Notes

- `pasteKeyIntervalMs` drives both `insertPaste` and the paced bulk path in `keyInput`.
- `invalidatePaste` already runs on every disconnect; it records whether an attempt was mid-way.

## Dependencies

### Requires
- None

### Enables
- None

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| 1,024-character paste | Takes about 2.5 minutes; still bounded by the existing limit |
| Paste box text while reconnecting | Box is cleared as today and the message shown |

## Out of Scope

- Retrying the paste automatically after reconnect.
