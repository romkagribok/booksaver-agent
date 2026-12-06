---
id: 001-shipped-work-closed
unit: 001-records-closeout
intent: 048-maintenance-closeout
status: complete
priority: must
created: "2026-12-03T23:41:53Z"
assigned_bolt: 128-records-closeout
implemented: true
---

# Story: US-299 Every shipped piece of work is closed in the records

## User Story

**As** the owner
**I want** each open intent, unit, story, bolt and release record set to the final status that matches production
**So that** the records can be trusted while nobody is actively working on the project

## Acceptance Criteria

- [x] **Given** intents 003, 029, 030 (unit 004), 040, 042 and 045, **When** the close-out is done, **Then** each artifact is `complete` and any criterion that was not delivered is descoped in writing.
- [x] **Given** bolts 097, 101, 113, 116 and 125, **When** they are closed, **Then** it is through `bolt-complete.cjs`; bolts 050 and 051 get their real completion time.
- [x] **Given** release records with a non-final status, **When** reconciled, **Then** each has a final status backed by a read-back or a pointer to where the outcome is recorded.
- [x] **Given** `story-index.md`, **When** checked against story files, **Then** statuses agree, and `status-integrity.cjs` reports nothing.

## Dependencies

### Requires
- None

### Enables
- None
