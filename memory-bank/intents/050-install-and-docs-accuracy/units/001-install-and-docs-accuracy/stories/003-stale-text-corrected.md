---
id: 003-stale-text-corrected
unit: 001-install-and-docs-accuracy
intent: 050-install-and-docs-accuracy
status: complete
priority: should
created: "2026-12-06T18:09:24Z"
assigned_bolt: 131-install-and-docs-accuracy
implemented: true
---

# Story: US-307 Stale text outside the README is corrected

## User Story

**As** the owner
**I want** comments, samples and metadata to describe what exists
**So that** nobody configures a retired setting or reads a retired runbook

## Acceptance Criteria

- [x] **Given** `.env.example`, **When** read, **Then** the TypeSafe key is not described as used for a paired comparison.
- [x] **Given** the comments in `docker-compose.yml` and `deploy/booksaver.service`, **When** read, **Then** they mention no paired comparison, no `[agent] check_timeout_seconds`, no snapshots and do not point at the retired VPS runbook.
- [x] **Given** the `booksaver init` sample config, **When** read, **Then** it says no "temporary VPS browser" or "Caddy on this VPS".
- [x] **Given** `pyproject.toml`, **When** read, **Then** the description covers hotels and car rentals.
- [x] **Given** `AGENTS.md`, **When** searched, **Then** "LLM interpretation" reads "model interpretation".

## Dependencies

### Requires
- None

### Enables
- None

## Evidence

- Diffs of `.env.example`, `docker-compose.yml`, `deploy/booksaver.service`, `_SAMPLE_CONFIG` in `src/booksaver/cli/commands.py`, `pyproject.toml` and `AGENTS.md`.
