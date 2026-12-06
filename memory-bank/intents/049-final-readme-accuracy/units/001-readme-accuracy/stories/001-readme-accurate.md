---
id: 001-readme-accurate
unit: 001-readme-accuracy
intent: 049-final-readme-accuracy
status: complete
priority: must
created: "2026-12-06T01:31:07Z"
assigned_bolt: 130-readme-accuracy
implemented: true
---

# Story: US-304 README describes the shipped system accurately

## User Story

**As** the owner
**I want** the README to match what is built and running
**So that** a future reader is not misled about hosts, the Jev price method or what Jev is

## Acceptance Criteria

- [x] **Given** the Prerequisites, **When** read, **Then** the host line names Linux servers and macOS with Colima as tested and Windows with WSL2 as untested.
- [x] **Given** the Jev price-method section, **When** read, **Then** it says the caps live in `[jev_comparison]`, which keeps its old name so existing configs load, and the paired-mode section is gone while the DOM-drift incident paragraph stays.
- [x] **Given** the README, **When** searched, **Then** "LLM" does not appear and the heading reads "Data, model, and security boundaries".

## Dependencies

### Requires
- None

### Enables
- None

## Evidence

- README.md "### Prerequisites": "a host that runs Linux containers with Docker Compose v2 (tested on a Linux server and on macOS with Colima; Windows with WSL2 should work but is untested) ..."
- README.md "### Jev as the price method": "cap in `[jev_comparison]`, a section that keeps its old name so existing configs still load."; the paired-mode section is deleted, the "If adaptive assistance indicates likely DOM drift" paragraph follows directly.
- README.md "## Data, model, and security boundaries" and "raw API keys to the model."; `grep -n LLM README.md` finds nothing.
