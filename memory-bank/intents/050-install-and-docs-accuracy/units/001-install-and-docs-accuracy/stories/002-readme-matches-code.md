---
id: 002-readme-matches-code
unit: 001-install-and-docs-accuracy
intent: 050-install-and-docs-accuracy
status: complete
priority: must
created: "2026-12-06T18:09:24Z"
assigned_bolt: 131-install-and-docs-accuracy
implemented: true
---

# Story: US-306 The README matches the shipped code

## User Story

**As** the owner
**I want** every README statement to match what the code does
**So that** a future reader is not misled about how checks, login and deployment work

## Acceptance Criteria

- [x] **Given** "How it works", **When** read, **Then** it says Browser Use supplies the browser session while code builds options, Jev chooses and code parses amounts, and car checks click nothing; no Browser Use Agent is claimed.
- [x] **Given** the install and security text, **When** read, **Then** it matches the new root compose (own secret-less login container).
- [x] **Given** the README, **When** searched, **Then** guided recovery, `bookings trace`, snapshots and the dangling "validators below" are gone, and DOM-drift incidents are said to come only from the `/connect` login check.
- [x] **Given** the hotel path description, **When** read, **Then** it lists only clicks and scrolls.
- [x] **Given** the maintenance and state sections, **When** read, **Then** the stale "explicit gates" sentence and the duplicate "Current state" section are gone.
- [x] **Given** the desktop section, **When** read, **Then** `/connect` is tied to the Docker remote-auth stack and a plain desktop run uses `booksaver auth import`.
- [x] **Given** the VPS runbook reference, **When** read, **Then** it is marked retired with obsolete config examples, and systemd is not presented as exercised.
- [x] **Given** README.md, **When** line lengths are checked, **Then** none exceeds 100 characters.

## Dependencies

### Requires
- US-305 (security text describes the new root compose).

### Enables
- None

## Evidence

- README.md diff: step 3, security bullet, install section (`booksaver-login`), desktop section (`booksaver auth import`), "What it includes", runbook marked retired; no README line over 100 characters.
