---
stage: implement
bolt: 125-reliable-mobile-paste
created: "2026-12-03T00:29:31Z"
---

## Implementation Walkthrough: 001-reliable-mobile-paste

### Summary

The viewer now types a paste one key every 150 ms, and a paste it cannot deliver while
reconnecting, or one cut off by a disconnect, is reported in the status line.

### Structure Overview

All changes are in the viewer page script; no server code changed.

### Completed Work

- [x] `src/booksaver/infrastructure/remote_auth/viewer.py` - pacing 150 ms; `pasteUnavailable()` on the three silent paths; `pasteInterrupted` set by `invalidatePaste` and reported on `connect`
- [x] `tests/unit/test_remote_auth_gateway.py` - page assertions for the pacing, the three calls, the guard and both messages

### Key Decisions

- **150 ms**: about three times the 45 ms where drops began in the probe; a 6-character code takes about 1 second.
- **No retry after reconnect**: the text is not kept, so the user pastes again when told.

### Deviations from Plan

- None. The plan document was written together with the code: the change is one file and its
  design was fixed in the approved inception.

### Dependencies Added

- None.

### Developer Notes

- `pasteUnavailable()` stays quiet once the attempt ended, was cancelled, or reconnecting gave up,
  so it never replaces a final status.
