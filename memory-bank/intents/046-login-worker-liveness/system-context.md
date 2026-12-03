---
intent: 046-login-worker-liveness
phase: inception
status: draft
created: "2026-12-03T00:46:09Z"
updated: "2026-12-03T00:46:09Z"
---

# The login worker cannot be jammed, and a stuck one is reported - System Context

## System Overview

Same parts as intent 043: the daemon (`booksaver`) drives the login worker (`booksaver-login`) on
the private `booksaver-login` network. This intent adds a read timeout to the worker's control
requests, a `GET /health` answer, and a background check in the daemon that alerts the owner
through the existing Telegram bot.

## Actors

- **Owner** (human): receives the alert and restarts the container.
- **Attacker** (threat): has code running in the login browser and tries to keep the container alive.

## Data Flows

| From | To | Data |
|------|----|------|
| Daemon | Worker | `GET /health` before an attempt and after it ends |
| Worker | Daemon | `{"boot": <random hex>, "busy": <bool>}` |
| Daemon | Telegram | One message to the owner's chat when the worker did not recycle |

## Threat Model Changes

| Attack | Before | After |
|--------|--------|-------|
| Jam the worker with a half-sent request | Worker blocked forever; logins fail silently | Request dropped after 5 s; the worker carries on and recycles |
| Freeze the worker with `SIGSTOP` | Logins fail silently | Logins still fail, but the owner is told within about two minutes of the attempt |
| Take over the worker's role | Blocked by `ptrace_scope = 1` | Unchanged |
