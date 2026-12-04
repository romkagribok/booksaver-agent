---
intent: 048-maintenance-closeout
phase: inception
status: draft
created: "2026-12-03T23:41:53Z"
updated: "2026-12-03T23:41:53Z"
---

# Close out loose ends before maintenance mode - System Context

## System Overview

No new parts. The daemon loses its unused comparison modules and two SQLite tables. Records in
`memory-bank/` are reconciled. GitHub repository settings change (Dependabot, branch deletion).

## Actors

- **Owner** (human): approves, receives Dependabot alerts.
- **Dependabot** (external): opens security-update pull requests.

## Data Flows

| From | To | Data |
|------|----|------|
| GitHub | Owner | Dependabot vulnerability alerts and security-update PRs |
| Migration v28 | SQLite | Drops `price_comparisons` and `price_comparison_arms` |
