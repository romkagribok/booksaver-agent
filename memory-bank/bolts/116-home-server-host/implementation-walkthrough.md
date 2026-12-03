---
stage: implement
bolt: 116-home-server-host
created: 2026-12-03T23:48:30Z
---

## Implementation Walkthrough: home-server-host

### Summary

The owner's MacBook was set up as an always-on host: no sleep, key-only SSH, Tailscale for admin
access, and Colima running containers that come back unattended. The work is host configuration,
not repository code; each step was read back and logged in the unit's construction log. Written
on 2026-12-03 by the intent 048 close-out from that log.

### Structure Overview

Host settings (power, SSH, auto-login, screen lock), Tailscale with Serve, Colima with a single
read-only mount of `/opt/srv`, and a shared Caddy that only publishes on loopback.

### Completed Work

- [x] Power and login: `SleepDisabled 1`, automatic login, immediate screen lock, startup mute
- [x] SSH: `/etc/ssh/sshd_config.d/000-keys-only.conf` turns off password and keyboard-interactive login
- [x] Tailscale: node `homeserver`, key expiry off, Serve for HTTPS on the tailnet
- [x] Colima: 4 CPU, 4 GiB, 60 GiB, `vz`, one mount `/opt/srv` read-only, started by `brew services`
- [x] `/opt/srv/caddy` on 127.0.0.1 only; test service `/opt/srv/whoami` added then removed
- [x] `memory-bank/operations/home-server-runbook.md` - every setting with its command and read-back

### Key Decisions

- **Carrier-grade NAT check instead of an outside port scan**: the public address is the provider's shared gateway
- **Owner types host-level commands**: sudo and system settings stayed with the owner
