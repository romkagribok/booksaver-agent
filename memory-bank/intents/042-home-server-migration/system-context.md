---
intent: 042-home-server-migration
phase: inception
status: context-defined
created: "2026-11-29T20:17:07Z"
updated: "2026-11-29T20:17:07Z"
---

# Move BookSaver production to the owner's home server - System Context

## System Overview

BookSaver's container moves from a rented x86 VPS to an Apple M2 MacBook in the owner's house.
Almost all of its traffic is outbound: Booking.com, Telegram (long polling), the Jev provider and
SMTP. The only inbound traffic is the `/connect` login page with its streamed browser, and the
owner's own administration.

## Actors

- **Owner** (human): administers the host over Tailscale (SSH, Screen Sharing); receives alerts.
- **Users** (human): use the Telegram bot; open the `/connect` login page from a phone.
- **Outside monitor** (system): expects a periodic signal and alerts the owner when it stops.

## Context Diagram

```text
Users' phones --HTTPS--> Tailscale Funnel --(outbound tunnel from the house)--> tailscaled
                                                                                    |
Owner's devices --tailnet (WireGuard)--> tailscaled --> SSH, Screen Sharing         v
                                                                    Caddy (127.0.0.1) --> booksaver
                                                                                            |
booksaver --outbound--> Booking.com, Telegram, Jev provider, SMTP  <------------------------+
host      --outbound--> off-site backup store (encrypted), outside monitor (liveness signal)

Router: no port forward, UPnP off. Nothing listens on the home public address.
```

## External Integrations

- **Tailscale**: coordination service and relays. Outbound only. Holds the device list and keys;
  does not see tailnet traffic. Funnel relays the login page's encrypted TCP stream.
- **Booking.com, Telegram, Jev provider, SMTP**: unchanged, now from the home address.
- **Off-site backup store**: receives encrypted archives only (destination is an open question).
- **Outside monitor**: receives a liveness signal (service is an open question).
- **VPS**: source of the production data; rollback target for 14 days after cutover.

## Data Flows

- **Inbound**: login page requests and the WebSocket stream, which carry short-lived capabilities
  and whatever the user types into the streamed browser. TLS ends on the home server.
- **Outbound**: as today, plus encrypted backups and the liveness signal.

## High-Level Constraints

- macOS on Apple Silicon: containers in Docker Desktop's VM, ARM64 image, automatic login.
- One Telegram poller per bot token; one browser at a time (ADR-021).

## Key NFR Goals

- No open port at the house; unattended recovery within 10 minutes; an alert within 30 minutes
  when the server goes dark; backups proven by a restore.
