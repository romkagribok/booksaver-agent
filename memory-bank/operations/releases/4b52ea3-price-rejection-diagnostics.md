# Release 4b52ea3 — Price rejection diagnostics

- Date: 2026-09-06; PR #47 merged as `4b52ea3ab6423a581464c5177b4c80a53c819861`.
- AI-DLC: Intent 023, Unit 009, US-174, Bolt 068 completed.
- Scope is diagnostic-only: no acceptance, matching, routing, or model-policy change.
- Current-head Bugbot hit its usage limit. Owner's explicit waiver applied; not a passed review.

## Verification

- 1,977 tests passed, Ruff, mypy (131 files), CLI smoke and both AI-DLC validators passed.
- Independent review found no blocking acceptance, privacy, indexing, or size issues.
- Installed-image smoke verified evidence reason collection and raw-text exclusion.
- Compose and effective configuration validation passed: consented_users, browser_use price
  executor, agentic inventory; existing one-dollar/job and ten-dollar/day limits unchanged.
- Daemon stopped cleanly before state backup and isolated live replay. Production data mounted
  read-only; replay used a temporary cloned database/session vault and sent no notifications.
- Live coordinator replay completed with exit 0 and accepted authenticated mobile-web USD
  observation. Check `e1d67459-bfbf-4036-b51a-9c5e4e190e1a` used browser-use-price-v1,
  cost USD 0.133686, price-stage duration 71,572 ms, no fallback, zero violations.
- Captured persisted price-validation-v1 event: five observed offers; two explicitly
  nonrefundable offers rejected at evidence gate; three room comparisons, one matched/selected,
  two room mismatches (twin and hearing-accessible hints). No raw labels or page text captured.
- This successful sample does not establish the cause of earlier intermittent rejections.
  New production checks now retain comparable diagnostics for that investigation.
- Promoted exact tested image `sha256:aa67ef15c0ac13f911256696027bb7a87560080018995b304c865c86237db94d`.
- OCI revision matches merged commit. Internal/public health endpoints returned 200;
  clean startup, zero restarts/OOM, SQLite quick_check ok, zero foreign-key violations.
- Caddy stayed running with existing 80/443 ports. No human Telegram test claimed.

## Recovery and limitations

- Previous image tagged `booksaver-agent:rollback-pre-4b52ea3` (PR #46 runtime preserved).
- Config, environment and quiesced data backup: `/opt/booksaver-backups/4b52ea3-price-diagnostics/`.
- Data archive SHA256: `a9f3c9e0bceb72a523e3c0870b8d1fcce8c6372c36d3a4850dd93df0ced0a2bb`.
- No schema change. Old binaries cannot decode the new price_validation trace event; keep this
  image for trace inspection if runtime rollback is needed. Do not restore data without approval.
- Per-offer diagnostic details capped at 20; acceptance still evaluates all offers. Allowlisted
  lexical hints intentionally cannot reconstruct every raw naming difference. Query diagnostics
  retain the first failing query gate; evidence diagnostics collect all failed offer predicates.
