---
intent: 043-isolated-login-browser
bolts: [121-isolated-login-browser]
status: live
created: "2026-12-02T03:29:21Z"
---

# Release: the `/connect` login browser runs in its own container

Owner go-ahead 2026-12-02 ("you can proceed to minimal implementation"; one go-ahead covers commit,
merge and deploy under CLAUDE.local.md point 4). Human stage checkpoints skipped under the standing
waiver. Merge gate: Codex reviewed PR #140. It raised one P2 on `afbdf69`, fixed in `a0dd7e8`, and
found no issues on `a0dd7e8`. Merged as `a7b133f`.

## What runs where now

| | Before | After |
|---|---|---|
| Daemon image | `booksaver-agent:arm64-098e33c` (`sha256:6cd3a40a…`) | `booksaver-agent:arm64-a7b133f` (`sha256:6f7d0410…`), code equal to `main` at `a7b133f` |
| Login browser | Inside `booksaver`, with the daemon's environment and `/data` | `booksaver-login` (`booksaver login-worker`), same image, no secret, no volume |
| Networks | `booksaver` on `edge` | `booksaver` on `edge` and `booksaver-login`; `booksaver-login` only on `booksaver-login` |
| `config.toml` | — | `[remote_auth] browser_worker_url = "http://booksaver-login:7000"` |

The only code between the two images is this change (`git log 098e33c..a7b133f -- src Dockerfile`).

## Timeline (UTC, 2026-12-02)

| Time | Step |
|------|------|
| 03:26:29 | Before: `booksaver` healthy on `arm64-098e33c`, 0 restarts |
| 03:27 | `arm64-a7b133f` built on the host from `git archive a7b133f` (log in `~/booksaver-releases/arm64-a7b133f/`) |
| 03:28 | `compose.yml` and `config.toml` backed up to `~/booksaver-releases/arm64-a7b133f/` (`*.before.*`); new config read by the new image's `config show`: `remote_auth.browser_worker : http://booksaver-login:7000` |
| 03:28:54–03:29:21 | New `compose.yml` and `config.toml` installed, `latest` retagged, `docker compose up -d`: network and `booksaver-login` created, `booksaver` recreated |
| 03:29:37 | `booksaver` healthy; gateways enabled; public `/healthz` 200 |

## Read-back

- [x] **Login container (US-283)**: `Mounts: []`, `ReadonlyRootfs: true`, `CapDrop: [ALL]`,
      `SecurityOpt: [no-new-privileges:true]`, memory 1 GiB, 1.5 CPUs, `PidsLimit` 512, `tmpfs` on
      `/tmp` and `/data`, only network `booksaver-login`. Environment names: no secret; the only
      `BOOKSAVER_` variable is the image's `BOOKSAVER_CONFIG` path. `ls /data` is refused. `caddy`
      does not resolve from inside.
- [x] **Recycle at daemon start**: `RestartCount` 1 right after the deploy. The daemon ended any
      stale worker attempt at startup (ADR-067), as designed.
- [x] **Owner's iPhone login (US-284)**, 2026-12-03: signed in with `/connect` from the iPhone,
      including an app switch. Paste needed three tries (nothing the first time, characters
      missing the second). A home-server probe showed the delivery path is lossless and the
      viewer's 50 ms key gap is too short for code boxes that move focus in more than about
      45 ms. Fixed by intent 045 (bolt 125), its own release.
- [ ] **During that login**: not run. The owner logged in before the per-process check was
      started. The same check ran during the integration probe (bolt 121 test walkthrough,
      step 2) with a planted canary, and found no `BOOKSAVER_` variable in any browser or display
      process.
- [x] **After it (US-283, US-285)**: `RestartCount` 2 (1 at deploy, +1 after this attempt, new
      `StartedAt` 2026-12-03T00:11:18Z); owner session `ready`, imported 00:11:17Z after the
      daemon's own probe, validated again 00:13:17Z.
- [x] **Next scheduled slots**: 7 slots planned between 2026-12-02T03:59Z and 19:09Z, all
      `completed`; check outcomes match the days before the deploy (daily `no_equivalent_offer`,
      plus one `extraction_failed` on each side of the deploy).

## Rollback

```bash
ssh homeserver 'cd /opt/srv/booksaver && R=~/booksaver-releases/arm64-a7b133f && cp $R/compose.before.yml compose.yml && cp $R/config.before.toml config.toml && chmod 600 config.toml && docker tag booksaver-agent:arm64-098e33c booksaver-agent:latest && docker compose up -d --remove-orphans'
```
