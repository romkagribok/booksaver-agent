---
intent: 048-maintenance-closeout
phase: inception
status: construction
created: "2026-12-03T23:41:53Z"
updated: "2026-12-03T23:41:53Z"
---

# Requirements: Close out loose ends before maintenance mode

## Intent Overview

On 2026-12-03 the owner said every feature they wanted is built and asked to put BookSaver into
maintenance mode: "tie up all the loose ends in the repo you can find and report". A read-only
review of origin/main (8f3b8ee), the worktrees and production found:

- Shipped work still open in the records: intents 003, 029, 030 (unit 004), 040, 042 and 045,
  bolts 097, 101, 113, 116 and 125, two complete bolts (050, 051) without a completion stamp, and
  release records whose status never became final.
- Release evidence that exists only outside `main`: untracked records in the main clone and in
  old Codex worktrees.
- A README and Dockerfile that still describe the deleted VPS and do not mention car rentals.
- The retired Jev price comparison (intent 026, retired 2026-10-13) still fully present in code,
  config and the database.
- One-off probe script, a deprecated config key in test fixtures, 18 worktrees and 140 merged
  branches, about 30 GB of old images on the home server, and Dependabot alerts switched off on a
  public repository.

Owner, 2026-12-03, on the review: "sounds good. jev comparison that is no longer needed needs to
be removed. why would we need github ci? dependabot is good. everything else sounds good."

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| The records say what is true | `status-integrity.cjs` reports no inconsistency; no shipped intent, bolt, story or release is left open | Must |
| Nothing valuable lives only outside `main` | Every release record found outside `main` is merged or recorded as superseded | Must |
| Less code to maintain | The comparison experiment's modules, config section and tables are gone | Must |
| The owner hears about vulnerable dependencies | Dependabot alerts and security updates are on | Must |

---

## Functional Requirements

### FR-1: Close shipped work in the records
- **Description**: Each open intent, unit, story, bolt and release record is brought to a final
  status that matches what is live, with undelivered acceptance criteria descoped in writing.
  Bolts close only through `bolt-complete.cjs`. `story-index.md` matches the story files.
- **Acceptance Criteria**: `npm run validate:aidlc` has no errors and `status-integrity.cjs`
  none; no artifact of a shipped intent is in progress or draft.
- **Priority**: Must

### FR-2: Merge release evidence left outside main
- **Description**: The untracked release records and deployment notes in the main clone and old
  worktrees are committed, or listed as superseded when `main` already holds newer copies.
- **Acceptance Criteria**: Each item from the review has a disposition in the bolt walkthrough.
- **Priority**: Must

### FR-3: Docs describe what runs today
- **Description**: The README covers car rentals and generic server hosting, and points to the
  home-server runbook. The VPS runbook and Dockerfile header say the VPS is retired.
- **Acceptance Criteria**: No README line presents the VPS as the current deployment.
- **Priority**: Should

### FR-4: Remove the retired Jev price comparison
- **Description**: Remove what only the paired experiment used: the `enabled` and
  `participants` settings and the self-comparison guard, `ComparisonParticipants`,
  `SqlitePriceComparisonRepository` and the comparison rows it added to the daily spend, the
  comparison deletes in the store, and their tests. A schema migration drops `price_comparisons`
  and `price_comparison_arms`. The `[jev_comparison]` section itself stays: its
  `max_daily_cost_usd`, `max_calls_per_arm` and `arm_timeout_seconds` cap every live Jev
  price check (the USD 0.25 per user per day cap the owner keeps on purpose). A config that still
  has `enabled` or `participants` loads; the keys are ignored.
- **Acceptance Criteria**: Full quality gate passes; a v27 database migrates and no longer has the
  tables; production runs the new image and its health check passes.
- **Priority**: Must

### FR-5: Repository hygiene
- **Description**: Remove the one-off `scripts/inventory_refresh_probe.py` (`price_check_probe.py`
  stays; the home-server runbook uses it). Test fixtures stop using the deprecated
  `schedule.check_interval`. Dependabot alerts and security updates are on, merged branches are
  deleted automatically, stale worktrees and merged branches are removed, and old images on the
  home server are pruned to `latest` plus one rollback image.
- **Acceptance Criteria**: Evidence of each in the release record.
- **Priority**: Should

---

## Non-Functional Requirements

| Requirement | Metric | Target |
|-------------|--------|--------|
| No production data loss beyond the retired tables | Rows in other tables before and after the migration | Unchanged |
| Rollback | A rollback image is kept | The current `latest` is retagged before deploying |

## Constraints

- No behaviour change for users. The comparison arm has been disabled since 2026-10-13.
- The nightly copy in `~/booksaver-backups` keeps 14 days of the dropped tables.

## Non-goals

| Item | Why |
|------|-----|
| GitHub Actions CI | Owner: "why would we need github ci?"; the quality gate stays manual |
| Dependabot version-update PRs | Without CI they would be untested noise; security updates only |
| Salvaging the September performance-audit worktrees | The patch no longer applies and half of it targets retired code |
| Fixing the Chromium teardown defect in the 2026-10-10 maintenance-log entry | Behaviour change; left recorded as a known issue |
