---
intent: 050-install-and-docs-accuracy
created: "2026-12-06T18:09:24Z"
completed: "2026-12-06T18:09:24Z"
status: complete
---

# Inception Log: install-and-docs-accuracy

## Overview

**Intent**: Give the root install the isolated login container and correct stale README and
adjacent text found by the 2026-12-06 audit.
**Type**: brown-field (compose, config, one alert string, docs)
**Created**: 2026-12-06

## Artifacts Created

| Artifact | Status | File |
|----------|--------|------|
| Requirements | ✅ | requirements.md |
| System Context | ✅ | system-context.md |
| Units | ✅ | units.md, units/*/unit-brief.md |
| Stories | ✅ | units/*/stories/*.md |
| Bolt Plan | ✅ | memory-bank/bolts/131-install-and-docs-accuracy |

## Summary

| Metric | Count |
|--------|-------|
| Functional Requirements | 3 |
| Units | 1 |
| Stories | 3 |
| Bolts Planned | 1 |

## Decision Log

| Date | Decision | Rationale | Approved |
|------|----------|-----------|----------|
| 2026-12-06 | Mirror the home-server login service in the root compose | README and ADR-067/ADR-071 promise it; no new ADR needed | Owner |
| 2026-12-06 | Fix text only for dead code, do not remove it | Maintenance mode; removal is a separate change | Owner |
| 2026-12-06 | No live `docker compose up` | Local Docker daemon off, home server unreachable (Tailscale off); verify by unit tests and YAML parsing | Owner informed |
| 2026-12-06 | All inception checkpoints skipped | Standing waiver (CLAUDE.local.md point 4) | Owner standing waiver |

## Ready for Construction

**Checklist**:
- [x] All requirements documented
- [x] System context defined
- [x] Units decomposed
- [x] Stories created for all units
- [x] Bolts planned
- [x] Human review complete (skipped under the standing waiver; owner go-ahead 2026-12-06)
