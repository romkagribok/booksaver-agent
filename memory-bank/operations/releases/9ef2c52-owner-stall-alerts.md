---
intent: 046-owner-stall-alerts
bolts: [126-owner-stall-alerts]
status: complete
created: "2026-12-03T01:02:22Z"
---

# Release: the owner hears when another user's monitoring stalls

Owner go-ahead 2026-12-02 ("just close the issue and wihtout creating anew one and implement the
proposed alert fix"; one go-ahead covers commit, merge and deploy under CLAUDE.local.md point 4).
Human stage checkpoints skipped under the standing waiver. Merge gate: Codex reviewed PR #146 on
`35ff1b1` with no findings; `scripts/codex_merge_gate.py 146` passed. Merged as `9ef2c52`.

## What runs where now

| | Before | After |
|---|---|---|
| Image (`booksaver` and `booksaver-login`) | `booksaver-agent:arm64-cf125c9` (`sha256:18acf8fe…`) | `booksaver-agent:arm64-9ef2c52` (`sha256:f34b47c6…`), code equal to `main` at `9ef2c52` |
| Invited user's stall or recovery notice | sent to the user only | also one content-free line to the owner chat |

The only code between the two images is the alert change (`git diff --stat cf125c9 9ef2c52 -- src
Dockerfile deploy pyproject.toml compose.yml`: `check_coordinator.py`, `monitoring_stall.py`,
`user.py`, `admin_commands.py`). `compose.yml` and `config.toml` are unchanged.

## Timeline (UTC, 2026-12-03)

| Time | Step |
|------|------|
| 00:59:35 | Before: `booksaver` healthy on `arm64-cf125c9`; no slot running |
| 00:59:42–01:02:07 | `arm64-9ef2c52` built on the host from `git archive 9ef2c52` (log in `~/booksaver-releases/arm64-9ef2c52/`); the image's `owner_stall_message` renders the new owner line |
| 01:02:15 | No slot running; `latest` retagged, `docker compose up -d`: `booksaver` and `booksaver-login` recreated |
| 01:02:22 | `booksaver` healthy on `sha256:f34b47c6…`; Telegram and remote-auth gateways enabled; public `/healthz` 200 |
| 01:57:00–01:59:09 | User 4's scheduled slot ran on the new code and completed; its stall report followed |
| 02:33 | Read-back: daemon healthy; no stall-report error or traceback in the logs since 01:02 |

## Read-back

- [x] **Serving the new code**: both containers on `sha256:f34b47c6…`; `booksaver-login`
      `RestartCount` 1 after the daemon's startup recycle (ADR-067), as designed.
- [x] **Owner line can be delivered**: `owner_chat_id` is set in `config.toml`; users 3 and 4 are
      invited (`role = user`), user 1 is the owner.
- [x] **No open stalls at deploy**: `monitoring_stall_notices` was empty at 01:02, so no earlier
      stall is left without an owner line.
- [x] **Next scheduled slot**: user 4's slot planned for 01:57:00 completed at 01:59:09; the logs
      since 01:02 contain no "Could not report monitoring stalls", no owner-line warning and no
      traceback. `monitoring_stall_notices` is still empty, so no notice was due.
- **First real owner line (not observed, not schedulable)**: it needs an invited user's reservation
  to go 24 hours without a verified price. The behaviour is covered by the four coordinator tests in
  PR #146; the release is closed without waiting for such an outage. A booking with 85
  `no_equivalent_offer` results is not a stall: that code counts as a conclusive result
  (`SqliteMonitoringStallRepository`), so no notice is expected for it.

## Superseded

Release `6adbf24-login-worker-liveness.md` (intent 047) later replaced this image with
`arm64-6adbf24`, whose code contains `9ef2c52`; the owner stall lines stay live. The rollback
below now also removes intent 047's change; use that release's rollback first.

## Rollback

```bash
ssh homeserver 'cd /opt/srv/booksaver && docker tag booksaver-agent:arm64-cf125c9 booksaver-agent:latest && docker compose up -d'
```
