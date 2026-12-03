---
id: 003-containers-start-unattended
unit: 001-home-server-host
intent: 042-home-server-migration
status: complete
priority: must
created: "2026-11-29T20:17:07Z"
assigned_bolt: 116-home-server-host
implemented: true
---

# Story: US-273 Containers start unattended behind one front door

## User Story

**As** the owner
**I want** Docker to start by itself and every service to follow one layout behind Caddy
**So that** adding the next service is routine and nothing is exposed by accident

## Acceptance Criteria

- [x] **Given** `shutdown -r` with the lid closed, **When** ten minutes have passed with nobody touching the machine, **Then** a test container with `restart: unless-stopped` is healthy. Containers up 84 s after the clean restart and within 3 minutes of the unclean one (2026-11-29).
- [x] **Given** `colima list` and Colima's config file, **When** they are read, **Then** the VM memory limit is 5 GB or less and the only host mount is the services directory, read-only. 4 GiB, one mount `/opt/srv` `writable: false`, read at 2026-12-03T23:48:30Z.
- [x] **Given** the running containers, **When** `docker ps` is read, **Then** no port is bound to `0.0.0.0` or `::`. Only caddy publishes, on 127.0.0.1:8080 and :8081, read at 2026-12-03T23:48:30Z.
- [x] **Given** the runbook, **When** a new service is added by following it, **Then** it needs one directory, one Compose file and one Caddy site block (shown with the test container). Shown with `/opt/srv/whoami` on 2026-11-29, removed 2026-11-30; BookSaver was added the same way (bolt 117).

## Technical Notes

Caddy runs as its own Compose project and listens on localhost only; what delivers traffic to it (the tailnet, Funnel) is separate from the apps. Runtime is Colima (amendment of 2026-11-29) with the `vz` VM type. Service root is `/opt/srv/<service>`: Colima mounts the whole home directory writable by default, so the mount list is replaced with `/opt/srv` read-only and the VM never sees the account's SSH keys or other files. Data lives in named volumes inside the VM.

## Dependencies

### Requires
- US-271, US-272

### Enables
- US-274, US-275, US-276

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Colima is left "Broken" by an unclean restart | `colima stop --force` then start; recorded in the runbook, and FR-8 covers detection |
| A Compose file publishes a port without an address | Caught by the `docker ps` check in the runbook |

## Out of Scope

- Orchestrators, a registry, more than one host.
