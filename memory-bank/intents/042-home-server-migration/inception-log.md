---
intent: 042-home-server-migration
created: "2026-11-29T20:17:07Z"
completed: "2026-11-29T20:17:07Z"
status: complete
---

# Inception Log: home-server-migration

## Overview

**Intent**: Move BookSaver production from the VPS to the owner's home server (an Apple M2
MacBook), with private admin access, one public entry for the login page, backups, a liveness
alert and a staged cutover.
**Type**: brown-field (infrastructure)
**Created**: 2026-11-29

## Artifacts Created

| Artifact | Status | File |
|----------|--------|------|
| Requirements | ✅ | requirements.md |
| System Context | ✅ | system-context.md |
| Units | ✅ | units.md, units/*/unit-brief.md |
| Stories | ✅ | units/*/stories/*.md |
| Bolt Plan | ✅ | memory-bank/bolts/116 to 119 |

## Summary

| Metric | Count |
|--------|-------|
| Functional Requirements | 11 |
| Units | 4 |
| Stories | 12 |
| Bolts Planned | 4 |

## Host work done before this intent was written

These are settings on the host, not repository changes. They were made on 2026-11-29 while the
owner was setting the machine up, before these documents existed, and are recorded here so the
runbook (FR-11) can account for them. Bolt 116 verifies each one again and writes it into the
runbook.

| Setting | How | Read back |
|---------|-----|-----------|
| macOS erased, account `rmarchuk`, no Apple ID, Location Services off, FileVault off | Owner, setup assistant | `fdesetup status`: Off |
| Hostname `homeserver`; Remote Login and Screen Sharing on | Owner, System Settings | SSH and port 5900 answer |
| Never sleep, lid closed | `sudo pmset -a disablesleep 1 sleep 0 disksleep 0` | `SleepDisabled 1`; survived the upgrade to macOS 27.2.1 |
| This Mac's SSH key installed | `ssh-copy-id` | Key login works |
| SSH keys only | `/etc/ssh/sshd_config.d/000-keys-only.conf` | Password attempt: `Permission denied (publickey)` |
| Automatic login, immediate screen lock | `sysadminctl -autologin set` (run inside the user's session), `sysadminctl -screenLock immediate` | Restarted with the lid closed: console session present 15 seconds after boot |

## Decision Log

| Date | Decision | Rationale | Approved |
|------|----------|-----------|----------|
| 2026-11-10 | Move BookSaver to a home server built from the owner's MacBook; design it for more than BookSaver | The VPS address is CAPTCHA-walled on `cars.booking.com`; the owner wants a general home server | Owner: "the next big thing with Booksaver would be to move it from vps to my home server" |
| 2026-11-18 | macOS stays on the machine | Apple Silicon | Owner: "Mac is not intel so we can only do macOS" |
| 2026-11-29 | Tailscale for admin access, Caddy as the single front door | No open port at the house | Owner: "the setup with tailscale and caddy seems reasonable" |
| 2026-11-29 | Docker Desktop as the container runtime | The owner already uses it | Owner: "i do it all the time, docker desktop etc." |
| 2026-11-29 | Colima replaces Docker Desktop as the container runtime, before anything was installed | Command line only: installed and updated with Homebrew, no graphical first run, one config file | Owner: "we decided to go with colima instead of docker desktop to stay in the cli realm and i think it would be cleaner" |
| 2026-11-29 | Services live in `/opt/srv/<service>`; Colima mounts only that directory, read-only | Colima's default mounts the home directory writable into the VM | Engineering |
| 2026-11-29 | Requirements amended through the inception agent; clarifying questions and review checkpoints skipped | Standing waiver, CLAUDE.local.md point 4 | Owner standing waiver |
| 2026-11-29 | FileVault off, automatic login on | The container runtime needs a logged-in session; a locked disk would stop every unattended restart | Owner declined FileVault at setup after the trade-off was explained |
| 2026-11-29 | Tailscale Funnel for the login page, not a proxy that decrypts at its edge | The streamed login carries what users type; TLS should end on the home server | Engineering; fallbacks listed in the requirements |
| 2026-11-29 | Car-rental checks are not in this intent | Issue #1 is its own feature; this intent only provides the home egress and reruns the probe | Engineering |
| 2026-11-29 | No fixed LAN address on the router | The `.local` name and the tailnet name already find the server | Engineering |
| 2026-11-29 | Four units, one simple bolt each | Host, application, safety nets and cutover can each be verified on their own | Engineering |
| 2026-11-29 | Backups, the rehearsal copy and the cutover copy are the whole `/data` volume, not only the database | Encrypted sessions are files in `/data/booking_sessions/`, outside SQLite; without them every user's session reads as missing | Engineering, from the Codex review of PR #129 |
| 2026-11-30 | US-280 added to unit 002 and bolt 117: accept the sign-out redirect without a `content-type` header | The rehearsal showed the home address gets a plain 302 from `nginx` with no `content-type`, where the classifiers demand `text/html`; without it no session can be verified at home. US-274 excludes changes to check behaviour, so this is its own story | Engineering, under the standing waiver |
| 2026-11-30 | Backups: a nightly copy on the server's own disk; no off-site copy, no encryption service | Owner: bookings re-sync from Booking.com and a lost session means reconnecting; the Mac sits at the desk. Engineering added the copy outside the VM against a mistaken command or a corrupted VM disk, and the owner agreed | Owner |
| 2026-11-30 | Liveness alert through the BookSaver bot from a scheduled GitHub Actions workflow, not from the VPS | Owner will cancel the VPS soon; the repository is public, so scheduled workflows cost nothing | Owner |
| 2026-11-30 | Cut over today; the rehearsal is what bolt 117 ran; other users' sessions are tested after cutover; rollback is starting the stopped VPS container | Owner: "I would like to have this milestone today"; the VPS stays intact for 14 days, so going back takes minutes | Owner |
| 2026-11-30 | US-281 added to unit 002 and bolt 117: the login page reconnects after an app switch | Found by the owner during the cutover read-back; the viewer ignored drops that noVNC reports as clean | Engineering, under the standing waiver |
| 2026-11-30 | Liveness moves to healthchecks.io with its own Telegram bot; the GitHub workflow and its secrets are removed (US-282, bolt 120) | GitHub ran the five-minute schedule once in 12 hours. Owner: "If GitHub actions only runs this if not busy that's stupid and we should get rid of it. Health checks io sounds good if it's free and I'm fine with their own [bot]" | Owner |
| 2026-11-30 | The VPS is cancelled today instead of after 14 days | Owner: "I can do it after work today"; the first scheduled checks at home had passed for every user | Owner |
| 2026-11-29 | Clarifying questions and review checkpoints skipped | Standing waiver, CLAUDE.local.md point 4; the open questions that remain are listed in the requirements with the bolt that needs each answer | Owner standing waiver |

## Scope Changes

| Date | Change | Reason | Impact |
|------|--------|--------|--------|
| 2026-11-29 | A Linux install on the MacBook was dropped | Apple Silicon | Containers run in a Linux VM; the image is rebuilt for ARM64 (FR-5) |
| 2026-11-29 | Docker Desktop replaced by Colima | Owner's choice before installation | FR-3, constraints, assumptions, US-273 and bolt 116's plan reworded; no unit, story or bolt added or removed |
| 2026-11-30 | One story added (US-280), code change in the session classifiers | Found by the rehearsal on the home address | Bolt 117 grows by one story; no unit or bolt added |
| 2026-11-30 | FR-7 narrowed to a copy on the server's disk; FR-8 monitor chosen; FR-9 narrowed to the owner's booking; FR-10 rollback without restore | Owner decisions before cutover | US-276 to US-279 reworded; bolts 118 and 119 planned on them; no unit, story or bolt added |
| 2026-11-30 | FR-8 monitor replaced; FR-10 rollback window dropped | GitHub's schedule unreliable; owner's choice | One story and one bolt added (US-282, bolt 120) |

## Ready for Construction

- [x] All requirements documented
- [x] System context defined
- [x] Units decomposed
- [x] Stories created for all units
- [x] Bolts planned
- [x] Human review: skipped under the standing waiver

## Next Steps

1. `/specsmd-construction-agent --unit="001-home-server-host" --bolt-id="116-home-server-host"`
