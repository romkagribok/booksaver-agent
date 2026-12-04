---
version: inventory-0258bba
commit: 0258bba3b00f5956c5745d0a424aa89dacabe548
created: 2026-09-08T22:14:28Z
updated: 2026-09-08T22:26:39Z
status: success
---

# Build: Caller Inventory Outcomes

Final candidate: PR #50, commit `0258bba3b00f5956c5745d0a424aa89dacabe548`.
Container tag: `booksaver-agent:inventory-0258bba`.
Image ID: `sha256:59740dfc836f97af145503c78f332b09cabaf54ac9fc9c684415d76ec861aa9c`.

The final image was built from the qualified `inventory-908f459` base by reinstalling the final
source with the same locked dependencies and browser. Build recipe:
`/opt/booksaver-releases/0258bba/Dockerfile.qualified-base`. The baseline image and earlier results
remain recorded in `history.md` and `verification-908f459.md`.

Final-image offline checks all passed, including four installed-source SHA checks (three unchanged
inventory runtime files plus the corrected readonly-command presentation), clean `pip check`, and
Chromium launch/close. The final development gate passed **1,844 tests** (52 existing warnings,
44.10 seconds), Ruff, and mypy across **117** source files.

Final-image staging passed for the explicit-empty caller: no failure, zero model cost, 29,218 ms.
Father and owner staging passed on the earlier qualified image with identical inventory-source
hashes; they were not rerun on the final image. See `verification-0258bba.md` for evidence boundaries.

Build → development verification → staging → production verification is complete. Current-head
Bugbot succeeded for `0258bba`; the merge gate passed with one successful check and one resolved
Cursor thread. PR #50 merged at 2026-09-08T22:26:40Z as
`98c6c7319d09ee8279417b2e73c5d836f3c97278`. The VPS checkout advanced to that merge while the exact
tested image above, labeled source `0258bba`, was promoted at approximately 2026-09-08T22:27:00Z.

Production runtime verification passed. The user's existing conditional build/staging/production
authorization covered this sequence. Native Telegram `/bookings` acceptance remains pending the
user's normal interaction; successful production health is not a claim of Telegram or price-result
acceptance. The explicit-empty caller does not need to reconnect for this correction.

Release evidence recorded: 2026-09-08T22:29:01Z.
