---
intent: 045-reliable-mobile-paste
bolts: [125-reliable-mobile-paste]
status: deployed-verified
created: "2026-12-03T00:37:42Z"
---

# Release: paste reaches the remote login reliably from a phone

Owner go-ahead 2026-12-03 ("yeah sounds good, please implemnt this fix leanly."; one go-ahead covers
commit, merge and deploy under CLAUDE.local.md point 4). Human stage checkpoints skipped under the
standing waiver. Merge gate: Codex reviewed PR #144 and found no major issues on `af2d47b`.
Merged as `cf125c9`.

## What runs where now

| | Before | After |
|---|---|---|
| Image (`booksaver` and `booksaver-login`) | `booksaver-agent:arm64-8fbc393` (`sha256:6c632ec2…`) | `booksaver-agent:arm64-cf125c9` (`sha256:18acf8fe…`), code equal to `main` at `cf125c9` |
| Viewer paste key gap | 50 ms | 150 ms |
| Paste while reconnecting | dropped silently | status: nothing was pasted, paste again once Connected |

The only code between the two images is `viewer.py` (`git diff --stat 8fbc393 cf125c9 -- src
Dockerfile deploy pyproject.toml`). `compose.yml` and `config.toml` are unchanged.

## Timeline (UTC, 2026-12-03)

| Time | Step |
|------|------|
| 00:35:06 | Before: `booksaver` healthy on `arm64-8fbc393`; no slot running |
| 00:35–00:36:51 | `arm64-cf125c9` built on the host from `git archive cf125c9` (log in `~/booksaver-releases/arm64-cf125c9/`); the image's viewer has the 150 ms gap and the new message |
| 00:37:09 | `latest` retagged, `docker compose up -d`: `booksaver` and `booksaver-login` recreated |
| 00:37:42 | `booksaver` healthy; gateways enabled; public `/healthz` 200 |

## Read-back

- [x] **Serving the new viewer**: a public `GET /connect/<unknown link>` returns the page with
      `pasteKeyIntervalMs=150` and the `pasteUnavailable()` calls.
- [x] **Login container**: on `sha256:18acf8fe…`, `RestartCount` 1 after the daemon's startup
      recycle (ADR-067), as designed.
- [x] **Owner's real paste (US-295)**: one `/connect` login from the iPhone with a code pasted
      once arrives whole. User 1's `connect` sync at 2026-12-03T00:45:12Z completed with a new
      session, 7.5 minutes after promotion (the one before the deploy, 00:13:17Z, was
      `incomplete`); the owner confirmed on 2026-12-03 that it was a single paste.
- [x] **Next scheduled slots**: completed as before. Scheduled syncs for users 1, 3 and 4 after
      the deploy all ended `complete` (read-only database read, 2026-12-03).

## Rollback

```bash
ssh homeserver 'cd /opt/srv/booksaver && docker tag booksaver-agent:arm64-8fbc393 booksaver-agent:latest && docker compose up -d'
```

## Final status

`deployed-verified` at 2026-12-03T23:47:17Z, recorded by the intent 048 close-out. Container logs from this release
were lost when release `6adbf24` recreated both containers at 01:19Z; the evidence above comes from
the production database and the owner's confirmation.
