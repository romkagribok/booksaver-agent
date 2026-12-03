---
intent: 045-reliable-mobile-paste
phase: inception
status: inception-complete
created: "2026-12-03T00:24:10Z"
updated: "2026-12-03T00:24:10Z"
---

# Requirements: Paste reaches the remote login reliably from a phone

## Intent Overview

On 2026-12-03 the owner signed in with `/connect` from an iPhone (the read-back of release
`a7b133f`). Paste worked only on the third try: the first paste inserted nothing, the second
lost characters.

A probe on the home server, using production's container limits and the same VNC key events the
viewer sends, showed:

- the path from viewer to remote Chromium (websocket, daemon passthrough, x11vnc, Xvfb) loses no
  characters: a 20-character password into a plain field arrived exactly 20 out of 20 times;
- the viewer types a paste one key every 50 ms (US-198, US-200). Code boxes that move focus after each
  character received the code exactly 10/10 times when focus moved in 30 ms, 6/10 at 45 ms and
  0/10 at 60 ms and 100 ms, with different characters missing each time;
- a paste made while the viewer is reconnecting after an app switch is dropped with no message,
  and a paste cut short by a disconnect is not reported.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| A pasted code or password arrives whole | Code boxes that move focus within 150 ms receive every character | Must |
| The user knows when a paste did not happen | No paste path ends silently without inserting the text | Must |

## Functional Requirements

### FR-1: Slower, safer key pacing
- **Description**: The viewer types pasted text and bulk keyboard arrivals one key every 150 ms instead of 50 ms.
- **Acceptance Criteria**: `pasteKeyIntervalMs` is 150; a 6-character code takes about 1 second.
- **Priority**: Must

### FR-2: No silent paste drop
- **Description**: A paste (paste event, Ctrl or Cmd+V, the paste box) made while the viewer is authorized but not connected shows a status that nothing was pasted and to paste again once it says Connected. A paste interrupted by a disconnect is reported when the viewer reconnects.
- **Acceptance Criteria**: Each of those paths calls the shared message; nothing is shown once the attempt has ended or been cancelled.
- **Priority**: Must

## Non-Functional Requirements

- **Security**: Pasted text stays in memory only as today; it is never logged, stored or kept for retry.
- **Scope**: The viewer page only. No daemon, worker or Compose change.

## Non-goals

- Waiting for the remote page to move focus (would need the daemon to drive the page and handle
  the pasted secret). Revisit if 150 ms proves too short.
- Queueing a paste across a reconnect.

## Assumptions

| Assumption | Risk if Invalid | Mitigation |
|------------|-----------------|------------|
| Booking.com's code boxes move focus within 150 ms | Characters still drop | Owner read-back on a real login; the daemon-driven option above |

## Open Questions

None.
