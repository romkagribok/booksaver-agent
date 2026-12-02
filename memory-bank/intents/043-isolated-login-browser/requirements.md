---
intent: 043-isolated-login-browser
phase: inception
status: inception-complete
created: "2026-12-02T02:44:31Z"
updated: "2026-12-02T03:15:01Z"
---

# Requirements: Run the login browser in its own container

## Intent Overview

GitHub issue #6 asks for the `/connect` login browser to be isolated from BookSaver's secrets. The
move to the home server (intent 042) did not change this. Production still runs one container,
`booksaver`, and the browser that users type their Booking.com password into runs inside it,
next to:

- the Telegram bot token, the Fernet key, the SMTP password and the TypeSafe key, all held in the
  environment;
- the `/data` volume, with SQLite, every user's encrypted session and `config.toml`.

Two things found while reading the code make this worse than the issue describes:

1. `SystemRemoteBrowserRunner` launches the login Chromium with `env=dict(os.environ)`, so the
   browser process itself holds every secret
   (`src/booksaver/infrastructure/remote_auth/browser_runner.py`, `_run_browser`).
2. Playwright launches Chromium with `--no-sandbox` by default, and the image does not change
   that. A bug in Chromium's page renderer is therefore enough to run code as the `booksaver` user
   with read access to `/data` and to those secrets. The attacker does not need a separate
   sandbox escape.

Owner, 2026-12-02: "we can start working on this isue, it seems like a meaningfulk secuirty
measure. design a minimalistic change". This intent is the smallest change that takes the secrets
and data out of the login browser's reach. It deliberately leaves out several items the issue
lists; they are named under Non-goals.

## Business Goals

| Goal | Success Metric | Priority |
|------|----------------|----------|
| Someone who takes over the login browser finds nothing worth stealing | In production, the login container has no BookSaver secret in its environment or its browser's environment, and no `/data` | Must |
| One user's login cannot be watched during the next user's login | Each attempt gets a container started fresh after the previous attempt ended | Must |
| Logging in works as it does today | Owner completes `/connect` from an iPhone in Telegram, including paste and returning from another app | Must |

---

## Functional Requirements

### FR-1: The login browser runs in a container with nothing to steal
- **Description**: A second Compose service, `booksaver-login`, built from the same image, runs
  Xvfb, x11vnc, websockify and the login Chromium. It gets no `BOOKSAVER_*` variable, no `.env`,
  no `config.toml` and no volume, and it cannot open the daemon's SQLite file or session files.
- **Acceptance Criteria**: In production, `docker inspect booksaver-login` shows no mounts and no
  secret variable (the only `BOOKSAVER_` variable is the image's `BOOKSAVER_CONFIG` path);
  reading `/proc/<pid>/environ` for Chromium, the Playwright server and the display processes
  during a login shows no `BOOKSAVER_` variable at all; `/data` is an empty, root-owned `tmpfs`
  that the worker can neither read nor write.
- **Amendment, 2026-12-02 (construction)**: the first version said "no `BOOKSAVER_` variable" and
  "`/data` does not exist". The integration probe in bolt 121 showed that the image's
  `ENV BOOKSAVER_CONFIG` (a path, not a secret) cannot be unset per service, and that the
  image's `VOLUME /data` gives every container an anonymous writable volume that survives
  restarts. The worker strips every `BOOKSAVER_` variable from its child processes, and Compose
  overlays `/data` with a tiny root-owned `tmpfs`.
- **Priority**: Must

### FR-2: The login container is locked down
- **Description**: The container runs as the unprivileged `booksaver` user with a read-only root
  filesystem, a small `tmpfs` for scratch space, every Linux capability dropped,
  `no-new-privileges`, and limits on memory, CPU and process count. It joins only a private
  network, `booksaver-login`, which it shares with the daemon and nothing else. It is not on
  `edge`, so it cannot reach Caddy or other services on the home server through Docker.
- **Acceptance Criteria**: `docker inspect` shows `ReadonlyRootfs: true`, `CapDrop: [ALL]`,
  `no-new-privileges`, set `Memory`, `NanoCpus` and `PidsLimit`, and `booksaver-login` as its only
  network; `tests/unit/test_remote_auth_deployment.py` fails if the repository's
  `deploy/home-server/compose.yml` drops any of these settings.
- **Priority**: Must

### FR-3: Every attempt starts in a fresh container
- **Description**: The worker process in the container accepts exactly one login attempt per
  container life. When that attempt ends for any reason (success, cancel, timeout, failure or the
  daemon stopping) the worker stops its child processes and exits, and Compose
  (`restart: always`) starts a new container. Root is read-only and scratch space is `tmpfs`, so
  nothing written during one attempt survives into the next. If the daemon never ends the
  attempt, the worker exits on its own once the attempt's time limit plus a margin has passed.
- **Acceptance Criteria**: After a completed login and after a cancelled one, the container's
  `StartedAt` time is later than the end of the attempt and `RestartCount` has gone up by one; a
  second start request to the same container life is refused; with the daemon stopped mid-attempt,
  the container restarts within the session timeout plus the margin.
- **Priority**: Must

### FR-4: The daemon drives the remote browser and pulls only cookies
- **Description**: For each attempt the daemon asks the worker to start the display stack with
  that attempt's websocket token and screen size. It then connects to the remote Chromium over
  Playwright's own remote protocol and keeps every guard it has today: Booking.com-only
  navigation, cancelled downloads, kiosk and full-screen window, and the mobile and desktop
  profiles. The daemon does not pass its environment to the remote browser. Data moves from the
  login container to the daemon only as answers to the daemon's own requests. The login container
  never connects to the daemon. Caddy keeps sending `/websockify` to `booksaver:6080`, where the
  daemon passes the bytes through, unread, to the worker's websockify. That websockify still
  checks the attempt's token.
- **Acceptance Criteria**: A `/connect` login on the owner's phone shows the Booking.com sign-in
  page, accepts typing and paste, survives a switch to another app and back (ADR-053), and ends
  with the session saved; `deploy/home-server/booksaver.caddy` is unchanged; unit tests cover the
  start, connect and end sequence and the failure of each step against a fake worker.
- **Priority**: Must

### FR-5: Only the daemon's own browser decides that a login worked
- **Description**: The server-side session checks that decide success (ADR-035: the signed-out
  baseline, the candidate probe and the receipt) run in a headless Chromium inside the daemon. The
  remote login browser is not used for them. Cookies read from the login container are untrusted
  input. They pass through the existing `BookingServerSessionVerifier.snapshot` filtering and are
  saved only after the daemon's own probe answers `AUTHENTICATED` and the receipt and
  finalization checks pass, as today.
- **Acceptance Criteria**: A unit test where the remote browser returns cookies that the local
  probe reads as signed out saves nothing and keeps the attempt running; a test where the remote
  side returns non-Booking.com cookies saves nothing; in production a real login is verified and
  saved.
- **Priority**: Must

### FR-6: Fail closed
- **Description**: If the worker cannot be reached, refuses the start, or the remote connection
  drops, the attempt fails with the existing setup or browser failure message. When the worker is
  configured, the daemon never falls back to launching a login browser in its own container.
  Without the worker setting (local development and tests) today's in-process runner stays.
- **Acceptance Criteria**: Unit tests for an unreachable worker, a refused start and a dropped
  connection end the attempt as failed, with no local Chromium launched; production
  `config.toml` sets the worker address, recorded in the release record.
- **Priority**: Must

### FR-7: Threat model and decision record
- **Description**: The threat model in `system-context.md` (assets, attackers, what this protects,
  what remains, non-goals) is carried into an ADR that replaces the trust-boundary statement of
  ADR-026. The home-server runbook describes the second container and how to check its isolation.
  Issue #6 gets a comment that links the ADR and lists what stays open.
- **Acceptance Criteria**: The ADR is in `memory-bank/standards/decision-index.md`; the runbook has
  an isolation check section; the issue comment is posted after the release read-back.
- **Priority**: Must

---

## Non-Functional Requirements

### Security
| Requirement | Standard | Notes |
|-------------|----------|-------|
| No secret, database or session file in the login container | FR-1 | The viewer token for the current attempt is the only credential it ever receives |
| Login data reaches the daemon only by the daemon pulling it | FR-4 | No listener in the daemon accepts anything from the login container except the websocket passthrough, which it does not read |
| Success is decided outside the login container | FR-5 | A compromised login browser cannot make the daemon save cookies its own probe did not accept |
| No access log of capability URLs | Unchanged | Caddy access log stays off; the worker logs no tokens |

### Performance and capacity
| Requirement | Metric | Target |
|-------------|--------|--------|
| Login start time | From opening the link to the sign-in page, on the home server | At most 5 seconds slower than before the change, one measurement each, recorded in the release record |
| Memory | Login container limit | 1 GB; the daemon keeps 2 GB; the Colima VM stays at or below 5 GB (intent 042) |
| Concurrency | Login attempts at once | One, as today (fixed display and websocket port) |

### Reliability
| Requirement | Metric | Target |
|-------------|--------|--------|
| Recycle after an attempt | Time until the fresh container is ready | Under 30 seconds, so a user retrying at once is not refused |
| Scheduled checks | Effect of this change | None; checks keep their own browser in the daemon |

---

## Constraints

### Technical Constraints
- Same image for both services. The worker is a new `booksaver` subcommand, so the Playwright
  client and server versions always match.
- Python standard library for the worker's control endpoint and the websocket passthrough. No new
  dependency.
- The daemon gets no Docker socket. Recycling the container happens because the worker exits,
  not because the daemon controls Docker.
- One Telegram poller rule (intent 042) still applies: the login container never holds the bot
  token, so it cannot poll.

### Business Constraints
- Users see no change in how they log in.
- The owner's standing waiver covers stage checkpoints. The owner asked to review these inception
  documents together before construction starts.

---

## Non-goals

These are items in issue #6 that this intent does not deliver. Each stays open on the issue.

| Issue item | Why not now |
|------------|-------------|
| Outbound allowlist (only Booking.com and identity providers reachable) | Needs a filtering proxy and a list of the sites Booking.com's sign-in loads; a separate change. Until then a compromised login browser can reach the internet and the home LAN, as the daemon container can today |
| Chromium's own sandbox inside the container | Needs user namespaces or a custom seccomp profile in the Colima VM; a separate change |
| Google, Apple and passkey sign-in | Already blocked by the Booking.com-only navigation rule; unchanged |
| Protection from a compromised home server, Colima VM or Docker | Out of reach for any container split; root on the host sees everything |
| Isolating the scheduled-check browsers | They run in the daemon with the same `--no-sandbox` and visit only Booking.com pages, without a user typing; worth its own issue |
| A worker that an attacker has taken over refusing to exit | Without a Docker socket the daemon cannot force a restart; see the residual risks in `system-context.md` |

---

## Assumptions

| Assumption | Risk if Invalid | Mitigation |
|------------|-----------------|------------|
| Booking.com accepts the session check from the daemon's headless Chromium, as it does for scheduled checks | Every login fails verification | Scheduled checks already use the same headless profile with saved cookies; the construction test runs one real verification before the release |
| Playwright's remote protocol supports everything the runner uses (contexts with device emulation, `route`, CDP window bounds, download events) | Parts of the login window break | It is Playwright's own protocol with an identical version on both sides; if a feature is missing, CDP (`connect_over_cdp`) is the fallback, decided in the bolt plan |
| Docker's restart backoff stays short for a container that ran for minutes | A retrying user waits | Backoff resets after a container has run for 10 seconds; measured in the release read-back |
