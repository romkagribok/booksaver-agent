---
stage: plan
bolt: 116-home-server-host
created: "2026-11-29T20:35:43Z"
---

## Implementation Plan: home-server-host

### Objective

Finish the host (US-271), give the owner private access over Tailscale (US-272), and start
containers unattended behind Caddy under one layout (US-273). Most of this bolt is configuration
of the machine `homeserver`; the repository deliverable is the runbook.

### What was read on 2026-11-29 before planning

- Host: Apple M2, 8 GB, macOS 27.2.1, FileVault off, automatic macOS updates on, no Homebrew, no
  Xcode command line tools, no Docker. On Wi-Fi (`en0`, 192.168.4.20/22, gateway 192.168.4.1).
- Network: the second hop out is in 100.64.0.0/10, so the provider most likely uses carrier-grade
  NAT and the public address (208.38.x.x) is shared. The owner set the Wi-Fi up themselves; the
  address pattern is an eero's default. To be confirmed by the owner from the router's WAN address.
- Tailscale documentation (macOS variants, Funnel, Serve, key expiry, and the Tailscaled-on-macOS
  wiki): Funnel on macOS needs the open-source `tailscaled`; it is also the only variant that
  runs before login. It does not update itself and does not change the host's DNS settings.
  Homebrew has an Apple Silicon bottle (1.104.7 on 2026-11-29).
- The owner already has a Tailscale account, and the Tailscale app on their own Mac (stopped).

### Deliverables

US-271
- Owner sets "Allow accessories to connect: Always".
- Read back every setting made before inception (inception log table).
- Power-return test: shut down, unplug, plug in with the lid closed, and record whether it starts.
- Seven-day lid-closed soak, started 2026-11-29; read `pmset -g log` on or after 2026-12-06.

US-272
- Homebrew on the host (also the update path for `tailscaled`).
- `brew install --formula tailscale`, `sudo brew services start tailscale`, `sudo tailscale up`;
  the owner approves the device from the login link. Key expiry disabled for this node only.
- The owner's Mac joins the same tailnet; SSH and Screen Sharing tested by tailnet name with the
  Mac on a phone hotspot.
- Router read by the owner: port forwards, UPnP, WAN address.

US-273
- Colima (amendment of 2026-11-29, replacing Docker Desktop): `brew install colima docker
  docker-compose`; `colima start` with 4 CPUs, 4 GB, a 60 GB disk, VM type `vz` and the mount list
  replaced by `/opt/srv` read-only; `brew services start colima` for start at login.
- Layout: `/opt/srv/<service>/` with `compose.yml`, `.env` (mode 600) and named volumes.
- `/opt/srv/caddy`: one Caddy Compose project, published on `127.0.0.1` only, one site file per
  service. `/opt/srv/whoami`: a throwaway test service behind it, removed at the end of the bolt.
- Check on the host which address the published port listens on (`lsof`), since Colima forwards
  ports from its VM.
- Restart test with nobody touching the machine, clean and unclean (power button held).

FR-11
- `memory-bank/operations/home-server-runbook.md`: build from scratch, every setting with its
  read-back command, update routine (`brew upgrade` for tailscale, colima and docker; macOS), how to add
  a service, how to get back in when locked out.

### Dependencies

- The owner at the machine or on Screen Sharing for: the accessory setting, the Tailscale login,
  the power-return and unclean-restart tests, the router read.
- The host account password for each `sudo` step, asked for when needed and not stored.

### Technical Approach

One step at a time over SSH from the owner's Mac, each explained to the owner as it is made and
written into the runbook with its read-back. Nothing is opened on the router. The LAN is the
owner's own; Screen Sharing stays password-based on it and no host packet filter is added in this
bolt.

### Acceptance Criteria

- [ ] US-271: the five criteria of the story, with the soak read on or after 2026-12-06.
- [ ] US-272: SSH and Screen Sharing by tailnet name from off the home network; back on the
      tailnet after a restart with no login at the machine; router shows no port forward and UPnP
      off.
- [ ] US-272, changed: the outside port scan is replaced by confirming carrier-grade NAT (router
      WAN address differs from the public address). A scan of the public address would probe the
      provider's shared gateway, which is neither ours to scan nor evidence about this house. If
      the WAN address turns out to be public, the scan is run from the VPS as written.
- [ ] US-273: test container healthy within 10 minutes of a restart; VM memory at most 5 GB; the VM's only
      host mount is `/opt/srv`, read-only; no port bound to `0.0.0.0` or `::`; adding the test service took one directory, one Compose
      file and one site file.
- [ ] Runbook reads back every setting.

### Not in this bolt

- A host packet filter, a fixed LAN address, moving the server to an isolated network (revisit
  after Tailscale works; an eero guest network would isolate it from the home devices).
