---
intent: 043-isolated-login-browser
phase: inception
status: draft
created: "2026-12-02T02:44:31Z"
updated: "2026-12-02T02:44:31Z"
---

# Run the login browser in its own container - System Context

## System Overview

The `/connect` flow (ADR-026, ADR-035, ADR-053) gives a user a one-time link from the bot. The
gateway in the daemon checks Telegram's signature and streams a headed Chromium to the phone
through noVNC. When Booking.com's server confirms a signed-in session, the daemon saves the
cookies encrypted for that user. This intent moves the display stack and the login Chromium out
of the daemon's container into a second container that holds no secrets. The gateway, the
verification and the session storage stay in the daemon.

## Actors

- **User** (human): opens the `/connect` link on a phone and signs in to Booking.com.
- **Owner** (human): runs the home server and reads the isolation checks.
- **Attacker** (threat): see the threat model below.

## Context Diagram

Before:

```text
phone --HTTPS--> Funnel --> Caddy --+--> booksaver:8080  gateway (daemon)
                                    +--> booksaver:6080  websockify -> x11vnc -> Xvfb -> Chromium
                                         (one container: secrets in env, /data mounted)
```

After:

```text
phone --HTTPS--> Funnel --> Caddy --+--> booksaver:8080  gateway (daemon)
                                    +--> booksaver:6080  byte passthrough (daemon, unread)
                                                              |
                          network "booksaver-login" (daemon + login container only)
                                                              v
   booksaver (daemon)  --control: start / end------>  booksaver-login (worker)
   secrets, /data      --Playwright remote protocol->   websockify -> x11vnc -> Xvfb -> Chromium
   headless Chromium   <--cookies (as answers)-------   no secrets, no volume, read-only root
   decides success                                      one attempt, then exits and restarts
```

## Data Flows

| From | To | Data | Notes |
|------|----|------|-------|
| Daemon | Worker | Attempt websocket token, screen size, device kind | The token only opens this attempt's viewer stream, which runs in this container anyway |
| Daemon | Worker | Playwright commands (contexts, routes, navigation, window bounds, cookie reads) | The daemon is the only client |
| Worker | Daemon | Answers to those commands, including the cookie list | Treated as untrusted input |
| Phone | Worker | VNC input and output, through Caddy and the daemon's passthrough | Same data as today, now in the isolated container |
| Daemon | Booking.com | Session probe with candidate cookies, from the daemon's headless Chromium | The deciding check (FR-5) |

## Threat Model

### Protected assets

| Asset | Where it lives after this change |
|-------|----------------------------------|
| Telegram bot token, Fernet key, SMTP password, TypeSafe key | Daemon environment only |
| SQLite database, every user's encrypted session, `config.toml`, backups | Daemon `/data` volume and host only |
| One user's password and MFA input during their own attempt | Login container, for that attempt only |
| Other users' login attempts | Each in its own fresh container life |

### Attackers considered

| Attacker | Capability | Result after this change |
|----------|------------|--------------------------|
| Anyone on the internet | Reaches the public login page | Unchanged: needs a valid one-time link bound to their Telegram account (ADR-026) |
| A user, or a page loaded during sign-in, that exploits Chromium's renderer | Runs code as `booksaver` inside the login container | Sees that one attempt and nothing else: no secrets, no data, no other users' sessions. Cannot make the daemon save cookies the daemon's own probe did not accept. Loses its foothold when the container restarts after the attempt |
| The same attacker trying to stay for the next user | Keeps a process running | Ends with the worker's exit unless it also takes over the worker process; see residual risk 1 |
| The same attacker attacking the daemon | Sends crafted answers over the Playwright protocol or bytes over the passthrough | Exposure is the Playwright client's message handling and a byte copy; see residual risk 3 |

### Residual risks

1. **Worker takeover.** Chromium and the worker run as the same user in the container. An attacker
   who exploits the renderer and then takes over the worker process could stop it from exiting,
   and could watch later attempts until the container is restarted. Read-only root,
   `no-new-privileges` and the process limit make this harder but do not prevent it. Possible
   fixes are a separate user for the worker, or a host job that restarts the container after each
   attempt. Both are left for later.
2. **Outbound reach.** The login container can reach the internet and, through the Colima VM, the
   home LAN and the Mac. This is the same reach the daemon container has today. An outbound
   allowlist is a non-goal here.
3. **Daemon parsing untrusted protocol messages.** The Playwright client in the daemon parses
   JSON answers from a container that may be compromised. That surface is far smaller than a
   browser rendering pages in the daemon's container, which is the situation today.
4. **The host.** Root on the MacBook or in the Colima VM sees both containers. No container split
   changes that.

### Explicit non-goals

The non-goals table in `requirements.md`: outbound allowlist, Chromium's own sandbox, Google,
Apple and passkey sign-in, a compromised host, the scheduled-check browsers, and forced recycling
of a worker an attacker has taken over.
