---
stage: plan
bolt: 129-retire-jev-comparison
created: 2026-12-03T23:44:38Z
---

## Implementation Plan: retire-jev-comparison

### Objective

Remove what only the paired Jev comparison used (intent 026, retired 2026-10-13), keep the live
Jev caps, and do the repository hygiene that ships in the same release.

### Deliverables

- `domain/price_comparison.py`: drop `ComparisonParticipants`, `enabled`, `participants` and
  `admits()`; the caps and cost helpers stay.
- `application/load_config.py`: stop parsing `enabled`/`participants` and drop the
  self-comparison guard; leftover keys are ignored like other unknown keys.
- `infrastructure/persistence/price_comparison.py`: drop `SqlitePriceComparisonRepository`;
  callers in `jev_primary_executor.py` and `jev_reservation_facts.py` count only Jev price runs.
- `sqlite_store.py` and `schema.sql`: schema 28 drops `price_comparisons` and
  `price_comparison_arms` (same shape as `_migrate_v26`); remove their deletes.
- `config.toml.example`: the section documents only the caps.
- Remove `scripts/inventory_refresh_probe.py` (`price_check_probe.py` stays: the runbook uses it).
- Test fixtures stop setting `schedule.check_interval`.
- Tests updated: removed experiment tests, a v27 to v28 migration test, a config test for ignored keys.
- GitHub: Dependabot alerts and security updates on; delete branch on merge on.
- After the release: stale worktrees and merged branches removed; home-server images pruned.

### Dependencies

- None. The comparison arm has been disabled since 2026-10-13.

### Technical Approach

Delete, do not rename: `JevComparisonSettings` and the `[jev_comparison]` name stay so the
production `config.toml` keeps working unchanged.

### Acceptance Criteria

- [ ] ruff, mypy and pytest pass
- [ ] v27 database with comparison rows migrates to 28 without the tables, other rows unchanged
- [ ] config with `enabled = false` and `participants` still loads
- [ ] production image starts, migrates, passes health, and a price check runs
