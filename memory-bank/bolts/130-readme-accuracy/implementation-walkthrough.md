---
stage: implement
bolt: 130-readme-accuracy
created: 2026-12-06T01:31:20Z
---

## Implementation Walkthrough: readme-accuracy

### Summary

README.md corrected in four places; nothing else in the repository outside `memory-bank/` changed.

### Completed Work

- [x] Prerequisites host line: tested on Linux server and macOS with Colima; Windows with WSL2 untested
- [x] Jev price-method section: caps live in `[jev_comparison]`, name kept so existing configs load; `enabled` flag sentence removed; `jev_price_runs` sentence kept
- [x] "Jev price comparison (paired mode)" section deleted; DOM-drift incident paragraph kept
- [x] Heading "Data, model, and security boundaries" and "raw API keys to the model."; no `#data-llm` anchor existed

### Key Decisions

- **The remaining "enabled" hit is unrelated**: "a DNS name if `/connect` is enabled"
