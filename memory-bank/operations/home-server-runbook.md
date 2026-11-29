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
- If Colima does not come back after a hard power-off, `colima status` reports it as broken:
  `colima stop --force`, then `brew services restart colima`. **Pending**: the unclean-restart
  test.

## 5. One layout for every service

```text
/opt/srv/
  caddy/        compose.yml, Caddyfile, sites/<service>.caddy   (the only published port)
  <service>/    compose.yml, .env (mode 600)
```

Rules:

1. One directory and one Compose project per service, with its own named volumes and its own
   `.env`.
2. A service publishes no ports. It joins the external Docker network `edge`, and Caddy reaches it
   by container name.
3. Caddy is the only container with a published port, and it is bound to loopback:
   `127.0.0.1:8080:80`. Never publish a port without the `127.0.0.1:` prefix.
4. A service is private (reachable only over the tailnet) unless it is deliberately made public.
   Publishing to the tailnet and to the internet is added by bolt 117. **Pending.**

Adding a service:

```bash
mkdir /opt/srv/<service>                          # compose.yml with: networks: [edge], edge external
$EDITOR /opt/srv/caddy/sites/<service>.caddy      # e.g. handle_path /<service>/* { reverse_proxy <service>:<port> }
docker compose -f /opt/srv/<service>/compose.yml up -d
docker compose -f /opt/srv/caddy/compose.yml restart
```

`/opt/srv/caddy/Caddyfile` is `auto_https off` and one `:80` site that imports `sites/*.caddy`.
No access log is configured, and BookSaver's login paths must never be logged.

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

Last full read-back: **pending** (end of bolt 116).

## 8. Open items

- Seven-day lid-closed soak started 2026-11-29; read `pmset -g log | grep -E "Entering Sleep"` on
  or after 2026-12-06.
- Clean and unclean restart tests with containers.
- Power-return test: shut down, unplug, plug in with the lid closed; does it start?
- Backups and the liveness alert (bolt 118); BookSaver itself (bolts 117 and 119).
