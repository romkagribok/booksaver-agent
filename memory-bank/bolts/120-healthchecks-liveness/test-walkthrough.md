---
stage: test
bolt: 120-healthchecks-liveness
created: "2026-12-01T00:58:00Z"
---

## Test Walkthrough: healthchecks-liveness

| Criterion | Result |
|-----------|--------|
| Healthy → ping | First run at load: exit 0, container `healthy`; launchd runs it every 300 s (see `runs` below) |
| Stopped → failure ping → Telegram alert | 00:54:08Z container stopped, run kicked: exit 0 (`/fail` accepted). Owner confirmed the healthchecks.io DOWN message in Telegram |
| Started → recovery | 00:54:16Z started, `healthy` at 00:54:22Z, run kicked: exit 0. Owner confirmed the UP message |
| Workflow and secrets gone | Workflow deleted in PR #137; `gh secret list` empty |

The container was stopped for 14 s for the test. The log `~/booksaver-backups/liveness-ping.log`
is empty: `curl -fsS -o /dev/null` writes nothing on success.
