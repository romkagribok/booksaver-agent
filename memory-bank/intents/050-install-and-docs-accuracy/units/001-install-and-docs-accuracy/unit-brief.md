---
unit: 001-install-and-docs-accuracy
intent: 050-install-and-docs-accuracy
phase: inception
status: in-progress
unit_type: configuration
default_bolt_type: simple-construction-bolt
created: "2026-12-06T18:09:24Z"
updated: "2026-12-06T18:09:24Z"
---

# Unit Brief: Install and docs accuracy

## Purpose

Make the recommended install run the login browser in its own secret-less container, and make the README and nearby texts say what the code does.

## Scope

### In Scope
- `docker-compose.yml`, `config.toml.example`, one alert string in `remote_auth/runtime.py`, `tests/unit/test_remote_auth_deployment.py`.
- README.md, `.env.example`, `deploy/booksaver.service`, the `booksaver init` sample config, `pyproject.toml` description, one wording in `AGENTS.md`.

### Out of Scope
- Dead-code removal, renaming `[jev_comparison]`, the retired VPS runbook, any deploy.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-1 | Root install isolates the login browser | Must |
| FR-2 | README matches the shipped code | Must |
| FR-3 | Stale text outside the README is corrected | Should |
