---
stage: test
bolt: 116-home-server-host
created: 2026-12-03T23:48:30Z
---

## Test Walkthrough: home-server-host

### Summary

Acceptance was shown by read-backs on the host rather than automated tests. All stories pass except
two criteria descoped in writing, and the seven-day soak was accepted at 4 days by the owner.

### Results

- [x] Clean restart: back in 84 s with nobody at the machine (2026-11-29)
- [x] Unclean restart: containers up within 3 minutes; Colima not broken (2026-11-29)
- [x] Power return: done by the owner 2026-11-30; no boot since 2026-11-29 17:40 local
- [x] Off-network SSH and Screen Sharing over the tailnet (owner, 2026-11-29)
- [x] Password-only SSH refused with `Permission denied (publickey)` (2026-12-03T23:48:30Z)
- [x] Runbook section 7 read back in full (2026-12-03T23:48:30Z); all values as listed, with the notes below
- [x] Soak: 4 days 1 hour up, no sleep event in `pmset -g log` (2026-12-03T23:48:30Z); owner accepted 4 of 7 days
- [ ] USB keyboard at the lock screen: descoped (never confirmed)
- [ ] Router isolation of the wired server: descoped (not set up)

### Notes from the 2026-12-03 read-back

- `brew services list` run as the user shows tailscale `none`; it is a root service, and `tailscale status` shows the node up.
- `limactl` listens on `*:53` (Colima's DNS). It is reachable from the home network, not from the internet (carrier-grade NAT, no forwards).
