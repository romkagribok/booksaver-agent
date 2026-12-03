---
stage: implement
bolt: 129-retire-jev-comparison
created: 2026-12-03T23:53:47Z
---

## Implementation Walkthrough: retire-jev-comparison

### Summary

The paired Jev comparison's settings, repository, tables and tests are gone; the caps that bound
every live Jev price check stay under the same `[jev_comparison]` name. Schema 28 drops the two
comparison tables. The one-off inventory probe script and its test are removed, and test fixtures
no longer set the deprecated `schedule.check_interval`. Code was written by a bounded worker and
reviewed by the main agent.

### Structure Overview

Deletion only: no rename, no new module. The daily Jev cap now sums `jev_price_runs` alone, which
is what it effectively did since the comparison arm was disabled on 2026-10-13.

### Completed Work

- [x] `src/booksaver/domain/price_comparison.py` - settings keep only the live caps and model pin
- [x] `src/booksaver/application/load_config.py` - legacy `enabled`/`participants` keys ignored; self-comparison guard removed
- [x] `src/booksaver/infrastructure/persistence/price_comparison.py` - comparison repository removed
- [x] `src/booksaver/infrastructure/browser/jev_primary_executor.py`, `jev_reservation_facts.py` - daily cap counts Jev price runs only
- [x] `src/booksaver/infrastructure/persistence/sqlite_store.py` - schema 28 migration; comparison deletes removed from booking and user purge
- [x] `src/booksaver/infrastructure/persistence/schema.sql` - comparison tables and index removed
- [x] `config.toml.example` - section documents the caps only
- [x] `scripts/inventory_refresh_probe.py`, `tests/unit/test_inventory_refresh_probe.py` - removed
- [x] Test fixtures in five files - no `schedule.check_interval`
- [x] `package.json`, `package-lock.json` - `js-yaml` 4.3.0 → 4.3.2 for the two high-severity alerts Dependabot raised on enabling (validator tooling only, not runtime); validators pass
- [x] GitHub - Dependabot alerts and security updates on, delete branch on merge on (2026-12-03T23:49:15Z)

### Key Decisions

- **Keep the section name**: the production `config.toml` keeps working with no edit
- **Security updates only, no `dependabot.yml`**: version-update PRs without CI would be untested noise
