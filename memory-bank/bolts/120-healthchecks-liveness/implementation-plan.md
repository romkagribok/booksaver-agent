---
stage: plan
bolt: 120-healthchecks-liveness
created: "2026-11-30T14:53:25Z"
---

## Implementation Plan: healthchecks-liveness

### Objective

A liveness alert that does not depend on GitHub's best-effort scheduler (US-282).

### Deliverables

- `deploy/home-server/liveness-ping.sh`: read the ping URL from `~/.config/booksaver/healthchecks-url`;
  `docker inspect` the container's health; healthy → ping, `starting` → nothing, otherwise
  `/fail`; `curl` with three retries.
- `deploy/home-server/sh.booksaver.liveness-ping.plist`: every 300 s and at login, in the user's
  session like Colima and the nightly copy.
- Remove `.github/workflows/home-server-liveness.yml`; after the merge delete the repository
  secrets `BOOKSAVER_TELEGRAM_BOT_TOKEN` and `BOOKSAVER_ALERT_CHAT_ID`.
- Runbook: replace the liveness section.

### Owner steps

Sign up for healthchecks.io's free plan; add a check (period 5 minutes, grace 10 minutes); connect
the Telegram integration to the check; enter the check's ping URL into the secret prompt, which
writes it to the server without it passing through the conversation.

### Acceptance Criteria

- [ ] Pings arrive every five minutes (healthchecks.io's log).
- [ ] Container stopped → failure ping → owner's Telegram alert; started → recovery.
- [ ] Workflow and secrets gone.
