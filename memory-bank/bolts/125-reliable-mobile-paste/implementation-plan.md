---
stage: plan
bolt: 125-reliable-mobile-paste
created: "2026-12-03T00:24:10Z"
---

## Implementation Plan: 001-reliable-mobile-paste

### Objective

Paste arrives whole in auto-advancing code boxes, and no paste is dropped silently (US-295).

### Deliverables

- `viewer.py`: `pasteKeyIntervalMs` 50 → 150.
- `viewer.py`: `pasteUnavailable()` status, called by the three paths that returned silently when
  the viewer was not ready (paste event, Ctrl or Cmd+V via `readPaste`, the paste box via
  `insertFromPanel`). Shown only while the attempt is live and a reconnect is still possible.
- `viewer.py`: `invalidatePaste` records an interrupted paste; the next `connect` status says so.
- Page assertions in `tests/unit/test_remote_auth_gateway.py`; the home-server probe repeated at 150 ms.

### Dependencies

- None.

### Technical Approach

The pacing constant already drives both `insertPaste` and the paced bulk path in `keyInput`, so
one value changes both. Messages reuse `setStatus`. The pasted text is never kept for a retry.

### Acceptance Criteria

- [ ] US-295 criteria 1 to 5 in tests and the probe; criterion 6 in the release read-back.
