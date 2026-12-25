---
last_updated: 2026-12-25T02:18:24Z
total_decisions: 74
---

# Decision Index

This index tracks all Architecture Decision Records (ADRs) created during Construction bolts.
Use this to find relevant prior decisions when working on related features.

## How to Use

**For Agents**: Scan the "Read when" fields below to identify decisions relevant to your current task. Before implementing new features, check if existing ADRs constrain or guide your approach. Load the full ADR for matching entries.

**For Humans**: Browse decisions chronologically or search for keywords. Each entry links to the full ADR with complete context, alternatives considered, and consequences.

---

## Decisions

### ADR-076: Add stated taxes and give each price check its own allowance
- **Status**: accepted
- **Date**: 2026-12-25T02:18:24Z
- **Bolt**: 136-price-check-reliability
- **Path**: `bolts/136-price-check-reliability/adr-076-stated-taxes-and-own-allowance.md`
- **Summary**: A rate that lists every excluded charge counts as all-in once code adds them exactly; anything unclear stays unverified. Each price check gets its own 15 actions and 180 seconds while spend stays shared per batch.
- **Read when**: Changing how taxes, all-in totals or per-batch browser limits work.

### ADR-075: Preserve evidence and bound monitoring retries
- **Status**: accepted
- **Date**: 2026-12-21T01:39:33Z
- **Bolt**: 135-monitoring-recovery
- **Path**: `bolts/135-monitoring-recovery/adr-075-monitoring-recovery.md`
- **Summary**: Separate price evidence from slot completion and reserve up to two daily retries through the existing coordinator.
- **Read when**: Changing conclusive prices, notices, coverage, scheduling, quota or recovery behavior.

### ADR-072: Report same-airport terminal alternatives separately
- **Status**: accepted
- **Date**: 2026-12-17T15:07:56Z
- **Bolt**: 132-car-offer-coverage
- **Path**: `bolts/132-car-offer-coverage/adr-072-terminal-alternatives.md`
- **Summary**: Preserve strict ADR-070 checks and alert separately on every qualifying terminal variation.
- **Read when**: Changing car discovery, evidence, selection, traces or alerts.

### ADR-071: The login worker drops stalled requests, and a stuck worker alerts the owner
- **Status**: accepted
- **Date**: 2026-12-03
- **Bolt**: 127-login-worker-liveness (login-worker-liveness)
- **Path**: `bolts/127-login-worker-liveness/adr-071-login-worker-liveness.md`
- **Summary**: Login worker control requests time out after 5 s; `GET /health` reports a
  per-process boot identifier and `busy`. After each attempt the daemon waits up to 90 s, in the
  background, for a new worker process and otherwise messages the owner (one per 30 minutes). A
  frozen worker is reported, not prevented.
- **Read when**: Changing the login worker's control loop, `/health`, the remote runner's end of
  attempt, owner alerts, or the login threat model.

### ADR-067: Isolated login browser container
- **Status**: accepted
- **Date**: 2026-12-02
- **Bolt**: 121-isolated-login-browser (isolated-login-browser)
- **Path**: `bolts/121-isolated-login-browser/adr-067-isolated-login-browser-container.md`
- **Summary**: The `/connect` display stack and login Chromium run in a secret-less, read-only,
  capability-free `booksaver-login` container on a private network, one attempt per container
  life; the daemon drives it over Playwright's remote protocol, passes the viewer stream through
  unread, and decides success with its own headless probe. Replaces ADR-026's trust-boundary statement.
- **Read when**: Changing `/connect`, the login worker, `remote_auth.browser_worker_url`, the home
  Compose file, or the login threat model.

### ADR-046: Secret-safe admin API funding provenance
- **Status**: superseded by ADR-063
- **Date**: 2026-09-03
- **Bolt**: 065-shared-browser-use-access (shared-browser-use-access)
- **Path**: `bolts/065-shared-browser-use-access/adr-046-secret-safe-admin-api-funding-provenance.md`
- **Summary**: Show the owner that Browser Use is deployment-owner-funded and whether each user's
  personal legacy key is configured, using only an aggregate SQL boolean and never a key
  representation or unsupported historical attribution.
- **Read when**: Changing `/admin users`, user aggregate projections, personal-key visibility,
  Browser Use funding, hybrid billing, or API-key privacy boundaries.

### ADR-045: Explicit consented-user Browser Use rollout
- **Status**: superseded by ADR-063
- **Date**: 2026-09-03
- **Bolt**: 065-shared-browser-use-access (shared-browser-use-access)
- **Path**: `bolts/065-shared-browser-use-access/adr-045-explicit-consented-user-browser-use-rollout.md`
- **Summary**: Add an explicit owner-authorized route that admits the owner and currently disclosed
  active invitees to Browser Use before statistical qualification, without changing historical
  route meanings, fabricating evidence, or weakening regression and safety gates.
- **Read when**: Changing agentic routing, invitee Browser Use access, disclosure admission,
  qualification semantics, regression rollback, or manual-versus-scheduled parity.

### ADR-043: Browser Use default price execution with explicit rollback
- **Status**: superseded by ADR-063
- **Date**: 2026-09-03
- **Bolt**: 064-browser-use-price-executor (browser-use-price-executor)
- **Path**: `bolts/064-browser-use-price-executor/adr-043-browser-use-default-price-executor.md`
- **Summary**: Select pinned local Browser Use for every admitted manual and scheduled price check,
  keep Stagehand and deterministic execution as explicit future-job rollback choices, and require
  independently versioned qualification plus a production-equivalent replay.
- **Read when**: Changing price executor selection, Browser Use price tools or prompts, Stagehand
  coexistence, price qualification thresholds, same-job fallback, or production price replay.

### ADR-042: Admit Booking-required AWS WAF token bootstrap subresources
- **Status**: accepted
- **Date**: 2026-08-31
- **Bolt**: 062-agentic-inventory-executor (agentic-inventory-executor)
- **Path**: `bolts/062-agentic-inventory-executor/adr-042-booking-waf-token-bootstrap-egress.md`
- **Summary**: Permit only HTTPS subresources on proper `token.awswaf.com` subdomains required to
  render Booking.com's authenticated trips UI, while keeping that domain outside agent-observable
  navigation and interaction authority.
- **Read when**: Changing authenticated browser egress, Booking WAF/bootstrap behavior, Browser Use
  blank-page readiness, blocked-host diagnostics, or external subresource policy.

### ADR-041: Trigger-specific local Browser Use execution for `/bookings`
- **Status**: superseded by ADR-044
- **Date**: 2026-08-30
- **Bolt**: 060-agentic-inventory-executor (agentic-inventory-executor)
- **Path**: `bolts/060-agentic-inventory-executor/adr-041-trigger-specific-browser-use-for-bookings.md`
- **Summary**: Route only Telegram `/bookings` through exactly pinned local Browser Use OSS behind
  the existing inventory port, with a closed BookSaver-owned tool registry, code-owned dialog
  rejection, existing limits, and no same-job fallback. Other inventory triggers and price paths
  remain unchanged.
- **Read when**: Changing Browser Use versions, `/bookings` executor selection, inventory trigger
  routing, Browser Use tools/dialogs/telemetry, provider SDK compatibility, or Stagehand coexistence.

### ADR-044: Browser Use for all agentic inventory triggers
- **Status**: superseded by ADR-063
- **Date**: 2026-09-03
- **Bolt**: 064-browser-use-price-executor (browser-use-price-executor)
- **Path**: `bolts/064-browser-use-price-executor/adr-044-browser-use-all-agentic-inventory-triggers.md`
- **Summary**: Route every agentic inventory trigger through the already-proven local Browser Use
  adapter so a Stagehand prerequisite cannot block the default Browser Use price flow; retain
  positive-only evidence, existing guards and limits, and explicit legacy rollback.
- **Read when**: Changing inventory executor composition, price-operation prerequisites, Browser Use
  trigger coverage, Stagehand coexistence, or current-run positive admission.

### ADR-040: Separate destination observation from interaction authority
- **Status**: accepted
- **Date**: 2026-08-27
- **Bolt**: 056-agentic-inventory-executor (agentic-inventory-executor)
- **Path**: `bolts/056-agentic-inventory-executor/adr-040-separate-observation-from-interaction-authority.md`
- **Summary**: Exact inventory route/query admission blocked the first live Stagehand run before
  semantic extraction. Allow unfamiliar non-mutating HTTPS Booking.com destinations to be observed,
  but require task-specific inspected evidence for every interaction and log only sanitized route
  shape on rejection.
- **Read when**: Changing agentic inventory destinations, route classification, semantic or visual
  action guards, Booking.com redirect handling, unsafe destination terminals, or browser diagnostics.

### ADR-039: Capability-specific positive-only agentic inventory
- **Status**: accepted
- **Date**: 2026-08-26
- **Bolt**: 053-agentic-inventory-executor (agentic-inventory-executor)
- **Path**: `bolts/053-agentic-inventory-executor/adr-039-capability-specific-positive-only-agentic-inventory.md`
- **Summary**: Legacy inventory blocks price-canary evidence. Route a separate Stagehand inventory
  capability to every disclosed authorized user, reconcile only current-run positive observations,
  preserve unseen rows, and require a fresh receipt before price checking.
- **Read when**: Changing inventory browser execution, account synchronization completeness,
  current-run check admission, `/checknow` refresh orchestration, capability routing, or legacy
  inventory rollback.

### ADR-038: Owner-only canary, consented promotion, and rollback window
- **Status**: amended by ADR-045
- **Date**: 2026-08-16
- **Bolt**: 052-agentic-browser-qualification (agentic-browser-qualification)
- **Path**: `bolts/052-agentic-browser-qualification/adr-038-owner-canary-promotion-and-rollback.md`
- **Summary**: Legacy stays default while an owner-only live canary proves safety, correctness,
  reliability, cost, and duration. Invited-user routing additionally requires explicit disclosure
  consent and owner promotion; regressions return to legacy during a 30-day rollback window.
- **Read when**: Changing agentic routing, qualification thresholds, canary records, invitee consent,
  promotion, rollback, or legacy price-path retirement.

### ADR-037: Local Stagehand with guarded Anthropic computer use
- **Status**: superseded by ADR-063
- **Date**: 2026-08-16
- **Bolt**: 051-local-agentic-price-executor (local-agentic-price-executor)
- **Path**: `bolts/051-local-agentic-price-executor/adr-037-local-stagehand-and-guarded-computer-use.md`
- **Summary**: Pin and run Stagehand locally for observe/guard/replay semantic execution and typed
  extraction, then allow one six-action Sonnet computer-use episode on the same transient browser.
  BookSaver executes and verifies every action; managed browsers and custom caches are excluded.
- **Read when**: Changing Stagehand, computer use, browser custody, semantic actions, screenshots,
  telemetry, provider tools, Chromium packaging, or action guards.

### ADR-036: Trusted control plane and provider-neutral browser executor port
- **Status**: accepted
- **Date**: 2026-08-16
- **Bolt**: 050-agentic-executor-control-plane (agentic-executor-control-plane)
- **Path**: `bolts/050-agentic-executor-control-plane/adr-036-trusted-control-plane-and-executor-port.md`
- **Summary**: Browser harnesses return only untrusted typed evidence through a provider-neutral port.
  BookSaver retains session custody and sole authority for validation, equivalence, savings,
  persistence, notifications, and transactions.
- **Read when**: Changing browser executor contracts, price evidence, session leases, routing,
  adapter replaceability, validation authority, or sensitive-data boundaries.

### ADR-035: Server-backed remote authentication verification
- **Status**: accepted
- **Date**: 2026-08-15
- **Bolt**: 048-dom-resilient-browser-workflows (dom-resilient-browser-workflows)
- **Path**: `bolts/048-dom-resilient-browser-workflows/adr-035-server-backed-remote-authentication-verification.md`
- **Summary**: Reservation DOM, visible URLs, cookie heuristics, and model output cannot prove a
  `/connect` login. Contract v2 accepts only the OAuth redirect or the exact empty `202` edge tuple
  as negative evidence, still requires two isolated exact signed-in probes, and binds one-use
  finalization to the exact verified cookie snapshot.
- **Read when**: Changing `/connect` success detection, remote browser cookies, server-session
  verification, authentication receipts, protected Booking endpoints, or login finalization.

### ADR-034: Owner-only encrypted DOM incident operations
- **Status**: accepted
- **Date**: 2026-08-13
- **Bolt**: 044-dom-drift-incident-operations (dom-drift-incident-operations)
- **Path**: `bolts/044-dom-drift-incident-operations/adr-034-owner-only-encrypted-dom-incident-operations.md`
- **Summary**: Maintenance-worthy assisted DOM outcomes need durable owner visibility without
  exposing page/account data. Correlate content-free fingerprints, notify only the owner after
  browser cleanup, and retain one sanitized encrypted local bundle for seven days.
- **Read when**: Changing DOM incident eligibility/correlation, owner alerts, diagnostics,
  screenshots, retention, user purge, incident CLI/status, or daemon maintenance workers.

### ADR-033: Semantic evidence and guarded popup adoption
- **Status**: accepted
- **Date**: 2026-08-13
- **Bolt**: 043-dom-resilient-browser-workflows (dom-resilient-browser-workflows)
- **Path**: `bolts/043-dom-resilient-browser-workflows/adr-033-semantic-evidence-and-guarded-popup-adoption.md`
- **Summary**: Legacy selectors cannot remain the sole verifier after a model finds changed safe
  controls. Accept only grounded positive semantic evidence under code-owned verification, adopt at
  most one guarded read-only popup, and preserve a canonical exact terminal diagnosis.
- **Read when**: Changing browser-agent postconditions, semantic model facts, search/inventory DOM
  recovery, popup handling, offer extraction, or terminal failure propagation.

### ADR-032: Protected-first page state and exhaustive DOM step registry
- **Status**: accepted
- **Date**: 2026-08-13
- **Bolt**: 042-dom-resilient-browser-workflows (dom-resilient-browser-workflows)
- **Path**: `bolts/042-dom-resilient-browser-workflows/adr-032-protected-first-page-state-and-dom-step-registry.md`
- **Summary**: Distributed DOM/auth heuristics can accept weak signed-in chrome and collapse exact
  model conclusions into generic failures. Register every production DOM step, classify protected
  states before weak chrome, and use adaptive models only for genuinely ambiguous current state.
- **Read when**: Changing authentication/session inference, remote auth capture, inventory/search
  page classification, DOM-step coverage, model-assisted classification, or exact browser failure
  mapping.

### ADR-031: Adaptive Sonnet/Opus routing and dollar admission
- **Status**: superseded by ADR-063
- **Date**: 2026-08-13
- **Bolt**: 041-adaptive-model-policy (adaptive-model-policy)
- **Path**: `bolts/041-adaptive-model-policy/adr-031-adaptive-sonnet-opus-routing-and-dollar-admission.md`
- **Summary**: Single-profile recovery and restart-reset call counters cannot replace an ineffective
  model or enforce approved dollar limits. Use a fixed Sonnet 5 primary and Opus 5 escalation only
  for ambiguous DOM work, short-circuit predictable failures without LLM calls, and transactionally
  enforce USD 1/job and USD 10/deployment UTC-day exposure.
- **Read when**: Changing model IDs or prompts, extraction/recovery/classification routing,
  deterministic failure short-circuiting, LLM quality escalation, token pricing, coordinator job
  scope, daily/provider cost accounting, or replay qualification.

### ADR-030: Shared progress-aware Booking.com browser recovery
- **Status**: accepted
- **Date**: 2026-08-02
- **Bolt**: 038-shared-booking-browser-recovery (shared-booking-browser-recovery)
- **Path**: `bolts/038-shared-booking-browser-recovery/adr-030-shared-progress-aware-booking-browser-recovery.md`
- **Summary**: Ref-based repetition and action-executed feedback let unchanged pages consume the
  full budget, while account inventory had no LLM seam. Use one provider-neutral recovery contract
  with structured progress evidence, semantic loop control, forced visual reorientation, step-local
  limits, all-page safety checks, and deterministic inventory-completeness authority.
- **Read when**: Modifying browser-agent observations, prompts, progress/loop control, per-step LLM
  budgets, popup handling, account-inventory recovery, LLM usage accounting, or replay evaluation.

### ADR-029: Persisted random daily scheduling
- **Status**: accepted
- **Date**: 2026-08-01
- **Bolt**: 037-randomized-daily-booking-checks (randomized-daily-booking-checks)
- **Path**: `bolts/037-randomized-daily-booking-checks/adr-029-persisted-random-daily-scheduling.md`
- **Summary**: A global fixed interval cannot provide per-user broad daily coverage or restart-safe
  jitter. Persist independently randomized UTC slots per user/date, retain the interruptible stdlib
  wait loop, and acquire the existing coordinator gate before atomically claiming due work.
- **Read when**: Changing scheduled-check timing, randomization, daily slot persistence, missed-run
  recovery, scheduler waiting, caller next-run status, or coordinator admission ordering.

### ADR-028: Gate absence reconciliation on complete inventory traversal
- **Status**: accepted
- **Date**: 2026-07-27
- **Bolt**: 034-booking-account-sync-core (booking-account-sync-core)
- **Path**: `bolts/034-booking-account-sync-core/adr-028-completeness-gated-reconciliation.md`
- **Summary**: Dynamic Booking.com inventory can be partially observed. Only recognized complete
  traversal evidence permits unseen synchronized reservations to become absent.
- **Read when**: Working on Booking.com account discovery, pagination, synchronization completeness,
  lifecycle reconciliation, stale inventory, or absence-based state changes.

### ADR-027: Booking.com account inventory is authoritative
- **Status**: accepted
- **Date**: 2026-07-27
- **Bolt**: 034-booking-account-sync-core (booking-account-sync-core)
- **Path**: `bolts/034-booking-account-sync-core/adr-027-account-inventory-authoritative-projection.md`
- **Summary**: Manual local booking truth conflicts with authenticated account evidence. Persist the
  complete synchronized account inventory and derive strict eligible monitoring projections only.
- **Read when**: Working on booking registration/edit/delete, account synchronization, booking
  persistence, eligibility, guided rebooking, or monitoring projection lifecycle.

### ADR-026: Telegram-bound HTTPS remote browser login
- **Status**: accepted; trust-boundary statement superseded by ADR-067
- **Date**: 2026-07-20
- **Bolt**: 026-remote-authentication-gateway (remote-authentication-gateway)
- **Path**: `bolts/026-remote-authentication-gateway/adr-026-telegram-bound-remote-browser-login.md`
- **Summary**: `/connect` uses a Telegram-signed, short-lived HTTPS Mini App to control one temporary
  VPS mobile Chromium through noVNC. Positive Booking.com authentication is captured into the encrypted
  per-user vault, and all transient resources are torn down; the trusted-VPS compromise boundary remains explicit.
- **Read when**: Working on Booking.com login/session intake, Telegram Mini Apps, inbound HTTPS,
  noVNC/websockify, remote browser isolation, reconnect prompts, or VPS credential threat models.

### ADR-025: Authenticated mobile web is the primary price context
- **Status**: accepted
- **Date**: 2026-07-19
- **Bolt**: 025-authenticated-mobile-web-monitoring (authenticated-mobile-web-monitoring)
- **Path**: `bolts/025-authenticated-mobile-web-monitoring/adr-025-authenticated-mobile-web-price-source.md`
- **Summary**: Telegram-owned checks use an allowlisted Android-like Chromium mobile profile and the
  booking owner's validated session. A price is accepted only with complete redacted provenance;
  native-app/app-only promotions remain outside Playwright's guaranteed scope.
- **Read when**: Changing browser contexts, mobile profiles, authentication/Genius evidence,
  check provenance, search extraction, or final phone handoff behavior.

### ADR-024: Encrypted per-user Booking.com sessions
- **Status**: accepted
- **Date**: 2026-07-19
- **Bolt**: 024-per-user-booking-sessions (per-user-booking-sessions)
- **Path**: `bolts/024-per-user-booking-sessions/adr-024-encrypted-per-user-booking-sessions.md`
- **Summary**: ADR-010's global JSON/base64 state is replaced by one Fernet-encrypted session bundle
  per stable local user, resolved only after ownership/access checks and restored into a clean context.
  Telegram-owned checks fail closed instead of using owner/global/public fallback.
- **Read when**: Working on cookie import, session persistence/encryption, user isolation, browser
  context lifecycle, authentication failures, or legacy session migration.

### ADR-023: Stable-ID atomic post-rebook propagation
- **Status**: superseded by ADR-027
- **Date**: 2026-07-19
- **Bolt**: 023-post-rebook-monitoring (post-rebook-monitoring)
- **Path**: `bolts/023-post-rebook-monitoring/adr-023-stable-id-post-rebook-propagation.md`
- **Summary**: A detected savings opportunity is not a checkout receipt and successful device-side
  rebooking otherwise leaves the old baseline monitored. A validated replacement updates the same
  stable booking ID in one guarded transaction, while completed cancellation archives immediately
  until a validated replacement can reactivate it.
- **Read when**: Changing rebook outcome handling, monitored booking replacement, baseline updates,
  stale-savings invalidation, or transaction rules around device-side rebooking.

### ADR-022: Fixed invite-first admission for non-owner Telegram users
- **Status**: accepted
- **Date**: 2026-07-19T02:39:40Z
- **Bolt**: 021-invite-first-access (invite-first-access)
- **Path**: `bolts/021-invite-first-access/adr-022-fixed-invite-first-admission.md`
- **Summary**: The owner remains the sole administrator, while every non-owner is admitted only as an
  active known user or by redeeming one single-use invite. Runtime mode controls are removed; absent
  and legacy `owner`/`invite` config values normalize to fixed invite-first behavior, while
  public/open/unknown values remain invalid. Numeric Telegram IDs remain authoritative and optional
  usernames are display-only.
- **Read when**: Changing Telegram admission, invite redemption, access configuration, admin controls,
  username identity metadata, or revoked-user refusal behavior.

### ADR-021: One coordinator serializes scheduled and on-demand checks
- **Status**: accepted
- **Date**: 2026-07-18
- **Bolt**: 019-on-demand-check-orchestration (on-demand-check-orchestration)
- **Path**: `bolts/019-on-demand-check-orchestration/adr-021-single-check-coordinator.md`
- **Summary**: Scheduler ticks and Telegram `/checknow` requests share one non-blocking browser gate,
  one monitoring/savings pipeline, and thread-safe daily check/actual-LLM counters. Busy work is
  rejected rather than queued; daily LLM exhaustion degrades to scripted/DOM-only monitoring.
- **Read when**: Adding a check trigger, changing browser concurrency, modifying daily user limits,
  reporting LLM usage, or changing daemon shutdown behavior.

### ADR-020: Query-driven entry preserves the verified customer search
- **Status**: accepted
- **Date**: 2026-07-18
- **Bolt**: 014-production-reliability (production-reliability)
- **Path**: `bolts/014-production-reliability/adr-020-query-driven-search-entry.md`
- **Summary**: Production traces showed homepage form recovery consumed the shared check budget even though navigation used an independently constructed Booking.com results query. Checks now enter through that persisted-data query, while exact result selection, fresh property navigation, context verification, room-rate extraction, and guarded downstream LLM recovery remain mandatory.
- **Read when**: Working on search entry, journey step ordering, Booking.com results URLs, agent budget allocation, or reconsidering homepage form automation versus direct property links.

### ADR-019: Fernet (via `cryptography`) for personal-key encryption at rest
- **Status**: accepted, amended by ADR-063 (personal Anthropic keys, `/setkey` and `/deletekey` removed; Fernet with `BOOKSAVER_SECRET_KEY` still encrypts sessions and diagnostics)
- **Date**: 2026-07-11
- **Bolt**: 009-user-access-and-keys (user-access-and-keys)
- **Path**: `bolts/009-user-access-and-keys/adr-019-fernet-user-key-encryption.md`
- **Summary**: Invited users' optional personal Anthropic keys (`/setkey`, hybrid billing) are encrypted at rest in `users.encrypted_key` with Fernet, keyed by `BOOKSAVER_SECRET_KEY` (env var, never config/git). Protects the DB file and its backups from exfiltration; explicitly does not protect against a fully compromised host (env-var trust boundary, same as every other secret in this project). Rejected: plaintext+chmod alone, stdlib obfuscation, OS keyring (headless VPS friction), per-user derived keys (no real safety gain, complicates rotation).
- **Read when**: Touching `users.encrypted_key`, the `/setkey`/`/deletekey` flow, `LLMClientFactory` per-user key resolution, or writing/updating the VPS deployment runbook's secrets section.

### ADR-018: Self-hosted deployment amends "local-only" — owner-operated laptop or VPS
- **Status**: accepted
- **Date**: 2026-07-11
- **Bolt**: 008-telegram-bot-gateway (telegram-bot-gateway)
- **Path**: `bolts/008-telegram-bot-gateway/adr-018-self-hosted-deployment.md`
- **Summary**: The MVP "local-only" constraint (US-013) is amended to "self-hosted, owner-operated": the daemon may run on the user's laptop OR an owner-operated VPS. Still no BookSaver-hosted cloud backend, no third-party data sharing; laptop single-user mode remains fully supported. Telegram access stays owner/invite only — no public bot mode.
- **Read when**: Working on deployment artifacts, the Telegram gateway, multi-user features, or anything that reads the "local-only" product constraint.

### ADR-017: Hard per-check cost caps now; adaptive budgeting is named future work
- **Status**: superseded by ADR-063
- **Date**: 2026-07-06
- **Bolt**: 007-agentic-escalation (agentic-escalation)
- **Path**: `bolts/007-agentic-escalation/adr-017-hard-caps-now-adaptive-later.md`
- **Summary**: `[agent]` config caps per check — max_steps 15 (screenshot turns ×2), max_llm_calls 20 (shared pool with extraction), check_timeout_seconds 180. Breach → `BUDGET_EXCEEDED`, daemon continues. Documented as the deliberately simple version; adaptive budgeting (per-day budgets, backoff, model downshift) is named future work.
- **Read when**: Touching agent/LLM cost controls, adding LLM calls to the check path, tuning cap defaults, or picking up the adaptive-budgeting follow-up.

### ADR-016: Bounded action vocabulary via SDK tool-use, guarded at the adapter
- **Status**: superseded by ADR-063
- **Date**: 2026-07-06
- **Bolt**: 007-agentic-escalation (agentic-escalation)
- **Path**: `bolts/007-agentic-escalation/adr-016-bounded-action-vocabulary.md`
- **Summary**: Agent acts only via click/fill/select/scroll/extract/request_screenshot/give_up on observation-enumerated element refs — no computer-use API, no model CSS/JS, no agent frameworks. ActionGuard (reserve/cancel/checkout/payment denylist) enforced at the adapter boundary + post-action URL check; safety never depends on the prompt.
- **Read when**: Modifying the agent loop or its tools, the ActionGuard rules, considering computer-use, or any change that lets a model influence browser actions.

### ADR-015: Tiered agent observations — text/DOM first, screenshot on demand
- **Status**: superseded by ADR-063
- **Date**: 2026-07-06
- **Bolt**: 007-agentic-escalation (agentic-escalation)
- **Path**: `bolts/007-agentic-escalation/adr-015-tiered-agent-observations.md`
- **Summary**: Tier 1 = URL/title/bounded text + enumerated interactive elements; screenshot attaches only on explicit request or after two consecutive failed actions, and such turns cost double budget. Vision is a deliberate spend, not the default.
- **Read when**: Changing agent observations, element enumeration, screenshot handling, or budget accounting per turn.

### ADR-014: Occupancy is a required registration field — no silent default
- **Status**: accepted
- **Date**: 2026-07-05
- **Bolt**: 006-search-journey-monitor (search-journey-monitor)
- **Path**: `bolts/006-search-journey-monitor/adr-014-occupancy-required-no-default.md`
- **Summary**: Search prices depend on party size, so `Occupancy(adults, children, rooms)` is required at registration; legacy bookings migrate to an explicit occupancy-missing state whose checks fail with `OCCUPANCY_MISSING` until `bookings set-occupancy` backfills them. Never a silent 2-adult guess.
- **Read when**: Touching registration, the bookings schema, search-query construction, or considering defaults for any user-specific search parameter.

### ADR-013: Full search journey replaces the manage page as the sole price source
- **Status**: amended by ADR-020
- **Date**: 2026-07-05
- **Bolt**: 006-search-journey-monitor (search-journey-monitor)
- **Path**: `bolts/006-search-journey-monitor/adr-013-search-journey-price-source.md`
- **Summary**: Live prices come exclusively from Booking.com's customer search journey (results query → exact property result → verified property → room table); `myreservations.html`, direct registered-property deep links, and result-card headline prices are never price sources. ADR-020 replaces the original homepage form entry with persisted-data results navigation while retaining downstream LLM seams.
- **Read when**: Working on the price monitor, journey steps, navigation failure codes, bot-wall handling, or reconsidering deep-linking/manage-page extraction.

### ADR-012: Guided final click — MVP does not automate the destructive button press
- **Status**: superseded by ADR-027
- **Date**: 2026-07-05
- **Bolt**: 005-guided-rebook (guided-rebook)
- **Path**: `bolts/005-guided-rebook/adr-012-guided-final-click.md`
- **Summary**: After each explicit confirmation the browser opens the correct cancel/rebook page; the human performs Booking.com's final click. State machine, gates, and audit trail are fully automated; the irreversible action is not. Strongest reading of "no autonomous cancel or purchase".
- **Read when**: Working on the rebook flow, considering automating final cancel/purchase clicks, or extending the RebookSession state machine.

### ADR-011: Stdlib-only notification transports (smtplib + urllib Telegram Bot API)
- **Status**: accepted
- **Date**: 2026-07-05
- **Bolt**: 004-savings-detection-notifications (savings-detection-notifications)
- **Path**: `bolts/004-savings-detection-notifications/adr-011-stdlib-notification-transports.md`
- **Summary**: Email via stdlib smtplib (STARTTLS), Telegram via one urllib POST to the Bot API. No requests/python-telegram-bot deps; Notifier port isolates the choice for the future interactive-bot direction.
- **Read when**: Adding/altering notification channels, SMTP/Telegram config fields, or considering an interactive Telegram bot interface.

### ADR-010: JSON file (not SQLite) for Booking.com session cookies
- **Status**: accepted
- **Date**: 2026-07-05
- **Bolt**: 003-booking-com-price-monitor (booking-com-price-monitor)
- **Path**: `bolts/003-booking-com-price-monitor/adr-010-json-session-file.md`
- **Summary**: Session cookies live in `{data_directory}/session_booking_com.json` (0600), matching Playwright's native cookie JSON shape. One file per platform; delete-to-logout; volatile auth material stays out of the booking DB.
- **Read when**: Working on session persistence, reauth flows, Unit 4 browser reuse, or adding a second platform's session storage.

### ADR-009: Anthropic SDK with a small default model for LLM extraction
- **Status**: superseded by ADR-063
- **Date**: 2026-07-05
- **Bolt**: 003-booking-com-price-monitor (booking-com-price-monitor)
- **Path**: `bolts/003-booking-com-price-monitor/adr-009-anthropic-sdk-llm-extraction.md`
- **Summary**: Official `anthropic` SDK, default model `claude-haiku-4-5` (config-overridable), key from `BOOKSAVER_LLM_API_KEY` only. Missing key degrades to DOM-only mode, never crashes.
- **Read when**: Touching LLM extraction, changing the extraction prompt or model, handling LLM errors, or adding another LLM provider adapter.

### ADR-008: Synchronous Playwright API in the scheduler loop
- **Status**: accepted
- **Date**: 2026-07-05
- **Bolt**: 003-booking-com-price-monitor (booking-com-price-monitor)
- **Path**: `bolts/003-booking-com-price-monitor/adr-008-sync-playwright-api.md`
- **Summary**: `playwright.sync_api` — checks run sequentially in the synchronous scheduler loop; no asyncio in the codebase. Port isolates the choice if concurrency is ever needed.
- **Read when**: Writing browser adapter code, considering concurrent checks, or tempted to introduce asyncio.

### ADR-007: Playwright for browser automation
- **Status**: accepted
- **Date**: 2026-07-05
- **Bolt**: 003-booking-com-price-monitor (booking-com-price-monitor)
- **Path**: `bolts/003-booking-com-price-monitor/adr-007-playwright-browser-automation.md`
- **Summary**: Playwright + bundled Chromium over Selenium/HTTP: first-class cookie export/import for sessions, headed mode for `booksaver auth`, headless for checks, auto-waiting for a dynamic site. Requires `playwright install chromium` post-install.
- **Read when**: Any browser automation work (Units 2 and 4), session login flows, navigation failure handling, or environment setup docs.

### ADR-006: threading.Event sleep loop as the scheduler mechanism
- **Status**: superseded by ADR-029
- **Date**: 2026-07-01
- **Bolt**: 002-core-local-data (core-local-data)
- **Path**: `bolts/002-core-local-data/adr-006-threading-event-scheduler.md`
- **Summary**: The original fixed-interval premise is superseded by ADR-029. Its
  `threading.Event.wait(timeout)` shutdown mechanism remains in the adaptive durable scheduler.
- **Read when**: Reviewing the history of scheduler mechanics; use ADR-029 for current timing,
  persistence, jitter, retry, and shutdown decisions.

### ADR-005: Foreground-only daemon (no os.fork double-fork)
- **Status**: accepted
- **Date**: 2026-07-01
- **Bolt**: 002-core-local-data (core-local-data)
- **Path**: `bolts/002-core-local-data/adr-005-foreground-daemon.md`
- **Summary**: `booksaver run` blocks in the foreground; users background it with `&` or a systemd/launchd unit. No `os.fork()` double-fork or daemonization library. Simpler, debuggable, and compatible with OS service managers that expect foreground processes.
- **Read when**: Implementing `booksaver run`/`stop`; writing a systemd unit or launchd plist for auto-start; considering background daemonization for a future bolt.

### ADR-004: Hexagonal architecture with typing.Protocol repository interfaces
- **Status**: accepted
- **Date**: 2026-06-16
- **Bolt**: 001-core-local-data (core-local-data)
- **Path**: `bolts/001-core-local-data/adr-004-hexagonal-protocol-ports.md`
- **Summary**: Units 2–4 are declared consumers of Config, Booking, and LocalStore and must not couple to SQLite or the filesystem. Repository interfaces are defined as `typing.Protocol` classes in `application/ports.py`; SQLite and filesystem adapters live in `infrastructure/` and are injected at startup.
- **Read when**: Adding a new repository or data-access class; wiring a new unit that reads bookings, config, or check history; writing tests that need a fake in-memory store; adding a new driven adapter (e.g. a second persistence backend).

### ADR-003: Python 3.11+ baseline and standard-library-first core
- **Status**: accepted
- **Date**: 2026-06-16
- **Bolt**: 001-core-local-data (core-local-data)
- **Path**: `bolts/001-core-local-data/adr-003-python-311-stdlib-first.md`
- **Summary**: Python version and dependency philosophy were deferred as TBD in tech-stack.md. Require Python 3.11+ as the minimum runtime and prefer standard-library solutions, introducing a third-party runtime dependency only when the stdlib genuinely cannot satisfy a requirement.
- **Read when**: Considering adding a new third-party runtime dependency; choosing a Python version constraint; deciding whether to use stdlib vs a library for parsing, validation, HTTP, or date handling.

### ADR-002: TOML file + environment variables for config and secrets
- **Status**: accepted
- **Date**: 2026-06-16
- **Bolt**: 001-core-local-data (core-local-data)
- **Path**: `bolts/001-core-local-data/adr-002-toml-env-config.md`
- **Summary**: The daemon needs a user-editable local config file and a secret-handling approach that ensures secrets are never committed to git. Use `config.toml` (parsed with stdlib `tomllib`) for non-secret settings; secrets are read exclusively from environment variables and never written to any git-tracked file.
- **Read when**: Adding new config fields or sections; handling new secrets (API keys, tokens, passwords); implementing config loading or validation; working on notification or LLM credential handling in Units 2–3.

### ADR-001: SQLite as the local persistence store
- **Status**: accepted
- **Date**: 2026-06-16
- **Bolt**: 001-core-local-data (core-local-data)
- **Path**: `bolts/001-core-local-data/adr-001-sqlite-local-persistence.md`
- **Summary**: BookSaver Agent needs durable local storage with domain invariants enforced at the storage layer. Use SQLite (stdlib `sqlite3`) as the single local store — one file at `{data_directory}/booksaver.db` with UNIQUE and CHECK constraints matching domain rules.
- **Read when**: Extending the database schema (e.g. Unit 2 adding check_history columns); writing or modifying repository implementations; designing data migrations; working on persistence invariant tests.

### ADR-047: Adaptive login with mobile verification
- **Status**: accepted
- **Bolt**: 069-device-adaptive-login-browser
- **Path**: `bolts/069-device-adaptive-login-browser/adr-047-adaptive-login-with-mobile-verification.md`
- **Summary**: Device discovery selects only interactive desktop/mobile Chromium after signed exchange; verification and checks stay mobile.
- **Read when**: Changing remote login presentation, device discovery, deferred launch or profile/session compatibility.

### ADR-048: Bounded grouped inventory details
- **Status**: accepted
- **Date**: 2026-09-13
- **Bolt**: 074-grouped-trip-discovery
- **Path**: `bolts/074-grouped-trip-discovery/adr-048-bounded-grouped-inventory-details.md`
- **Summary**: Guarded grouped-trip worklist and ephemeral desktop confirmation facts; preserve mobile price sessions, inventory action cap40, independent price cap15, shared spending/actions and bounded 180-second phases within combined 360-second operations.
- **Read when**: Changing grouped inventory navigation, confirmation view/session export, or inventory and price action/time budgets.

### ADR-049: Trusted current-list reconciliation
- **Status**: accepted
- **Date**: 2026-09-19
- **Bolt**: 077-trusted-inventory-reconciliation
- **Path**: `bolts/077-trusted-inventory-reconciliation/adr-049-trusted-current-list-reconciliation.md`
- **Summary**: Narrow accepted exception to ADR039/048: code-owned caller/run/session-bound current-list
  completeness permits atomic scoped retirement; incomplete/model-only evidence stays positive-only.
- **Read when**: Changing inventory completeness, active-row absence, cancellation/rebooking identity,
  or saved/unverified reservation presentation. Affected-caller clone and exact-image production reconciliation passed; see Unit012 release evidence.

### ADR-050: Server-verified session continuity
- **Status**: accepted
- **Bolt**: 078-session-continuity
- **Path**: `bolts/078-session-continuity/adr-050-server-verified-session-continuity.md`
- **Summary**: Replace aggregate cookie expiry with bounded server-verified renewal, encrypted maintenance backoff and guarded legacy recovery.
- **Read when**: Changing session freshness, background renewal, signed-out classification or revision races.

### ADR-051: Explicit user paste into remote login
- **Status**: accepted
- **Bolt**: 079-remote-login-paste
- **Path**: `bolts/079-remote-login-paste/adr-051-explicit-user-paste.md`
- **Summary**: Permit explicit one-way local paste through the existing RFB input channel with transient text and teardown guards.
- **Read when**: Changing remote login keyboard, clipboard, mobile input or credential handling.

### ADR-052: Layered explicit paste sources
- **Status**: accepted
- **Bolt**: 080-seamless-mobile-paste
- **Path**: `bolts/080-seamless-mobile-paste/adr-052-layered-explicit-paste-sources.md`
- **Summary**: Behind one gesture try browser, host and box clipboard sources; send bulk arrivals immediately and paced; advertise one-time-code hints.
- **Read when**: Changing remote login paste, keyboard suggestions, host clipboard integration or mobile input flow.

### ADR-053: Resumable remote login attempts
- **Status**: accepted
- **Bolt**: 081-remote-login-resume
- **Path**: `bolts/081-remote-login-resume/adr-053-resumable-remote-login.md`
- **Summary**: Owner-reopenable launch link with one live viewer, detach grace instead of cancel on leaving, and activity-slid expiry under a fixed ceiling.
- **Read when**: Changing remote login capability lifetimes, cancellation, the browser gate hold, or viewer reconnection.

### ADR-054: Full-framebuffer mobile login window
- **Status**: accepted
- **Bolt**: 082-full-width-stream
- **Path**: `bolts/082-full-width-stream/adr-054-full-framebuffer-mobile-login.md`
- **Summary**: Fullscreen the mobile remote window, size its emulated viewport to the framebuffer, and stream full-width with vertical scrolling on phones.
- **Read when**: Changing remote login window geometry, device profiles for login, or the viewer's scaling and chrome.

### ADR-055: Paired Jev price comparison with baseline-only authority
- **Status**: superseded by ADR-063
- **Bolt**: 086-paired-price-execution
- **Path**: `bolts/086-paired-price-execution/adr-055-paired-jev-price-comparison.md`
- **Summary**: In explicit paired mode run an independent Jev-only price arm beside the existing method (never a fallback); only the existing method owns canonical effects; the Jev arm's own run time extends the job allowance; own TypeSafe secret and nano-USD daily cap.
- **Read when**: Changing price execution routing, the check job deadline, Jev/TypeSafe access, or comparison reporting.

### ADR-056: Jev as the authoritative price method, LLM price path retained as rollback
- **Status**: accepted, amended by ADR-063 (no LLM rollback)
- **Bolt**: 089-jev-price-promotion
- **Path**: `bolts/089-jev-price-promotion/adr-056-jev-authoritative-price-method.md`
- **Summary**: `price_executor = "jev"` makes Jev's validated observation the canonical price result with its own key, caps and run ledger; paired mode is excluded; Browser Use and Stagehand price adapters stay selectable as rollback.
- **Read when**: Changing which price method is authoritative, Jev spend limits, session refresh from price runs, or removing the LLM price adapters.

### ADR-057: Meal plan is part of offer equivalence and is read by code
- **Status**: accepted
- **Bolt**: 090-reservation-meal-plan
- **Path**: `bolts/090-reservation-meal-plan/adr-057-meal-plan-equivalence.md`
- **Summary**: A cheaper offer that dropped the reservation's breakfast was reported as a saving. Equivalence requires the same or a better meal plan; the reservation's meal plan is set only by the code-owned confirmation parser, and a recognized room section that states nothing about meals means no meals.
- **Read when**: Changing offer equivalence or selection, reading meal wording from a reservation or a rate, the confirmation parser's room section, or considering a default for a reservation fact the page does not state.

### ADR-058: Page-verified booked total replaces a saved total
- **Status**: accepted
- **Date**: 2026-10-10
- **Bolt**: 092-confirmation-booked-total (confirmation-booked-total)
- **Path**: `bolts/092-confirmation-booked-total/adr-058-page-verified-booked-total.md`
- **Summary**: Saved booked totals were immutable, which made a wrong saved baseline permanent. A total reconciled by the code-owned confirmation reader in the page's printed currency replaces a differing saved total and baseline; provider-submitted totals still fail closed.
- **Read when**: Changing how booked totals, currencies or monitoring baselines are read, saved or reconciled, or the saved-fact conflict rules for agentic inventory.

### ADR-059: Code-read reservation changes replace saved facts
- **Status**: accepted
- **Date**: 2026-11-03
- **Bolt**: 093-reservation-change-sync (reservation-change-sync)
- **Path**: `bolts/093-reservation-change-sync/adr-059-code-read-reservation-changes.md`
- **Summary**: A real date change failed every sync. Facts read by the code-owned confirmation parser for the same confirmation and hotel now replace saved stay, room, occupancy and refund facts; dependent facts not re-read are cleared and a missing total holds the reservation. Provider-submitted facts still fail closed.
- **Read when**: Changing the saved-fact conflict rules for agentic inventory, reservation eligibility, or how confirmation totals are read.

### ADR-060: Jev reads reservation facts; code wins where it reads them
- **Status**: accepted
- **Date**: 2026-11-03
- **Bolt**: 097-jev-reservation-facts (jev-reservation-facts)
- **Path**: `bolts/097-jev-reservation-facts/adr-060-jev-selects-code-proves.md`
- **Summary**: Jev reads the booked total and refund terms on every upcoming confirmation (asked twice, layout-independent checks); code-read facts win and disagreements reach the owner daily; Jev-read totals fill gaps, never replace saved totals, and are labelled in alerts.
- **Read when**: Changing how confirmation facts are read, what is sent to TypeSafe, or the trust given to model-assisted facts.

### ADR-061: Jev is the only reader of booked totals and refund terms
- **Status**: accepted
- **Date**: 2026-11-04
- **Bolt**: 098-jev-reservation-reader (jev-reservation-reader)
- **Path**: `bolts/098-jev-reservation-reader/adr-061-jev-is-the-reservation-reader.md`
- **Summary**: Supersedes ADR-060. Jev alone reads booked totals and refund terms (asked twice, layout-independent checks); its agreed total is page-verified; the code price/refund parsing, comparison, owner notice and alert label are removed.
- **Read when**: Changing how confirmation totals or refund terms are read, or the trust given to Jev.

### ADR-062: No disclosure gate; invitees are informed once of TypeSafe
- **Status**: accepted
- **Date**: 2026-11-06
- **Bolt**: 099-no-anthropic-key (no-anthropic-key)
- **Path**: `bolts/099-no-anthropic-key/adr-062-no-consent-gate-inform-once.md`
- **Summary**: Routing no longer depends on disclosure acceptance; every active user is served by Jev. Invitees are informed once that TypeSafe's Jev reads page content; new invites see the TypeSafe disclosure.
- **Read when**: Changing disclosure, consent or routing between price or inventory methods.

### ADR-063: TypeSafe's Jev is BookSaver's only model provider
- **Status**: accepted
- **Date**: 2026-11-06
- **Bolt**: 101-claude-data-config-docs (claude-data-config-docs)
- **Path**: `bolts/101-claude-data-config-docs/adr-063-typesafe-jev-is-the-only-model-provider.md`
- **Summary**: All Anthropic, Stagehand and Browser Use agent code, Claude tables, personal Anthropic keys and Claude-era config keys are removed; Jev via `BOOKSAVER_TYPESAFE_API_KEY` is the only model. Supersedes ADRs 009, 015-017, 031, 037, 043-046, 055; amends ADRs 019 and 056.
- **Read when**: Adding any model provider, model call, or LLM-related configuration.

### ADR-064: Jev judges room equivalence and rate terms; code keeps identity and totals
- **Status**: accepted
- **Date**: 2026-11-10
- **Bolt**: 106-jev-judges-room-and-rate-terms (jev-judges-room-and-rate-terms)
- **Path**: `bolts/106-jev-judges-room-and-rate-terms/adr-064-jev-judges-price-offers.md`
- **Summary**: Jev picks the booked room among the page's priced rooms (asked twice, 0.8), classifies rate meals, and its refund and tax answers count with a named line; a matching Booking.com link proves the hotel. Total grounding, identity and selection stay in code.
- **Read when**: Changing price-offer room matching, rate meal/refund/tax evidence, or hotel identity checks.

### ADR-065: A cheaper same-or-better room is a saving
- **Status**: accepted
- **Date**: 2026-11-10
- **Bolt**: 109-same-or-better-room (same-or-better-room)
- **Path**: `bolts/109-same-or-better-room/adr-065-same-or-better-room.md`
- **Summary**: Amends ADR-064. Jev compares each priced room with the booked room for the booked guests (same, better, neither; asked twice, 0.8); same or better rooms are compared; the alert names the offered room and whether it is better.
- **Read when**: Changing which offered rooms count as equivalent, or how alerts describe the offered room.

### ADR-066: Jev classifies trip cards; code status words are only the outage fallback
- **Status**: accepted
- **Date**: 2026-11-10
- **Bolt**: 110-jev-classifies-trip-cards (jev-classifies-trip-cards)
- **Path**: `bolts/110-jev-classifies-trip-cards/adr-066-jev-classifies-trip-cards.md`
- **Summary**: Jev classifies each trip card (stay active/completed/cancelled, other booking, not a booking; asked twice, 0.8); the count check, cards to open and skips use the classes; unclassified cards are opened; code words only when TypeSafe is unavailable.
- **Read when**: Changing how trip cards are classified, counted, skipped or opened during discovery.

### ADR-068: A car rental is a booking; its own facts sit in one checked JSON column
- **Status**: accepted
- **Date**: 2026-12-02
- **Bolt**: 122-car-reservation-sync (car-reservation-sync)
- **Path**: `bolts/122-car-reservation-sync/adr-068-car-rentals-are-bookings.md`
- **Summary**: `bookings.product_type` allows `car`; generic columns carry supplier, reservation URL, local dates, class, total and refund deadline; depots, times, model, transmission, inclusions and payment timing are `car_facts` JSON (valid for cars, NULL for hotels). Code reads car pages from Apollo and fixed labels; no Jev. Car pages are the `car_detail` inventory kind.
- **Read when**: Adding or reading car rentals, changing the bookings schema, or adding another product type.

### ADR-069: The browser never replays the login's AWS WAF token; no CAPTCHA is ever solved
- **Status**: accepted
- **Date**: 2026-12-02
- **Bolt**: 122-car-reservation-sync (car-reservation-sync)
- **Path**: `bolts/122-car-reservation-sync/adr-069-no-replayed-waf-token.md`
- **Summary**: Session bootstrap drops `aws-waf-token*` cookies so Booking's silent challenge issues a fresh token to the headless browser; CAPTCHA pages end the run and CAPTCHA hosts stay blocked; Booking's silent-challenge script host (`*.edge.sdk.awswaf.com`) is allowed because car search results need it.
- **Read when**: Changing session cookie restoration, the network guard's AWS WAF hosts, or handling bot walls.

### ADR-070: A cheaper car rental counts only from the same supplier, desk, times and terms
- **Status**: accepted
- **Date**: 2026-12-02
- **Bolt**: 123-car-price-check (car-price-check)
- **Path**: `bolts/123-car-price-check/adr-070-car-equivalence.md`
- **Summary**: Car offers must match supplier, depots, desk type, local times, transmission, unlimited mileage, booked inclusions, free cancellation and payment timing (code, on the deal page); Jev judges same-or-better class (twice, 0.8); price and currency use the existing gates. Signed-in phone search by coordinates, supplier and prefcurrency; at most three deal pages, no clicks.
- **Read when**: Changing how car offers are found, compared or proven.

