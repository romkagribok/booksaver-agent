---
id: 003-update-docs-and-issues
unit: 004-claude-data-config-docs
intent: 030-jev-only-booksaver
status: complete
priority: must
created: "2026-11-04T16:13:23Z"
assigned_bolt: 101-claude-data-config-docs
implemented: true
---

# US-253: Update docs and close the issues

## User story

As a future reader, I want the docs to match the code, so that nothing misleads.

## Assigned requirement

FR-15.

## Acceptance criteria

- [x] Given README, AGENTS.md, the example config and the standards, when read, then TypeSafe is the only model provider. The last contradiction, `BOOKSAVER_LLM_API_KEY` in `.env.example`, was removed by the owner on 2026-12-03 and committed under intent 048 (PR #151).
- [x] Given issues #79 and #3, when the release is done, then they are closed with a summary.

## Out of scope

Anything outside unit 004-claude-data-config-docs.
