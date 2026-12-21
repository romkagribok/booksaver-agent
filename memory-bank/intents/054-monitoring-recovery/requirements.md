---
intent: 054-monitoring-recovery
phase: construction
status: complete
created: "2026-12-20T18:39:24Z"
updated: "2026-12-21T01:41:02Z"
---

# Monitoring coverage and recovery

## Goal

Let each user tell whether BookSaver checked each reservation and what it established.
Keep one reservation's failure from hiding the rest of a scheduled batch. Explain a stall
or recovery accurately even when no price could be verified.

## Scope

Investigate scheduled coverage, shared price validation and history, conclusive savings
state, private stall and recovery notices, and bounded retries through the existing
coordinator. Preserve the 24-hour window, current-run ownership and eligibility checks,
per-user limits, and strict offer rules. Grouped inventory discovery and car extraction
belong to separate investigations.

## Functional requirements

### FR-1 — Preserve verified savings (must)

Unverified totals, uncertain required meals and mixed inconclusive candidates give no price, recovery or new saving. Only a verified offer or a proven negative supersedes a current opportunity. Preserve terminal alternatives separately.

### FR-2 — Account for every monitored reservation (must)

Seven mixed reservations yield distinct skipped, held, attempted and conclusive outcomes. Partial inventory never authorizes stale checks. Isolate individual exceptions before and after history commit. Preserve the committed result and continue later safe checks.

### FR-3 — Report genuine recovery (must)

Keep the 24-hour threshold and one notice per episode. Require newer, fresh, version-matched evidence to recover. Distinguish negative results from verified prices. Isolate delivery failures and keep owner lines private.

### FR-4 — Retry transient failures within daily limits (must)

Allow at most two extra batches per user per UTC day after two then four hours. Prefer regular work and honor spacing. Claim under the coordinator gate, resync and verify target identity. Preserve check counts and claims across restart. No budget increases.

## Non-functional requirements

Use SQLite, one daemon gate, bounded machine codes and synthetic fixtures only. No new
provider, private data in owner messages, or independent scheduler. Verify upgrade and
purge, include rollback guidance and retain existing daily Jev checks. The synthetic
acceptance matrix in [the investigation](investigation.md) governs local validation.
