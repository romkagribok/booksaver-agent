---
intent: 050-install-and-docs-accuracy
phase: inception
status: draft
created: "2026-12-06T18:09:24Z"
updated: "2026-12-06T18:09:24Z"
---

# Install and docs accuracy - System Context

## System Overview

The root `docker-compose.yml` install gains the isolated `booksaver-login` container that the
home-server production compose already runs. The `booksaver` daemon reaches it over the private
`booksaver-login` network at `http://booksaver-login:7000` and passes the stream through Caddy
unchanged. Documentation and comments are corrected to match.

## Actors

- **Owner** (human): approved the change.
- **Self-hoster** (human): installs from the root compose and README.

## External Systems

None new.

## Data Flows

Unchanged: the daemon proxies the `/connect` browser stream from the login worker, which holds no secret and no state.
