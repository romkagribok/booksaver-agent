---
adr: 071
title: The login worker drops stalled requests, and a stuck worker alerts the owner
status: accepted
date: "2026-12-03T01:02:02Z"
bolt: 127-login-worker-liveness
---

# ADR-071: The login worker drops stalled requests, and a stuck worker alerts the owner

## Context

ADR-067 recycles the login container after every attempt, so whatever code a page managed to run
in it is wiped. An attacker who wants to watch the next user's login therefore has to keep the
worker from exiting. The 2026-12-02 analysis found two ways:

- **Jam**: the worker served one control request at a time with no read timeout. A connection
  from inside the container that sent half a request blocked its loop for ever, so it never
  checked its watchdog or received `/end`.
- **Freeze**: Chromium runs as the worker's user, so it can send the worker `SIGSTOP`.

Either one stops new logins; neither leaks the next user's credentials, because taking over the
display or Chromium of the next attempt needs `ptrace`, which `kernel.yama.ptrace_scope = 1`
blocks (read in production on 2026-12-02). Nobody would notice a stopped worker. Owner: "let's
do 1. and 3." (intent 047).

## Decision

1. Each control request has a 5-second socket timeout (`CONTROL_REQUEST_TIMEOUT`). A stalled
   connection is closed and the loop goes on checking the watchdog and `/end`.
2. The worker picks a random boot identifier when it starts. `GET /health` returns it and
   whether an attempt is running, and nothing else.
3. The daemon reads `/health` before each attempt. After it ends the attempt, a background
   thread waits up to 90 seconds for an answer with a different identifier (idle or not: the
   next login may already hold the restarted worker). If none comes, it
   logs a warning and sends the owner a Telegram message, at most one every 30 minutes, with the
   restart command. The user's result is never delayed.

## Consequences

- A single stalled connection costs at most 5 seconds. Many connections in a row can still delay
  `/end`, but the worker now reaches its watchdog (the attempt ceiling plus 60 s) and exits, and
  the owner is alerted after 90 seconds.
- A frozen worker is not prevented, only reported. The owner restarts the container
  (`docker compose restart booksaver-login`); the daemon has no Docker socket, by design.
- Running Chromium as a separate user, which would prevent the freeze, is left to the follow-up
  issue with the rest of issue #6's hardening (outbound allowlist, Chromium's sandbox, the
  scheduled-check browsers).
- `/health` is reachable only on the private `booksaver-login` network and reveals no secret.

## Alternatives considered

- **Restart the worker from the daemon**: needs the Docker socket in the daemon, which would turn
  any daemon bug into host control. Rejected.
- **A threaded control server**: removes serial blocking but needs a lock around the
  one-attempt rule and still fails under a process-count flood. The timeout plus watchdog plus
  alert is enough.
