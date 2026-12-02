---
intent: 043-isolated-login-browser
created: "2026-12-02T02:44:31Z"
completed: "2026-12-02T02:53:34Z"
status: complete
---

# Inception Log: isolated-login-browser

## Overview

**Intent**: Run the `/connect` login browser in its own container with no secrets or data,
recycled after every attempt (GitHub issue #6).
**Type**: brown-field (security hardening)
**Created**: 2026-12-02

## Artifacts Created

| Artifact | Status | File |
|----------|--------|------|
| Requirements | ✅ | requirements.md |
| System Context | ✅ | system-context.md (includes the threat model) |
| Units | ✅ | units.md, units/001-isolated-login-browser/unit-brief.md |
| Stories | ✅ | units/001-isolated-login-browser/stories/*.md |
| Bolt Plan | ✅ | memory-bank/bolts/121-isolated-login-browser |

## Summary

| Metric | Count |
|--------|-------|
| Functional Requirements | 7 |
| Units | 1 |
| Stories | 3 |
| Bolts Planned | 1 |

## Decision Log

| Date | Decision | Rationale | Approved |
|------|----------|-----------|----------|
| 2026-12-02 | Start issue #6 with a minimal change | Moving to the home server did not change the trust boundary | Owner: "we can start working on this isue, it seems like a meaningfulk secuirty measure. design a minimalistic change with ai dlc" |
| 2026-12-02 | Clarifying questions and the requirements checkpoint skipped; the owner reviews all inception documents together before construction | Standing waiver (CLAUDE.local.md point 4); owner: "i will review all the recap docs at once and we will proceed to impelmentation" | Owner |
| 2026-12-02 | Recycle the container by having the worker exit after one attempt, with `restart: always`; no Docker socket for the daemon | A Docker socket would give the daemon root on the VM, which is a bigger hole than the one being closed | Engineering |
| 2026-12-02 | Login container only on a private `booksaver-login` network; Caddy unchanged, the daemon passes the stream through | Putting the login container on `edge` or Caddy on its network would let a compromised browser reach Caddy's private sites | Engineering |
| 2026-12-02 | The deciding session check runs in a headless Chromium in the daemon | A compromised login browser must not be able to get cookies saved that Booking.com did not accept | Engineering |
| 2026-12-02 | Outbound allowlist, Chromium's sandbox, Google, Apple and passkey sign-in, and the scheduled-check browsers left out | Keep the change minimal; each is named as a non-goal and stays open on issue #6 | Engineering, for owner review |
| 2026-12-02 | One unit, one simple bolt | The worker and the daemon change only ship together | Engineering |
| 2026-12-02 | Inception documents approved together; proceed to a minimal implementation | Checkpoints 3 and 4 in one review, as the owner asked | Owner: "this souinds good to me. you can proceed to minimal implementation" |

## Ready for Construction

**Checklist**:
- [x] All requirements documented
- [x] System context defined
- [x] Units decomposed
- [x] Stories created for all units
- [x] Bolts planned
- [x] Human review complete (owner approved all documents together, 2026-12-02T02:53:34Z)
