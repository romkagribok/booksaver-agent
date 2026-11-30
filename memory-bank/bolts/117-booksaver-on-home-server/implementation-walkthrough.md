---
stage: implement
bolt: 117-booksaver-on-home-server
created: "2026-11-30T02:53:29Z"
---

## Implementation Walkthrough: booksaver-on-home-server

### Summary

BookSaver runs on the home server behind a public door published by Tailscale Funnel, natively on
ARM64. The rehearsal on a copy of production found two defects, both fixed and deployed.

### Completed Work

- [x] Two doors on Caddy: private `:80` through Serve on 8443, public `:81` through Funnel on 443.
- [x] `deploy/home-server/compose.yml` and `booksaver.caddy` (PR #131), held equal to the root
      Compose file's service settings by a test.
- [x] Native ARM64 builds on the host from `git archive`, with no repository credential there.
- [x] `deploy/home-server/export_data.py`: the consistent copy of `/data` (PR #132), always into
      an empty volume.
- [x] US-280: both session classifiers accept the sign-in redirect without a `content-type`, the
      shape the home address receives (PR #132).
- [x] US-281: the login viewer reconnects after any unrequested drop; noVNC 1.6 reports a socket
      dropped by a phone app switch as clean (PR #134).

### Key Decisions

- **Two doors**: Funnel publishes a whole port, so private services never share the public site.
- **No daemon on the copy**: its scheduler would have checked every user's bookings from home
  before the owner chose to move; the owner's booking was checked with the existing probe instead.
- **Placeholder bot token in the rehearsal `.env`**: the copy could not poll production's bot.

### Deviations from Plan

The two stories US-280 and US-281 were added during the bolt (construction log).
