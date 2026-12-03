# Home Server Runbook

The owner's home server: how it was built, how to check it, how to add a service, and how to get
back in. Written during intent `042-home-server-migration`. BookSaver production still runs on the
VPS (`vps-deployment-runbook.md`) until that intent's cutover; BookSaver's own sections are added
here by bolts 117 to 119.

Status of each section is marked: **verified** (read back on the date given) or **pending**.

---

## 1. The machine

| | |
|---|---|
| Hardware | Apple M2 MacBook, 8 GB RAM, 228 GB disk; built-in keyboard broken |
| macOS | 27.2.1 |
| Name | `homeserver` (`homeserver.local` at home, `homeserver` on the tailnet) |
| Account | `rmarchuk` (admin), no Apple ID |
| Network | Wi-Fi behind an eero (192.168.4.1), which sits behind the provider's carrier-grade NAT |

The router has no public address (WAN address in 100.64.0.0/10), so nothing at the house can be
reached from the internet and port forwarding cannot work. Everything inbound arrives through
Tailscale, which only connects outwards. The router has no port forwards and UPnP is off (read by
the owner in the eero app, 2026-11-29).

## 2. Building it from scratch

Done with an external keyboard at the machine until step 5; after that, over SSH.

1. Erase All Content and Settings. In the setup assistant: one admin account, skip the Apple ID,
   Location Services off, FileVault off. Set the time zone by hand.
2. System Settings, General, Sharing: local hostname `homeserver`; Remote Login on and Screen
   Sharing on, both for the admin user only. Leave "dynamic global hostname" off.
3. System Settings, Privacy & Security: "Allow accessories to connect" set to Always, so a USB
   keyboard works at the lock screen. **Pending** confirmation on this machine.
4. Update macOS.
5. From the admin Mac: `ssh-copy-id homeserver.local`.
6. Never sleep, including with the lid closed:

   ```bash
   sudo pmset -a disablesleep 1 sleep 0 disksleep 0
   ```

7. SSH with keys only. Create `/etc/ssh/sshd_config.d/000-keys-only.conf` (the `000-` prefix sorts
   it before `100-macos.conf`; sshd keeps the first value it reads):

   ```text
   PasswordAuthentication no
   KbdInteractiveAuthentication no
   ```

   Check with `sudo sshd -t`. No restart is needed; macOS starts sshd per connection.
8. Automatic login and immediate screen lock. `sysadminctl -autologin set` fails with
   `SACSetAutoLoginPassword error:22` when run as plain root over SSH; it has to run inside the
   logged-in user's session:

   ```bash
   sudo launchctl asuser "$(id -u rmarchuk)" sysadminctl -autologin set -userName rmarchuk -password '<password>'
   sysadminctl -screenLock immediate -password '<password>'
   ```

9. Silence: `sudo nvram StartupMute=%01` and `osascript -e "set volume output muted true"`.

**Why FileVault is off.** The container runtime starts at login, so the machine must log in by
itself after a restart, and automatic login cannot be combined with FileVault. The disk is still
hardware-encrypted, but someone who steals the machine and boots it is stopped only by the screen
lock. Revisit if the runtime is ever moved to a boot-time service.

## 3. Getting in

| Way in | From | Notes |
|---|---|---|
| `ssh homeserver` | Any device on the tailnet, anywhere | Keys only |
| `ssh homeserver.local` | Home Wi-Fi | Keys only |
| Screen Sharing to `homeserver` | Tailnet or home Wi-Fi | Account password; needed for anything with a dialog |
| External keyboard and the lid | At the machine | Last resort |

Tailscale is the open-source daemon, not the Mac app, because only that variant runs before login
and only it supports Funnel on macOS:

```bash
brew install --formula tailscale
sudo brew services start tailscale     # /Library/LaunchDaemons/sh.brew.tailscale.plist
sudo tailscale up --operator=$USER --hostname=homeserver
```

Then, in the Tailscale admin console, Machines, `homeserver`: Disable key expiry. Without that the
node drops off the tailnet after 180 days and nobody is at the machine to log it in again.

This daemon does not change the Mac's DNS settings and does not update itself (see section 6).

**Locked out?** If the admin Mac's SSH key is lost: Screen Sharing over the tailnet, open
Terminal, add the new public key to `~/.ssh/authorized_keys`. If Tailscale is also down: the same
from home Wi-Fi with `homeserver.local`. If both fail: lid, external keyboard.

Every device on the tailnet can reach this server's SSH and Screen Sharing ports. Remove devices
that are no longer used from the admin console.

## 4. Containers

Colima provides the Linux VM; `docker` and `docker compose` are the clients.

```bash
brew install colima docker docker-compose
mkdir -p ~/.docker
printf '{\n  "cliPluginsExtraDirs": ["/opt/homebrew/lib/docker/cli-plugins"]\n}\n' > ~/.docker/config.json

sudo mkdir -p /opt/srv && sudo chown $USER /opt/srv
colima start --cpu 4 --memory 4 --disk 60 --vm-type vz --mount-type virtiofs --mount /opt/srv
colima stop
brew services start colima             # ~/Library/LaunchAgents/sh.brew.colima.plist, starts at login
```

- The flags are saved in `~/.colima/default/colima.yaml` and reused by the service.
- `--mount /opt/srv` replaces Colima's default, which shares the whole home directory writable
  with the VM. The VM sees only `/opt/srv`, read-only. Containers keep their data in named
  volumes, which live inside the VM.
- The VM type and the disk size cannot be reduced or changed later without `colima delete`, which
  keeps volumes only if run without `--data`.
- Published ports are carried out of the VM by an SSH forwarder; `lsof` on the host shows `ssh`
  as the listener.
- Restarts, **verified** 2026-11-29: after a clean restart and after a hard power-off, Colima and
  both containers were back within 90 seconds with nobody at the machine. Colima's FAQ says a
  macOS restart can leave it broken; if `colima status` ever says so: `colima stop --force`, then
  `brew services restart colima`.
- Homebrew's path must be in `~/.zshenv`, not only `~/.zprofile`, or one-command SSH
  (`ssh homeserver 'docker ps'`) cannot find `docker`, `colima` or `tailscale`:
  `echo 'eval "$(/opt/homebrew/bin/brew shellenv zsh)"' >> ~/.zshenv`.

## 5. One layout for every service

```text
/opt/srv/
  caddy/        compose.yml, Caddyfile
                sites/<service>.caddy     private door  (:80 in Caddy, 127.0.0.1:8080 on the host)
                public/<service>.caddy    public door   (:81 in Caddy, 127.0.0.1:8081 on the host)
  <service>/    compose.yml, .env (mode 600)
```

Rules:

1. One directory and one Compose project per service, with its own named volumes and its own
   `.env`.
2. A service publishes no ports. It joins the external Docker network `edge`, and Caddy reaches it
   by container name.
3. Caddy is the only container with published ports, both bound to loopback. Never publish a port
   without the `127.0.0.1:` prefix.
4. A service is private unless a file for it is deliberately placed in `public/`.

Two doors, because Tailscale Funnel publishes a whole port: pointing it at a single Caddy site
would make every service public.

| Door | Caddy site | Tailscale | Address | Who |
|---|---|---|---|---|
| Private | `:80`, imports `sites/*.caddy` | `tailscale serve --bg --https=8443 8080` | `https://homeserver.tail13d739.ts.net:8443` | Tailnet devices |
| Public | `:81`, imports `public/*.caddy` | `tailscale funnel --bg --https=443 8081` | `https://homeserver.tail13d739.ts.net` | The internet |

TLS ends in `tailscaled` on the host; the hop to Caddy is loopback. `tailscale funnel status`
shows both. **Verified** 2026-11-29 from the VPS (outside the tailnet): the public door answers
with a valid certificate and passes a WebSocket upgrade; port 8443 fails the TLS handshake.
Funnel is a beta feature with unpublished bandwidth limits, listens only on 443, 8443 and 10000,
and gives this one hostname.

`/opt/srv/caddy/Caddyfile`:

```text
{
	auto_https off
}
:80 {
	import sites/*.caddy
}
:81 {
	import public/*.caddy
}
```

No access log is configured, and BookSaver's login paths must never be logged.

Adding a private service:

```bash
mkdir /opt/srv/<service>                          # compose.yml with: networks: [edge], edge external
$EDITOR /opt/srv/caddy/sites/<service>.caddy      # e.g. handle_path /<service>/* { reverse_proxy <service>:<port> }
docker compose -f /opt/srv/<service>/compose.yml up -d
docker compose -f /opt/srv/caddy/compose.yml restart
```

## 5a. BookSaver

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

## 6. Updates

| What | How | Restart needed |
|---|---|---|
| macOS | Automatic (check, download, install are on) | Yes, by itself; services return through automatic login |
| Tailscale | `brew upgrade tailscale && sudo brew services restart tailscale` | No. Do it from home Wi-Fi or with Screen Sharing ready, since it drops the tailnet briefly |
| Colima, Docker clients | `brew upgrade colima docker docker-compose && brew services restart colima` | Containers restart |
| Container images | Per service, in its own section | Per service |

Nothing but macOS updates itself. Run `brew outdated` monthly.

## 7. Read-back

Run from the admin Mac. Each line is a setting made above and the value it should print.

```bash
ssh homeserver '
export PATH=/opt/homebrew/bin:$PATH
pmset -g | grep SleepDisabled                      # SleepDisabled 1
fdesetup status                                    # FileVault is Off.
sysadminctl -autologin status 2>&1                 # Automatic login user: rmarchuk
sysadminctl -screenLock status 2>&1                # screenLock delay is immediate
cat /etc/ssh/sshd_config.d/000-keys-only.conf      # both set to no
nvram StartupMute                                  # %01
tailscale status --self --peers=false              # homeserver, no "expired"
brew services list                                 # colima started (rmarchuk), tailscale (root)
colima list                                        # Running, 4 CPUs, 4GiB, 60GiB
grep -A2 "^mounts:" ~/.colima/default/colima.yaml  # /opt/srv, writable: false
docker ps --format "{{.Names}} {{.Ports}}"         # only caddy publishes, and only on 127.0.0.1
lsof -nP -iTCP -sTCP:LISTEN | grep -v 127.0.0.1    # nothing of ours on a non-loopback address except sshd, Screen Sharing, tailscaled
'
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password homeserver true   # Permission denied (publickey)
```

Last full read-back: **2026-12-03T23:48:30Z** (intent 048 close-out). All values as listed. `brew services list`
run without sudo shows tailscale `none` because it is a root service; `lsof` without sudo shows only
`limactl` on `*:53` (Colima's DNS, reachable from the home network only).

## 8. Open items

- Done: lid-closed soak read at 2026-12-03T23:48:30Z after 4 days up with no sleep event; the owner accepted
  4 of 7 days.
- Done: VPS deleted by the owner on 2026-12-01 (UTC; owner, "vps is deleted").
