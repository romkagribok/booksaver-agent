---
unit: 004-cutover
intent: 042-home-server-migration
phase: inception
status: stories-defined
unit_type: backend
default_bolt_type: simple-construction-bolt
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T20:17:07Z"
---

# Unit Brief: Cutover

## Purpose

Move production from the VPS to the home server without losing data, without two Telegram pollers, and with a tested way back.

## Scope

### In Scope
- Rehearsal at home on a copy of the production database, poller and notifications off.
- The cutover release: stop the VPS, final backup, restore, start, read-back.
- The 14-day rollback window and the owner's decision on the VPS.

### Out of Scope
- Changes to BookSaver's behaviour.
- Car-rental checks.

## Assigned Requirements

| FR | Requirement | Priority |
|----|-------------|----------|
| FR-9 | Rehearsal on a copy of production | Must |
| FR-10 | Cutover with the VPS as rollback | Must |

## Stories

| Story | Title | Priority | Bolt |
|-------|-------|----------|------|
| US-278 | BookSaver is rehearsed at home on a copy of production | Must | 119-cutover |
| US-279 | Production moves home with the VPS held as rollback | Must | 119-cutover |

## Success Criteria

- [ ] Every user's session status after the rehearsal is recorded; users who must log in again are known.
- [ ] Read-back at home shows a completed slot, a delivered message and a `/connect` login.
- [ ] The rollback was exercised on a copy; the VPS decision is recorded after 14 days.
