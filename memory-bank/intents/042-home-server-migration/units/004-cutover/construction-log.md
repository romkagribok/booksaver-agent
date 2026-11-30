---
unit: 004-cutover
intent: 042-home-server-migration
created: "2026-11-30T02:18:19Z"
last_updated: "2026-11-30T14:40:58Z"
---

# Construction Log: 004-cutover

## Original Plan

**From Inception**: 1 bolt planned
**Planned Date**: 2026-11-29

| Bolt ID | Stories | Type |
|---------|---------|------|
| 119-cutover | US-278, US-279 | simple-construction-bolt |

## Replanning History

| Date | Action | Change | Reason | Approved |
|------|--------|--------|--------|----------|
| 2026-11-30T02:18:19Z | rescope | Stories reworded to the owner's decisions of 2026-11-30 | See the inception log | Owner |

## Current Bolt Structure

| Bolt ID | Stories | Status | Changed |
|---------|---------|--------|---------|
| 119-cutover | US-278, US-279 | ⏳ in-progress | 2026-11-30T02:18:19Z |

## Execution History

| Date | Bolt | Event | Details |
|------|------|-------|---------|
| 2026-11-30T02:18:19Z | 119-cutover | started | Plan written and stage closed; owner go-ahead 2026-11-30 ("otherwise we can proceed with the cutover"). Human stage checkpoints skipped under the standing waiver (CLAUDE.local.md point 4) |
| 2026-11-30T02:23:01Z | 119-cutover | vps-stopped | Through the operations agent: VPS daemon stopped in 28 s, exit 0, stays stopped |
| 2026-11-30T02:23:46Z | 119-cutover | home-live | Final copy into an empty volume, read back identical; live `.env` and `config.toml`; public door opened; home daemon started on `arm64-a4e8ef1`, replaced by `arm64-098e33c` at 02:38:40Z |
| 2026-11-30T02:53:29Z | 119-cutover | read-back | Owner `/bookings`, `/checknow`, `/connect` through the public door, and messages delivered; counts match. Pending: the first scheduled slot (08:42:51Z) and each user's session after their first check at home. Release record `098e33c-home-server-cutover.md`. Bolt stays open until then |
| 2026-11-30T14:40:58Z | 119-cutover | scheduled-read-back | Through the operations agent: the first scheduled slots at home completed for all three users (08:42:51Z, 13:03:36Z, 14:09:53Z); refreshes complete with the same reservation counts as on the VPS; all sessions `ready` and validated from home; nobody must reconnect; first scheduled nightly copy written 09:15:02Z. Release record set to `live` |
| 2026-11-30T14:40:58Z | 119-cutover | completed | Walkthroughs written; the VPS stays stopped until the owner cancels it after 2026-12-14. Closed with `bolt-complete.cjs` |

## Execution Summary

| Metric | Value |
|--------|-------|
| Original bolts planned | 1 |
| Current bolt count | 1 |
| Bolts completed | 0 |
| Bolts in progress | 1 |
| Bolts remaining | 0 |
| Replanning events | 1 |
