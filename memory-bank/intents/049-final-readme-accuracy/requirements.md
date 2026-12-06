---
intent: 049-final-readme-accuracy
phase: inception
status: construction
created: "2026-12-06T01:31:07Z"
updated: "2026-12-06T01:31:07Z"
---

# Requirements: Make the README accurate before the project goes quiet

## Intent Overview

BookSaver is in maintenance mode (intent 048). Four README statements no longer match what
shipped: the Linux-only host prerequisite (the system also runs on macOS with Colima), the paired
Jev comparison mode and its `enabled` flag (removed by PR #151, intent 048), and the word "LLM"
for Jev, which the owner says is not an LLM but a type 1 model. The owner approved this
docs-only fix.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| A future reader is not misled | No stale statement about hosts, paired mode or Jev's kind remains in README.md | Must |

---

## Functional Requirements

### FR-1: README describes the shipped system accurately
- **Description**: The host prerequisite names the tested platforms; the Jev section describes
  only live behaviour (caps live in `[jev_comparison]`, a section that keeps its old name so
  existing configs load; the paired mode section is deleted; the live DOM-drift incident
  paragraph stays); the security heading and sentence say "model", not "LLM".
- **Acceptance Criteria**: Greps for `LLM`, `paired`, `enabled` and `Linux host` in README.md find nothing stale; validators pass.
- **Priority**: Must

---

## Non-Functional Requirements

| Requirement | Metric | Target |
|-------------|--------|--------|
| No behaviour change | Files changed outside memory-bank | README.md only |

## Constraints

- Docs only: no code change, no deploy, no release record.

## Non-goals

| Item | Why |
|------|-----|
| Editing AGENTS.md or other docs | Owner scoped this to README.md |
