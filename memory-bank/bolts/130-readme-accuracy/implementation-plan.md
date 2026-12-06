---
stage: plan
bolt: 130-readme-accuracy
created: 2026-12-06T01:31:07Z
---

## Implementation Plan: readme-accuracy

### Objective

Make README.md state only what is true.

### Deliverables

- Prerequisites host line names tested platforms.
- "Jev as the price method" says caps live in `[jev_comparison]` (name kept so existing configs load); keeps the `jev_price_runs` sentence.
- "Jev price comparison (paired mode)" section deleted; DOM-drift paragraph kept.
- "Data, model, and security boundaries" heading and sentence say "model".

### Dependencies

- None. Basis: PR #151 removed the paired mode and the `enabled` flag (`load_config.py`, `price_comparison.py`).

### Technical Approach

Edit README.md only; grep for stale words afterwards.

### Acceptance Criteria

- [ ] Greps for `LLM`, `paired`, `enabled`, `Linux host`, `data-llm` find nothing stale
- [ ] Validators report 0 errors, 0 inconsistencies
