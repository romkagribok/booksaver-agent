---
intent: 046-login-worker-liveness
phase: inception
status: inception-complete
created: "2026-12-03T00:46:09Z"
updated: "2026-12-03T00:46:09Z"
---

# Requirements: The login worker cannot be jammed, and a stuck one is reported

## Intent Overview

Follow-up to intent 043 (ADR-067, issue #6). After that release, the owner asked how an attacker
who had code running in the login browser could stop the container from restarting in order to
watch other people's logins. The analysis (2026-12-02, side chat) found:

- Restarting wipes everything in the container (read-only root, `tmpfs`, no volume), so the
  attacker must keep the worker from exiting.
- Two ways do that:
  - **Jam**: the worker serves one HTTP request at a time with no read timeout, so a connection
    from inside the container that sends half a request blocks it forever.
  - **Freeze**: Chromium runs as the same user as the worker, so it can stop the worker with
    `SIGSTOP`.
- Either result is a denial of logins, not a leak. A frozen or jammed worker cannot start the
  next attempt, and taking over its role needs `ptrace`, which the Colima VM's
  `kernel.yama.ptrace_scope = 1` blocks (read in production on 2026-12-02).
- Today nobody would notice; users would just see "setup failed".

Owner, 2026-12-03: "let's do 1. and 3." (the read timeout and the stuck-worker alert), then
"do it now". The third fix the analysis offered, Chromium under a separate user, is not in this
intent. It moves to a follow-up issue together with issue #6's remaining hardening.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| A half-sent request cannot jam the worker | The worker answers another request within 10 s while a stalled connection is open | Must |
| The owner learns about a worker that did not recycle | A Telegram message reaches the owner within about two minutes of an attempt whose worker did not come back | Must |

---

## Functional Requirements

### FR-1: Control requests time out
- **Description**: Each control request to the worker has a 5-second socket timeout. A
  connection that stalls is dropped, and the worker's loop goes on checking its deadline and
  the end request.
- **Acceptance Criteria**: A unit test holds a half-sent request open and gets an answer to a
  second request within 10 s; the home-server probe repeats this against the real container.
- **Priority**: Must

### FR-2: The worker reports which boot it is
- **Description**: `GET /health` answers with a random identifier chosen when the worker process
  starts, and whether it holds an attempt. It reveals nothing else.
- **Acceptance Criteria**: Unit tests: the identifier is the same within one process, different
  across processes, and `busy` turns true once an attempt starts.
- **Priority**: Must

### FR-3: The daemon checks the worker recycled and alerts the owner
- **Description**: The daemon records the worker's identifier before each attempt. After it ends
  the attempt, it waits up to 90 s for the worker to answer idle with a new identifier. If that
  never happens, it logs a warning and sends the owner a Telegram message saying logins may be
  failing and how to restart the container. Messages are limited to one per 30 minutes. The
  check runs in the background and never delays the user's result.
- **Acceptance Criteria**: Unit tests for a recycled worker (no alert), a silent worker (alert),
  a worker that answers with the same identifier (alert) and the rate limit; the home-server
  probe pauses a real worker container during an attempt and sees the alert callback fire.
- **Priority**: Must

### FR-4: Records and the issue
- **Description**: ADR-071 records both measures. The home-server runbook explains the alert and
  what to do. Issue #6 is closed with a comment mapping its acceptance criteria to evidence, and
  a follow-up issue holds the remaining hardening.
- **Acceptance Criteria**: ADR in the decision index; runbook section; issue #6 closed; follow-up
  issue open and linked.
- **Priority**: Must

---

## Non-Functional Requirements

| Requirement | Metric | Target |
|-------------|--------|--------|
| No delay for users | Time added to an attempt's result | None (the check runs after the result, in a background thread) |
| No new secret in the worker | Data `/health` returns | A random identifier and a boolean only |
| Alert noise | Messages to the owner | At most one per 30 minutes |

## Constraints

- Standard library only. No Docker socket. The Compose file is unchanged.
- The worker's control port stays reachable only on the private `booksaver-login` network.

## Non-goals

| Item | Where it goes |
|------|---------------|
| Preventing the freeze (Chromium under a separate user) | Follow-up issue |
| Restarting a stuck worker automatically | Needs a Docker socket or a host job; the alert tells the owner instead |
| Outbound allowlist, Chromium's sandbox, scheduled-check browsers | Follow-up issue (from issue #6) |
