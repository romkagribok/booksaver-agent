---
adr: 067
title: Isolated login browser container
status: accepted
date: "2026-12-02T03:15:01Z"
bolt: 121-isolated-login-browser
supersedes: "ADR-026 trust-boundary statement (the rest of ADR-026 stands)"
---

# ADR-067: Isolated login browser container

## Context

ADR-026 ran the `/connect` login Chromium on the trusted host, in the daemon's process tree, and
stated that a compromised host could observe credentials. In practice, the boundary was looser
than "the host":

- The login Chromium ran in the daemon's container and received a copy of the daemon's
  environment, so it held the Telegram bot token, the Fernet key and the SMTP password.
- Playwright launches Chromium with `--no-sandbox`, so one renderer bug was enough to read `/data`
  and those secrets.

Issue #6 asks for a stronger boundary. The owner asked for a minimal change (intent 043).

## Decision

1. The display stack and the login Chromium run in a second container, `booksaver-login`, from the
   same image (`booksaver login-worker`). It gets no secret, no config and no volume. The image's
   `VOLUME /data` is overlaid with an empty root-owned `tmpfs`, because otherwise Docker would add
   an anonymous writable volume that survives restarts. Its root filesystem is read-only, scratch
   space is `tmpfs`, every capability is
   dropped, `no-new-privileges` is set, and memory, CPU and process count are limited. It is on a
   private network, `booksaver-login`, with the daemon and nothing else.
2. The worker accepts one attempt per container life and exits when the attempt ends, a child
   process dies, or its watchdog passes: the 30-minute attempt ceiling (ATTEMPT_LIFETIME_CEILING, the bound for a deadline slid by viewer activity) plus 60 s. The daemon enforces the live deadline and ends the attempt earlier. `restart: always` gives the next attempt a
   clean container. The daemon has no Docker socket.
3. The daemon drives the remote Chromium with Playwright's remote protocol (`playwright run-server
   --unsafe --max-clients 1` in the worker, `chromium.connect` in the daemon). The daemon passes
   Chromium arguments, never an environment. Data reaches the daemon only as answers to its own
   requests. The worker strips `BOOKSAVER_*` from its children's environment as a second guard.
4. Caddy is unchanged. The daemon's port 6080 passes the viewer's bytes to the worker's
   websockify without reading them, and websockify still checks the attempt's token.
5. The ADR-035 baseline and candidate probes run in a headless Chromium inside the daemon.
   Cookies from the login container are untrusted input, and only the daemon's own probe can
   make them count.
6. `remote_auth.browser_worker_url` selects this mode. When it is set, there is no fallback to a
   local login browser. Without it, the in-process runner remains for development and tests.

## Consequences

- A renderer exploit in the login browser yields that one attempt's input, not BookSaver's secrets,
  data or other users' sessions, and it cannot get unverified cookies saved.
- Residual risks: an attacker who also takes over the worker process could keep the container
  alive across attempts; the login container can still reach the internet and the home LAN;
  the daemon parses Playwright protocol answers from a container that may be compromised; root on
  the host sees everything. Issue #6 keeps the outbound allowlist, Chromium's sandbox and forced
  recycling open.
- One more container, with a 1 GB limit, and one more headless Chromium in the daemon during an
  attempt.

## Alternatives considered

- **Docker socket in the daemon to start a container per attempt**: this gives the daemon root on
  the VM, a larger hole than the one being closed.
- **Login container on `edge`, or Caddy on the login network**: a compromised browser could reach
  Caddy's private sites.
- **CDP (`connect_over_cdp`)**: headed Chromium ignores `--remote-debugging-address`, so this
  needs an extra proxy. Playwright's own protocol worked for every feature the runner uses.
