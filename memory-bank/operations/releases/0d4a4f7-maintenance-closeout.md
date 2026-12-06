---
intent: 048-maintenance-closeout
bolts: [128-records-closeout, 129-retire-jev-comparison]
status: deployed-verified
verified: "2026-12-06T01:04:40Z"
created: "2026-12-04T15:15:49Z"
---

# Release: retire the Jev comparison, maintenance mode

Owner go-ahead 2026-12-03 ("everything else sounds good"; "schedule an automatic thing to post all
this to github tmw and officially close booksaver"); run by the scheduled task on 2026-12-04. Human
stage checkpoints skipped under the standing waiver (CLAUDE.local.md point 4). Merge gate: Codex
reviewed PR #151 with no findings on `f003595` and on the final head `fd06971`;
`scripts/codex_merge_gate.py 151` printed `passed` (exit 0). Merged as `0d4a4f7`. Deployed through
the operations agent.

## What runs where now

| | Before | After |
|---|---|---|
| Image (both services) | `booksaver-agent:arm64-6adbf24` (`sha256:eb81d27c…`) | `booksaver-agent:arm64-0d4a4f7` (`sha256:b645a4d9…`), code equal to `main` at `0d4a4f7` |
| Schema | 27 | 28 (`price_comparisons`, `price_comparison_arms` dropped) |
| `compose.yml`, `config.toml` | — | unchanged (backed up to `~/booksaver-releases/arm64-0d4a4f7/`) |

## Timeline (UTC, 2026-12-04)

| Time | Step |
|------|------|
| 15:00 | Production row counts taken read-only; schema 27 |
| 15:07:54–15:09:38 | `arm64-0d4a4f7` built on the host from `git archive 0d4a4f7` (log in `~/booksaver-releases/arm64-0d4a4f7/build.log`) |
| 15:09:50 | Rehearsal: the new image migrated a throwaway copy of the production database (no network): schema 28, only the two comparison tables gone, every other count unchanged, `integrity_check` ok, 0 foreign-key violations |
| 15:10:09 | No login or browser in progress in either container; no slot running |
| 15:10:14 | `latest` retagged as `rollback-pre-maintenance-6adbf24`; `compose.yml` and `config.toml` backed up |
| 15:10:14–15:10:34 | `latest` → `arm64-0d4a4f7`, `docker compose up -d`: both containers recreated |
| 15:10:48 | `booksaver` healthy; Telegram and remote-auth gateways enabled; public `/healthz` 200 |

## Read-back

- [x] **Migration (US-302)**: `schema_meta` newest row `(28, 2026-12-04T15:10:34Z)`. Row counts
      before/after: `price_comparisons` 106 and `price_comparison_arms` 212 gone; every other table
      unchanged except `schema_meta` (+2, one row per container start, as at 27) and
      `scheduled_check_slots` 288 → 282, the daemon's normal 30-day pruning of finished slots at
      startup (`prune_terminal`; oldest day left 2026-11-04).
- [x] **Live Jev caps kept (US-302)**: the startup line reads
      `Jev is the price method model=jev-1.13.0 daily_cap_per_user_nano_usd=250000000` (USD 0.25)
      with the production `config.toml` unchanged.
- [x] **Price check on the new image (US-302)**: the runbook's notification-free
      `price_check_probe.py` on a throwaway clone at 15:11–15:14: inventory read, Jev price run
      metered (USD 0.000356), result `no_equivalent_offer` for the owner booking that has failed
      55 checks in a row since before this release (noted 2026-12-03; not caused by it).
- [x] **Next scheduled slot**: user 1's slot planned 2026-12-04T19:31:39Z ran on schedule
      (`completed`, started 19:31:39Z, finished 19:33:25Z). Two Jev runs were metered at 19:33:02Z
      (inventory read `observed`, USD 0.000442; price `unavailable`, USD 0.000352), and one
      `check_history` row: `no_equivalent_offer` for the owner booking that was already failing.
      Read back 2026-12-06T01:04:40Z: all 12 slots since the deploy `completed` (4 successful checks, 10 failures,
      all from the two bookings that were already failing). `booksaver` up 34 h and healthy,
      `/healthz` 200, schema 28. The only tracebacks in 34 h of logs are the Telegram long-poll's
      `SSL: UNEXPECTED_EOF` (25, a known issue).
- [x] **Containers**: both on `sha256:b645a4d9…`; `booksaver` 0 restarts, `booksaver-login` 1 (the
      daemon's startup recycle, ADR-067).

## Repository and host hygiene (US-303)

- [x] GitHub: Dependabot alerts and security updates on, delete branch on merge on
      (2026-12-03T23:49:15Z). Alerts 1 and 2 (`js-yaml`) fixed by PR #151; Dependabot closed its
      duplicate PR #152 itself at 15:09:40Z. No open alerts.
- [x] Worktrees: 16 stale worktrees removed and pruned after a fresh `git status` matched the
      2026-12-03 triage. The dropped performance-audit diffs were saved outside the repository first.
- [x] Branches: 62 merged local branches deleted with `git branch -d`; 81 merged remote branches
      deleted. Only `main` remains on GitHub.
- [x] Images: 12 old `booksaver-agent` tags removed with `docker rmi`; kept `latest`,
      `arm64-0d4a4f7` and `rollback-pre-maintenance-6adbf24`. Volumes untouched.

## Rollback

```bash
ssh homeserver 'cd /opt/srv/booksaver && docker tag booksaver-agent:rollback-pre-maintenance-6adbf24 booksaver-agent:latest && docker compose up -d'
```

Rolling back is safe on the schema 28 database: `6adbf24` does not refuse a newer schema, and it
re-runs `schema.sql` on every start, which recreates the two comparison tables empty, so its daily
spend sum adds zero for them. Their old rows are in the nightly copies (`~/booksaver-backups`, 14 kept)
if they are ever wanted.
