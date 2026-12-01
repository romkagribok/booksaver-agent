---
intent: 042-home-server-migration
phase: construction
status: construction
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T21:58:49Z"
---

# Requirements: Move BookSaver production to the owner's home server

## Intent Overview

BookSaver runs on a rented x86 VPS (2 vCPU, 4 GB). The owner wants it on a server at home built
from an unused MacBook. Owner, 2026-11-10: "the next big thing with Booksaver would be to move it
from vps to my home server which I intend to make from an old MacBook ... We need to make it work
when it's lid is closed and so that the incoming connections from outside come in to my house in a
safe way." Two reasons were given: the car-rental spike (issue #1) found `cars.booking.com`
CAPTCHA-walled from the VPS address ("it gets dropped from the vps"), and "i intend to use it for
more than just booksaver so this is a big project".

The machine is an Apple M2 MacBook, 8 GB RAM, 228 GB disk, battery at 91% capacity, running macOS
27.2.1 (read from the host on 2026-11-29). Owner, 2026-11-18: "Mac is not intel so we can only do
macOS". Containers therefore run in a Linux VM and the image must be built for ARM64.

**Amendment, 2026-11-29 (container runtime).** The first version of this intent named Docker
Desktop. Before it was installed the owner chose Colima: "we decided to go with colima instead of
docker desktop to stay in the cli realm and i think it would be cleaner". Colima is installed and
updated with Homebrew, has no graphical first run and no dialogs, and is configured by one file.
FR-3, the constraints and the assumptions below now name Colima. Automatic login stays: Colima's
Homebrew service starts at login.

This intent delivers a hardened host, private admin access, one public entry for the login page,
BookSaver qualified on ARM64, backups, a liveness alert, and a staged cutover with the VPS kept as
rollback. Car-rental checks themselves are a separate intent.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| BookSaver production runs at home | Scheduled checks, alerts and `/connect` logins work from the home server for 14 days with the VPS stopped | Must |
| Nothing at home is reachable from the internet except the login page | An outside port scan of the home address finds no open port; the router has no port forward | Must |
| The server recovers without anyone touching it | After a restart, BookSaver is healthy again within 10 minutes with the lid closed | Must |
| The host can take further services | A second service is one directory, one Compose file and a few Caddy lines | Should |
| A home egress address for the car-rental work | Recorded result of the issue #1 probe run from the home server | Should |

---

## Functional Requirements

### FR-1: Host baseline
- **Description**: The MacBook runs with the lid closed, never sleeps, restarts into a logged-in
  session by itself, locks its screen immediately, accepts SSH with keys only, and accepts a USB
  keyboard while locked. FileVault is off (see Constraints).
- **Acceptance Criteria**: `pmset -g` shows `SleepDisabled 1`; seven days lid-closed with no sleep
  event in `pmset -g log`; after `shutdown -r` the host answers SSH and shows a console session
  within 5 minutes; an SSH attempt with password authentication is refused with
  `Permission denied (publickey)`; a keyboard plugged in at the lock screen types.
- **Priority**: Must
- **Related Stories**: US-271

### FR-2: Private admin access
- **Description**: SSH and Screen Sharing are reachable from the owner's own devices anywhere
  through Tailscale, running as a system daemon that starts before login. The router forwards no
  port and UPnP is off. If the router can isolate one wired device from the rest of the home
  network, the server is placed there.
- **Acceptance Criteria**: From a device off the home network, `ssh` to the server's tailnet name
  succeeds and Screen Sharing connects; after a host restart both work without a login at the
  machine; a port scan of the home public address from outside reports no open TCP port; the
  router's port-forward list is empty and UPnP is off (recorded with the date read).
- **Priority**: Must (network isolation: Should)
- **Related Stories**: US-272

### FR-3: Containers start unattended
- **Description**: Colima starts at login as a Homebrew service without a prompt, its VM is
  capped so macOS keeps at least 3 GB, the VM sees only the services directory on the host, and
  containers with a restart policy come back after a host restart.
- **Acceptance Criteria**: After `shutdown -r`, with nobody touching the machine, a test container
  with `restart: unless-stopped` reports healthy within 10 minutes; `colima list` shows a memory limit
  of at most 5 GB; the VM's only host mount is the services directory, read-only.
- **Priority**: Must
- **Related Stories**: US-273

### FR-4: One layout for every service
- **Description**: Each service is one Compose project in its own directory with its own volume,
  secrets file and backup entry. Published ports bind to `127.0.0.1` only. Caddy is the single
  HTTP front door. A service is reachable only over Tailscale unless it is deliberately made
  public.
- **Acceptance Criteria**: `docker ps` shows no port bound to `0.0.0.0` or `::`; the runbook
  states the directory layout and the steps to add a service; BookSaver follows it.
- **Priority**: Must
- **Related Stories**: US-273

### FR-5: BookSaver qualified on ARM64
- **Description**: The BookSaver image is built natively for `linux/arm64` on the home server and
  qualified there. No x86 emulation.
- **Acceptance Criteria**: `docker image inspect` reports `arm64`; the test suite passes inside
  the image; Chromium starts under the container's memory limits; on a copy of production data
  with notifications off, a signed-in mobile-web check of one of the owner's bookings from the
  home address verifies a price.
- **Priority**: Must
- **Related Stories**: US-274, US-280

### FR-6: Public login page without an open port
- **Description**: The `/connect` login page and its `/websockify` stream are served over public
  HTTPS through Tailscale Funnel to Caddy to BookSaver. TLS ends on the home server. `public_url`
  and `BOOKSAVER_AUTH_DOMAIN` name the new address. Caddy access logging stays off.
- **Acceptance Criteria**: From a phone on mobile data the owner completes a `/connect` login,
  including the streamed browser; the outside port scan of FR-2 is unchanged; the Caddy
  configuration has no access log; a login link sent by the bot carries the new address.
- **Priority**: Must
- **Related Stories**: US-275, US-281

### FR-7: Nightly copy on the server's own disk
- **Description**: Every night a copy of the whole `/data` volume is written to the host's own
  disk, outside the Colima VM: the SQLite database through the backup API, and every other file
  including the encrypted session files. Fourteen copies are kept. Amended 2026-11-30 by the
  owner: no off-site copy and no encryption service. Bookings come back from Booking.com and a
  lost session means the user connects again; the realistic risks are a mistaken command, a bad
  update or a corrupted VM disk, which a copy outside the VM covers. A dead or stolen laptop
  loses the user list, invite codes, check history and consent records; the owner accepts that.
- **Acceptance Criteria**: A copy exists after the first night and is at most 26 hours old
  afterwards; one copy extracted into a scratch volume opens with `integrity_check` `ok` and the
  same counts of users and bookings as production at that time; copies are mode 600 in a mode 700
  directory; no more than 14 are kept.
- **Priority**: Must
- **Related Stories**: US-276

### FR-8: The owner is told when the server goes dark
- **Description**: Every five minutes the home server pings a healthchecks.io check while the
  BookSaver container reports healthy, and sends a failure ping when it reports unhealthy or is
  missing. healthchecks.io alerts the owner through its own Telegram bot when pings stop beyond
  the grace time or a failure ping arrives, and again when they resume. Amended twice on
  2026-11-30 by the owner: first a GitHub Actions workflow through the BookSaver bot, then, after
  GitHub ran its five-minute schedule once in 12 hours, healthchecks.io (free plan) with its own
  bot; the owner accepts that the alert does not come from BookSaver's bot.
- **Acceptance Criteria**: Pings arrive every five minutes; stopping the BookSaver container
  produces a Telegram alert from healthchecks.io; starting it again produces the recovery message;
  the GitHub workflow and its two repository secrets are gone.
- **Known limit**: the container's health check reads BookSaver's heartbeat, so a stuck daemon is
  caught; the public login door (Funnel and Caddy's public site) is not watched, because it cannot
  be reached from outside the tailnet from the server itself. The ping URL is the only credential
  on healthchecks.io; no BookSaver data or bot token goes there.
- **Priority**: Must
- **Related Stories**: US-277, US-282

### FR-9: Rehearsal on a copy of production
- **Description**: Before cutover, BookSaver runs at home on a copy of the production `/data`
  volume (database and encrypted session files) with the same `BOOKSAVER_SECRET_KEY`, with the
  Telegram poller and all notifications off, while the VPS stays in production.
- **Acceptance Criteria**: At no time do two daemons poll the same bot token; a signed-in check
  from the home address ends in a verified price or a recorded reason.
- **Amended 2026-11-30**: the rehearsal is what bolt 117 ran (the owner's booking, the same
  verdict as production, production's session unaffected). Checks of other users' sessions from
  home before cutover are dropped: the check tool refuses other users' bookings, and the owner
  chose to move today. Their sessions are tested by their first scheduled check at home, and
  FR-10 compares each user's session status before and after.
- **Priority**: Must
- **Related Stories**: US-278

### FR-10: Cutover with the VPS as rollback
- **Description**: The VPS daemon is stopped, a final copy of the whole `/data` volume is taken
  into an empty volume at home, the home daemon starts, and production is read back. The VPS
  container stays stopped with its volume intact for 14 days. Rolling back is: stop the home
  daemon, start the VPS container on its untouched data (anything recorded at home after the
  cutover is lost).
- **Acceptance Criteria**: The release record shows the VPS container stopped before the home
  container started; the read-back shows a completed scheduled slot, a delivered message and a
  `/connect` login at home, and each user's session status after their first check at home is
  recorded against their status on the VPS before the stop; the owner's decision on the VPS is
  recorded. Amended 2026-11-30 by the owner: the VPS is cancelled on the day of the cutover instead
  of after 14 days, giving up the rollback once its read-back passed.
- **Priority**: Must
- **Related Stories**: US-279

### FR-11: Home-server runbook
- **Description**: `memory-bank/operations/home-server-runbook.md` records how the host was
  built and how to rebuild it on other hardware, how to add a service, how to release, back up,
  restore and roll back. It replaces the VPS runbook for production once cutover is complete.
- **Acceptance Criteria**: Every setting made on the host in this intent appears in the runbook
  with the command that reads it back; the release procedure in it was used for the cutover
  release.
- **Priority**: Must
- **Related Stories**: US-271 (started), extended by each later story

---

## Non-Functional Requirements

### Security
| Requirement | Standard | Notes |
|-------------|----------|-------|
| No inbound path except Funnel and the tailnet | FR-2, FR-6 | No router port forward, no UPnP, no dynamic DNS |
| Login traffic is not readable by a third party | TLS ends on the home server | Rules out a proxy that decrypts at its edge for `/connect` |
| Secrets stay out of git and out of logs | AGENTS.md | `.env` mode 600; Caddy access log off |
| Backups leave the house only encrypted | Amends VPS runbook section 7 | That section says not to copy backups to a third-party host; an encrypted copy is the exception |
| Per-user data boundary | AGENTS.md | Unchanged by the move |

### Reliability
| Requirement | Metric | Target |
|-------------|--------|--------|
| Unattended recovery | Time from restart to healthy BookSaver | 10 minutes or less |
| Power cut | Behaviour on mains loss | Runs on battery; if it empties, starts again when power returns, or the owner is alerted by FR-8 |
| One Telegram poller | Daemons polling the bot token at once | Never more than one |
| Outage visibility | Time to alert | 30 minutes or less |

### Capacity
| Requirement | Metric | Target |
|-------------|--------|--------|
| Memory | Docker VM limit on an 8 GB host | 5 GB or less; BookSaver keeps its 2 GB limit |
| Disk | Images, volumes and local backups | Under half of the 228 GB disk |

---

## Constraints

### Technical Constraints

**Project-wide standards**: loaded from the memory-bank standards folder by Construction.

**Intent-specific constraints**:
- macOS on Apple Silicon. Containers run in Colima's Linux VM (Apple's virtualization framework),
  which its Homebrew service starts only after a user logs in, so automatic login is required and FileVault must stay off. The disk is still
  hardware-encrypted, but a thief who boots the machine is stopped only by the screen lock.
- The built-in keyboard is broken; Screen Sharing and an external keyboard are the consoles.
- ADR-021 stays: one coordinator, one browser at a time.
- Telegram allows one poller per bot token.
- A CAPTCHA or bot wall is never solved or bypassed. If the home address is challenged, the check
  fails closed as it does today.

### Business Constraints
- Owner's standing waiver for human checkpoints (CLAUDE.local.md point 4).
- The owner is learning home networking through this work; each host step is explained as it is
  made and recorded in the runbook.
- No new recurring cost is assumed. Any paid service (backup storage, a domain, a relay) is the
  owner's decision.

---

## Assumptions

| Assumption | Risk if Invalid | Mitigation |
|------------|-----------------|------------|
| Booking.com accepts automated hotel checks from the home address as it does from the VPS | Checks hit a bot wall; the household's own Booking.com browsing may be challenged too | FR-9 rehearsal before cutover; the VPS stays as rollback |
| Saved sessions survive the change of address | Every user, including user 4, must log in again | FR-9 records each user's session status; the owner warns users before cutover |
| The home address unblocks `cars.booking.com` for automation | The move does not help issue #1 | The issue #1 probe is rerun from the home server in unit 002; the move still stands on the owner's other reasons |
| Tailscale Funnel works from the macOS system daemon and carries the WebSocket stream | No public login page | Fallbacks in order: the smallest VPS as an encrypted TCP relay; a tunnel that decrypts at its edge only with the owner's explicit acceptance |
| Colima comes back by itself after a restart, including an unclean one | Containers do not start; Colima's FAQ says a macOS restart can leave it in a "Broken" state that needs `colima stop --force` | Tested in FR-3 with a clean and an unclean restart before anything depends on it; the fix goes in the runbook and FR-8 detects it; Docker Desktop is the fallback |
| A laptop battery covers short power cuts | Outage until power returns | FR-8 alert; start-on-power behaviour is tested and recorded |
| Home internet is reliable enough | Missed scheduled checks | Checks are spread through the day; FR-8 shows outages; accepted by the owner |

---

## Open Questions

| Question | Owner | Due Date | Resolution |
|----------|-------|----------|------------|
| Where do encrypted backups go? | Owner | Before bolt 118 | 2026-11-30: nightly copy on the server's own disk, no off-site copy (FR-7) |
| Which outside monitor sends the liveness alert, and to what channel? | Owner | Before bolt 118 | 2026-11-30: a scheduled GitHub Actions workflow, through the BookSaver bot to the owner; not the VPS (FR-8) |
| Can the router isolate the server from the home network? | Owner | During bolt 116 | Pending |
| Keep, shrink or cancel the VPS after the 14 days? | Owner | End of the rollback window | 2026-11-30: cancel it the same day, after the read-back passed |
| Does the home address pass `cars.booking.com` for automation? | Engineering | During bolt 117 | 2026-11-30: 200 and no challenge from home, CAPTCHA from the VPS; whether results load is for issue #1 |
| Does the machine start by itself when power returns after the battery empties with the lid closed? | Engineering | During bolt 116 | 2026-11-30: owner reports the power-return test done |
