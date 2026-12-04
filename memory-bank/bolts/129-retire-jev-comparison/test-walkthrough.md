---
stage: test
bolt: 129-retire-jev-comparison
created: 2026-12-03T23:53:47Z
---

## Test Walkthrough: retire-jev-comparison

### Summary

Full gate green: ruff, mypy (121 files), pytest 2747 passed, 1 skipped (Linux-only), 0 warnings
(was 2754 passed, 38 warnings; the drop is the removed probe and experiment tests).

### New Tests

- [x] `test_v27_to_v28_drops_the_paired_comparison_tables` - a schema 27 database with a row in each comparison table migrates to 28 without them; other rows intact; reopening is a no-op
- [x] `test_legacy_enabled_and_participants_keys_are_ignored` - a config with `enabled = false` and `participants = "all"` loads and the caps parse

### Updated Tests

- [x] Schema version assertions 27 → 28 in six integration tests
- [x] Experiment-only config cases removed from `test_jev_comparison_config.py` and `test_agent_config.py`

### Pending (release read-back)

- [ ] Production migrates to 28, health passes, a price check runs
- [ ] Stale worktrees, merged branches and old images removed after merge
