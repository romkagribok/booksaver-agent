# Home Server Runbook: BookSaver

How BookSaver runs on the owner's home server. The server itself (macOS settings, Tailscale,
Colima, the shared Caddy with its private and public doors, the `/opt/srv` layout, updates and
the host read-back) is set up and maintained from
[romkagribok/home-server](https://github.com/romkagribok/home-server/blob/main/docs/runbook.md). This file assumes that server exists and covers only what
BookSaver adds to it.

Status of each section is marked: **verified** (read back on the date given) or **pending**.

---

## 1. This deployment

| | |
|---|---|
| Host | `homeserver` on the tailnet (`homeserver.local` at home): M2 MacBook, 8 GB RAM, macOS 27.2.1 |
| Public door | `https://homeserver.tail13d739.ts.net` (Tailscale Funnel → Caddy `:81`) |
| BookSaver files | `/opt/srv/booksaver/` and `/opt/srv/caddy/public/booksaver.caddy` |
| Host read-back | `scripts/check.sh homeserver` from a home-server checkout ([section 7](https://github.com/romkagribok/home-server/blob/main/docs/runbook.md#7-check-it)) |

Host settings, the two doors and the rules for adding a service are in
[home-server sections 2 to 5](https://github.com/romkagribok/home-server/blob/main/docs/runbook.md#2-build-the-machine). BookSaver follows those rules: no
published ports, joins the `edge` network, and is public only through its file in `public/`.

## 2. BookSaver

**Production since 2026-11-30T02:23:46Z** (release record `098e33c-home-server-cutover.md`). The VPS was deleted by the owner on 2026-12-01 (UTC; owner, "vps is deleted"); there is no rollback to it. Files: `deploy/home-server/compose.yml`
to `/opt/srv/booksaver/compose.yml`, `deploy/home-server/booksaver.caddy` to
`/opt/srv/caddy/public/booksaver.caddy`.

Building an image, from the admin Mac, with no repository credential on the server:

```bash
git archive <sha> | ssh homeserver 'docker build -t booksaver-agent:<name>-<sha7> -'
```

This is a full build from `Dockerfile` (about two minutes). Build and suite logs go in
`~/booksaver-releases/<name>-<sha7>/` on the host. `docker build` prints a deprecation notice for
the legacy builder; `brew install docker-buildx` adds the current one.

### Production at home

`/opt/srv/booksaver` holds `compose.yml`, `.env` and `config.toml` (both mode 600, production's
own, `public_url = "https://homeserver.tail13d739.ts.net"`); the volume
`booksaver_booksaver-data` holds `/data`. `/opt/srv/caddy/public/booksaver.caddy` opens the login
page through Funnel. Only this machine may poll the bot token: never start the VPS container while
this one runs.

Deploying a new version, from the admin Mac:

```bash
git archive <sha> | ssh homeserver 'docker build -t booksaver-agent:arm64-<sha7> -'
ssh homeserver 'cd /opt/srv/booksaver && docker tag booksaver-agent:arm64-<sha7> booksaver-agent:latest && docker compose up -d'
```

One notification-free check of the owner's own booking (works on a throwaway clone):

```bash
cd /opt/srv/booksaver
docker compose run --rm --no-deps -T --entrypoint python booksaver \
  /app/scripts/price_check_probe.py --config /data/config.toml --timeout-seconds 300
```

The copy of the VPS's data taken at the cutover used `deploy/home-server/export_data.py` into an
empty volume (release record). **Never run `docker compose down -v` here now:** it deletes
production's data. To restore, use a nightly copy below.

### Isolated login browser (ADR-067)

`compose.yml` runs a second container, `booksaver-login` (`booksaver login-worker`), for the
`/connect` browser. It has no secret, no config and no volume. It is on the private network
`booksaver-login` with the daemon only, and it restarts after every login attempt.
`config.toml` must set `[remote_auth] browser_worker_url = "http://booksaver-login:7000"`;
`booksaver config show` prints it. Isolation checks, read-only:

```bash
ssh homeserver 'docker inspect booksaver-login --format "{{json .Mounts}} {{.HostConfig.ReadonlyRootfs}} {{.HostConfig.CapDrop}} {{.HostConfig.SecurityOpt}} {{.HostConfig.Memory}} {{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}} {{json .NetworkSettings.Networks}} {{.RestartCount}} {{.State.StartedAt}}"'
ssh homeserver 'docker exec booksaver-login sh -c "env | grep ^BOOKSAVER_ | cut -d= -f1; ls /data"'
# During a login: BOOKSAVER_ variables per process (Chromium, node, Xvfb, x11vnc, websockify: none)
ssh homeserver 'docker exec booksaver-login python -c "
import os
for pid in filter(str.isdigit, os.listdir(\"/proc\")):
    try:
        cmd = open(f\"/proc/{pid}/cmdline\", \"rb\").read().split(b\"\\0\")[0].decode()
        env = open(f\"/proc/{pid}/environ\", \"rb\").read().split(b\"\\0\")
    except OSError:
        continue
    print(os.path.basename(cmd)[:30], sum(e.startswith(b\"BOOKSAVER_\") for e in env))
" | sort | uniq -c'
```

Expected: `[]` mounts, `true`, `[ALL]`, `[no-new-privileges:true]`, limits set, only
`booksaver-login`. The only `BOOKSAVER_` variable in the container is the image's
`BOOKSAVER_CONFIG` path, held by `docker-init` and the worker; every browser and display process
shows `0`. `ls /data` is refused (root-owned empty `tmpfs`). After an attempt ends, `RestartCount` goes up by one.
`docker logs booksaver-login` shows only the worker's own lines; it never logs tokens.

**Stuck login worker alert (ADR-071).** After each login attempt the daemon waits up to 90 s for
the worker to come back as a new process. If it does not, the daemon logs `Login worker did not
recycle after an attempt` and the owner gets a Telegram message (at most one per 30 minutes).
New logins fail until the worker restarts. Check and restart:

```bash
ssh homeserver 'docker exec booksaver python -c "import urllib.request; print(urllib.request.urlopen(\"http://booksaver-login:7000/health\", timeout=5).read())"'
ssh homeserver 'cd /opt/srv/booksaver && docker compose restart booksaver-login'
```

`/health` answers `{"boot": "<random>", "busy": false}` when the worker is idle. No answer, or
`busy: true` with no login running, means it is stuck or frozen. Frozen can mean code in the
login browser stopped it on purpose; save `docker logs booksaver-login` before restarting.

What Booking.com looks like from here (2026-11-30): the account page answers a cookie-less
request with a plain redirect to sign-in and no bot challenge, where the VPS gets a challenge;
`cars.booking.com` answers 200, where the VPS gets a CAPTCHA.

### Nightly copy

`~/booksaver-backups/data-<UTC time>.tar`, one a night at 04:15 local time, newest 14 kept, made
by `/opt/srv/booksaver/nightly-copy.sh` (from `deploy/home-server/`) through the LaunchAgent
`sh.booksaver.nightly-copy`. Log: `~/booksaver-backups/nightly-copy.log`. The copies are outside
the Colima VM, so they survive `docker compose down -v` and a broken VM disk, not the laptop.

Install or update:

```bash
cp deploy/home-server/{nightly-copy.sh,export_data.py} /opt/srv/booksaver/   # from the admin Mac: scp
cp deploy/home-server/sh.booksaver.nightly-copy.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/sh.booksaver.nightly-copy.plist
launchctl kickstart gui/$(id -u)/sh.booksaver.nightly-copy                   # one copy now
```

Restore one (this replaces production's data, so stop and think first):

```bash
cd /opt/srv/booksaver && docker compose down -v
docker compose run --rm --no-deps -T --entrypoint tar booksaver -C /data -xf - < ~/booksaver-backups/data-<time>.tar
docker compose up -d
```

### Liveness alert

healthchecks.io (free plan, the owner's account) holds one check, period 5 minutes, grace 10
minutes, with its Telegram integration: its own bot messages the owner when pings stop or a
failure ping arrives, and again on recovery. The server pings it with
`/opt/srv/booksaver/liveness-ping.sh` through the LaunchAgent `sh.booksaver.liveness-ping` every
five minutes: healthy container → ping, `starting` → nothing, anything else → `/fail`. Log:
`~/booksaver-backups/liveness-ping.log`. The ping URL is in `~/.config/booksaver/healthchecks-url`
(mode 600); anyone holding it can fake pings, so it stays out of the repository.

Install or update:

```bash
scp deploy/home-server/liveness-ping.sh homeserver:/opt/srv/booksaver/
scp deploy/home-server/sh.booksaver.liveness-ping.plist homeserver:Library/LaunchAgents/
ssh homeserver 'launchctl bootout gui/$(id -u)/sh.booksaver.liveness-ping 2>/dev/null; \
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/sh.booksaver.liveness-ping.plist'
```

It watches the server and BookSaver's heartbeat, not the public login door.

## 3. Updates

| What | How | Restart needed |
|---|---|---|
| Host: macOS, Tailscale, Colima, Caddy | [home-server section 6](https://github.com/romkagribok/home-server/blob/main/docs/runbook.md#6-updates) | See there |
| BookSaver image | Build and deploy as in section 2 | BookSaver containers |

## 4. Read-back

Host: run `scripts/check.sh homeserver` from a home-server checkout. BookSaver: the isolation
checks in section 2 (isolated login browser), then from the admin Mac:

```bash
ssh homeserver 'docker ps --format "{{.Names}} {{.Status}} {{.Ports}}"'   # booksaver (healthy), booksaver-login, no ports on either
ssh homeserver 'launchctl list | grep sh.booksaver'                 # liveness-ping and nightly-copy loaded
```

Last full host read-back: **2026-12-08** with `scripts/check.sh`, all checks `ok`.

## 5. Open items

- Done: lid-closed soak read at 2026-12-03T23:48:30Z after 4 days up with no sleep event; the owner accepted
  4 of 7 days.
- Done: VPS deleted by the owner on 2026-12-01 (UTC; owner, "vps is deleted").
- Pending: the power-return test (shut down, unplug, plug back in with the lid closed) and the
  "Allow accessories to connect" setting; both are listed in the home-server runbook.
