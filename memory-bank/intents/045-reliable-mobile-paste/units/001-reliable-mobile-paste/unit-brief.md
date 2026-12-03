---
unit: 001-reliable-mobile-paste
intent: 045-reliable-mobile-paste
phase: inception
status: stories-defined
unit_type: frontend
default_bolt_type: simple-construction-bolt
created: "2026-12-03T00:24:10Z"
updated: "2026-12-03T00:24:10Z"
---

# Unit Brief: Reliable mobile paste

## Purpose

Make a paste from a phone arrive whole in Booking.com's auto-advancing code boxes, and never drop
a paste without saying so.

## Scope

### In Scope
- `pasteKeyIntervalMs` 50 → 150 in `src/booksaver/infrastructure/remote_auth/viewer.py`.
- One status message for a paste made while the viewer is reconnecting, and one after a reconnect
  that cut a paste short.

### Out of Scope
- Daemon-side typing, paste queueing, any server or Compose change.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Slower, safer key pacing | Must |
| FR-2 | No silent paste drop | Must |

## Domain Concepts

- **Paste attempt**: the viewer's in-memory queue of characters for one paste, cancelled by any
  disconnect (`invalidatePaste`).

## Story Summary

| Metric | Count |
|--------|-------|
| Total Stories | 1 |
| Must Have | 1 |

### Stories

| Story ID | Title | Priority | Status |
|----------|-------|----------|--------|
| US-295 | A pasted code arrives whole, and a dropped paste says so | Must | Planned |

## Dependencies

### Depends On
- None (builds on intent 025's paste and intent 043's isolated login container)

### Depended By
- None

## Technical Context

- Viewer page tests are string assertions on the served page (`tests/unit/test_remote_auth_gateway.py`).

## Constraints

- Pasted text is never kept beyond the attempt, logged or stored.

## Success Criteria

### Functional
- [ ] Code boxes advancing within 150 ms receive every character (home-server probe)
- [ ] No silent paste drop while reconnecting

### Non-Functional
- [ ] No server-side change

### Quality
- [ ] Full suite, ruff and mypy pass

## Bolt Suggestions

| Bolt | Type | Stories | Objective |
|------|------|---------|-----------|
| 125-reliable-mobile-paste | simple-construction-bolt | US-295 | Pacing and messages |
