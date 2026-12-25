# Story Index

Global index of BookSaver Agent stories after migration to the official specs.md AI-DLC memory bank.
Story file paths are relative to `memory-bank/intents/{intent}/units/`.

## 001-booksaver-agent-mvp

| Unit | Stories | Status |
|------|---------|--------|
| `001-core-local-data` | 4 stories | Complete |
| `002-booking-com-price-monitor` | 4 stories | Complete |
| `003-savings-detection-notifications` | 3 stories | Complete |
| `004-guided-rebook` | 3 stories | Complete |
| `005-extensibility-future` | 2 stories | Future |

### 001-core-local-data: Core & Local Data

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-001` | Run BookSaver as a local daemon | MVP | Complete | `001-core-local-data/stories/001-run-booksaver-as-a-local-daemon.md` |
| `US-002` | Configure daemon locally | MVP | Complete | `001-core-local-data/stories/002-configure-daemon-locally.md` |
| `US-003` | Register a refundable Booking.com hotel | MVP | Complete | `001-core-local-data/stories/003-register-a-refundable-booking-com-hotel.md` |
| `US-013` | Operate without a BookSaver cloud | MVP | Complete | `001-core-local-data/stories/004-operate-without-a-booksaver-cloud.md` |

### 002-booking-com-price-monitor: Booking.com Price Monitor

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-004` | Store Booking.com session locally | MVP | Complete | `002-booking-com-price-monitor/stories/001-store-booking-com-session-locally.md` |
| `US-005` | Run scheduled browser check | MVP | Complete | `002-booking-com-price-monitor/stories/002-run-scheduled-browser-check.md` |
| `US-006` | Extract booking and offer data with LLM | MVP | Complete | `002-booking-com-price-monitor/stories/003-extract-booking-and-offer-data-with-llm.md` |
| `US-014` | Handle check failures gracefully | MVP | Complete | `002-booking-com-price-monitor/stories/004-handle-check-failures-gracefully.md` |

### 003-savings-detection-notifications: Savings Detection & Notifications

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-007` | Compare live price to baseline | MVP | Complete | `003-savings-detection-notifications/stories/001-compare-live-price-to-baseline.md` |
| `US-008` | Enforce pragmatic equivalence and refundability | MVP | Complete | `003-savings-detection-notifications/stories/002-enforce-pragmatic-equivalence-and-refundability.md` |
| `US-009` | Notify via email and Telegram | MVP | Complete | `003-savings-detection-notifications/stories/003-notify-via-email-and-telegram.md` |

### 004-guided-rebook: Guided Rebook

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-010` | Start guided rebook only after explicit intent | MVP | Complete | `004-guided-rebook/stories/001-start-guided-rebook-only-after-explicit-intent.md` |
| `US-011` | Mandatory confirmation before cancel or purchase | MVP | Complete | `004-guided-rebook/stories/002-mandatory-confirmation-before-cancel-or-purchase.md` |
| `US-012` | Log rebook outcomes locally | MVP | Complete | `004-guided-rebook/stories/003-log-rebook-outcomes-locally.md` |

### 005-extensibility-future: Extensibility

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-015` | Add a second booking platform | Future | Ready | `005-extensibility-future/stories/001-add-a-second-booking-platform.md` |
| `US-016` | Support non-hotel product types | Future | Superseded by 044-car-rental-checks | `005-extensibility-future/stories/002-support-non-hotel-product-types.md` |

## 002-agentic-search-monitor

| Unit | Stories | Status |
|------|---------|--------|
| `001-search-journey-monitor` | 3 stories | Complete (bolt 006) |
| `002-agentic-escalation` | 3 stories | Complete (bolt 007) |

### 001-search-journey-monitor: Search Journey Monitor

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-017` | Capture occupancy at registration | Phase 2 | Complete | `001-search-journey-monitor/stories/001-capture-occupancy-at-registration.md` |
| `US-018` | Run scripted search journey to verified property page | Phase 2 | Complete | `001-search-journey-monitor/stories/002-run-scripted-search-journey.md` |
| `US-019` | Extract equivalent offer total and feed savings pipeline | Phase 2 | Complete | `001-search-journey-monitor/stories/003-extract-equivalent-offer-total.md` |

### 002-agentic-escalation: Agentic Escalation

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-020` | LLM browser agent takes over failed journey steps | Phase 2 | Complete | `002-agentic-escalation/stories/001-llm-agent-step-takeover.md` |
| `US-021` | Enforce action guard and hard cost caps | Phase 2 | Complete | `002-agentic-escalation/stories/002-action-guard-and-hard-caps.md` |
| `US-022` | Trace and inspect agent runs locally | Phase 2 | Complete | `002-agentic-escalation/stories/003-trace-and-inspect-agent-runs.md` |

## 003-telegram-interface

| Unit | Stories | Status |
|------|---------|--------|
| `001-telegram-bot-gateway` | 3 stories | Complete (bolt 008) |
| `002-user-access-and-keys` | 4 stories | Complete (bolt 009) |
| `003-conversational-booking-ops` | 3 stories | Complete (bolt 010) |
| `004-telegram-rebook-gate` | 2 stories | Complete (bolt 011) |
| `005-vps-deployment` | 2 stories | Complete (bolt 012) |

### 001-telegram-bot-gateway: Telegram Bot Gateway

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-023` | Run Telegram update loop inside the daemon | Phase 3 | Complete | `001-telegram-bot-gateway/stories/001-run-telegram-update-loop.md` |
| `US-024` | Route commands and multi-step dialogs | Phase 3 | Complete | `001-telegram-bot-gateway/stories/002-route-commands-and-dialogs.md` |
| `US-036` | Inspect daemon health and history from chat | Phase 3 | Complete | `001-telegram-bot-gateway/stories/003-inspect-daemon-from-chat.md` |

### 002-user-access-and-keys: User Access & Keys

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-026` | Enforce access modes for a discoverable bot | Phase 3 | Complete | `002-user-access-and-keys/stories/001-enforce-access-modes.md` |
| `US-027` | Optional personal Anthropic API key (hybrid billing) | Phase 3 | Complete | `002-user-access-and-keys/stories/002-bring-your-own-anthropic-key.md` |
| `US-028` | Owner admin commands | Phase 3 | Complete | `002-user-access-and-keys/stories/003-owner-admin-commands.md` |
| `US-029` | User-scoped persistence (schema v7) | Phase 3 | Complete | `002-user-access-and-keys/stories/004-user-scoped-persistence.md` |

### 003-conversational-booking-ops: Conversational Booking Ops

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-025` | Register a booking via chat dialog | Phase 3 | Complete | `003-conversational-booking-ops/stories/001-register-booking-via-chat.md` |
| `US-030` | Route savings alerts to the booking owner | Phase 3 | Complete | `003-conversational-booking-ops/stories/002-route-alerts-to-owner.md` |
| `US-031` | Per-user cost caps and abuse limits | Phase 3 | Complete | `003-conversational-booking-ops/stories/003-per-user-limits.md` |

### 004-telegram-rebook-gate: Telegram Rebook Gate

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-032` | Confirm rebook steps in Telegram | Phase 3 | Complete | `004-telegram-rebook-gate/stories/001-confirm-rebook-in-telegram.md` |
| `US-033` | Device handoff for the final booking click | Phase 3 | Complete | `004-telegram-rebook-gate/stories/002-device-handoff-final-click.md` |

### 005-vps-deployment: VPS Deployment

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-034` | Deploy daemon and bot on a VPS | Phase 3 | Complete | `005-vps-deployment/stories/001-deploy-on-vps.md` |
| `US-035` | Logged-out checks with optional cookie import | Phase 3 | Complete | `005-vps-deployment/stories/002-logged-out-checks-and-cookie-import.md` |

## 004-production-hardening

| Unit | Stories | Status |
|------|---------|--------|
| `001-production-reliability` | 6 stories | Complete (bolts 013–015) |

### 001-production-reliability: Production Reliability

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-037` | Adapt after repeated browser actions | Production Hardening | Complete | `001-production-reliability/stories/001-adapt-after-repeated-browser-actions.md` |
| `US-038` | Continue `fill_search` from trusted booking data | Production Hardening | Complete | `001-production-reliability/stories/002-continue-fill-search-from-trusted-data.md` |
| `US-039` | Package the persistence schema | Production Hardening | Complete | `001-production-reliability/stories/003-package-persistence-schema.md` |
| `US-040` | Discover commands and use displayed booking identifiers | Production Hardening | Complete | `001-production-reliability/stories/004-discover-commands-and-use-booking-prefixes.md` |
| `US-041` | Enter search from trusted query | Production Hardening | Complete | `001-production-reliability/stories/005-enter-search-from-trusted-query.md` |
| `US-042` | Handle property availability page | Production Hardening | Complete | `001-production-reliability/stories/006-handle-property-availability-page.md` |

## 005-telegram-command-navigation

| Unit | Stories | Status |
|------|---------|--------|
| `001-interactive-command-navigation` | 5 stories | Complete (bolts 016 and 018) |

### 001-interactive-command-navigation: Interactive Command Navigation

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-043` | Discover applicable commands natively | Command Navigation | Complete | `001-interactive-command-navigation/stories/001-discover-applicable-commands-natively.md` |
| `US-044` | Route and authorize interactive callbacks | Command Navigation | Complete | `001-interactive-command-navigation/stories/002-route-and-authorize-interactive-callbacks.md` |
| `US-045` | Select bookings and savings opportunities | Command Navigation | Complete | `001-interactive-command-navigation/stories/003-select-bookings-and-savings-opportunities.md` |
| `US-046` | Navigate owner administration safely | Command Navigation | Complete | `001-interactive-command-navigation/stories/004-navigate-owner-administration-safely.md` |
| `US-047` | Handle Boolean Telegram action results | Command Navigation | Complete | `001-interactive-command-navigation/stories/005-handle-boolean-telegram-action-results.md` |

## 006-telegram-booking-management

| Unit | Stories | Status |
|------|---------|--------|
| `001-conversational-booking-management` | 4 stories | Complete (bolt 017) |

### 001-conversational-booking-management: Conversational Booking Management

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-048` | Discover booking management commands | Booking Management | Complete | `001-conversational-booking-management/stories/001-discover-booking-management-commands.md` |
| `US-049` | Edit an owned booking selectively | Booking Management | Complete | `001-conversational-booking-management/stories/002-edit-owned-booking-selectively.md` |
| `US-050` | Delete an owned booking after confirmation | Booking Management | Complete | `001-conversational-booking-management/stories/003-delete-owned-booking-after-confirmation.md` |
| `US-051` | Preserve booking mutation integrity | Booking Management | Complete | `001-conversational-booking-management/stories/004-preserve-booking-mutation-integrity.md` |

## 007-telegram-on-demand-checks

| Unit | Stories | Status |
|------|---------|--------|
| `001-on-demand-check-orchestration` | 5 stories | Complete (bolt 019) |

### 001-on-demand-check-orchestration: On-Demand Check Orchestration

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-052` | Discover and select an immediate check | On-Demand Check | Complete | `001-on-demand-check-orchestration/stories/001-discover-and-select-immediate-check.md` |
| `US-053` | Run a responsive background check | On-Demand Check | Complete | `001-on-demand-check-orchestration/stories/002-run-responsive-background-check.md` |
| `US-054` | Serialize all check work | On-Demand Check | Complete | `001-on-demand-check-orchestration/stories/003-serialize-all-check-work.md` |
| `US-055` | Share daily check and LLM budgets | On-Demand Check | Complete | `001-on-demand-check-orchestration/stories/004-share-daily-check-and-llm-budgets.md` |
| `US-056` | Reuse the normal monitoring pipeline | On-Demand Check | Complete | `001-on-demand-check-orchestration/stories/005-reuse-normal-monitoring-pipeline.md` |

## 008-currency-aligned-price-checks

| Unit | Stories | Status |
|------|---------|--------|
| `001-currency-alignment-recovery` | 5 stories | Complete (bolt 020) |

### 001-currency-alignment-recovery: Currency Alignment Recovery

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-057` | Propagate baseline currency through trusted navigation | Currency Alignment | Complete | `001-currency-alignment-recovery/stories/001-propagate-baseline-currency.md` |
| `US-058` | Verify rendered candidate currencies | Currency Alignment | Complete | `001-currency-alignment-recovery/stories/002-verify-rendered-currency.md` |
| `US-059` | Recover an otherwise-valid currency mismatch once | Currency Alignment | Complete | `001-currency-alignment-recovery/stories/003-recover-currency-once.md` |
| `US-060` | Report unresolved currency alignment safely | Currency Alignment | Complete | `001-currency-alignment-recovery/stories/004-report-unresolved-currency.md` |
| `US-061` | Preserve the shared check pipeline and safety gates | Currency Alignment | Complete | `001-currency-alignment-recovery/stories/005-preserve-shared-check-pipeline.md` |

## 009-invite-first-sharing

| Unit | Stories | Status |
|------|---------|--------|
| `001-invite-first-access` | 5 stories | Complete (bolt 021; 763 tests at final verification) |

### 001-invite-first-access: Invite-First Access

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-062` | Deliver a copyable invite command | Invite-First Sharing | Complete | `001-invite-first-access/stories/001-deliver-copyable-invite-command.md` |
| `US-063` | Maintain recognizable Telegram usernames | Invite-First Sharing | Complete | `001-invite-first-access/stories/002-maintain-recognizable-usernames.md` |
| `US-064` | Enforce invite-only non-owner admission | Invite-First Sharing | Complete | `001-invite-first-access/stories/003-enforce-invite-only-admission.md` |
| `US-065` | Explain revoked access | Invite-First Sharing | Complete | `001-invite-first-access/stories/004-explain-revoked-access.md` |
| `US-066` | Preserve sharing safety | Invite-First Sharing | Complete | `001-invite-first-access/stories/005-preserve-sharing-safety.md` |

## 010-telegram-privacy-boundaries

| Unit | Stories | Status |
|------|---------|--------|
| `001-telegram-privacy-boundaries` | 5 stories | Complete (bolt 022; 763 tests at final verification) |

### 001-telegram-privacy-boundaries: Telegram Privacy Boundaries

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-067` | Restrict interaction to private chats | Telegram Privacy | Complete | `001-telegram-privacy-boundaries/stories/001-restrict-interaction-to-private-chats.md` |
| `US-068` | Scope status and selectors | Telegram Privacy | Complete | `001-telegram-privacy-boundaries/stories/002-scope-status-and-selectors.md` |
| `US-069` | Show aggregate admin usage | Telegram Privacy | Complete | `001-telegram-privacy-boundaries/stories/003-show-aggregate-admin-usage.md` |
| `US-070` | Stop work after revocation | Telegram Privacy | Complete | `001-telegram-privacy-boundaries/stories/004-stop-work-after-revocation.md` |
| `US-071` | Prove cross-user isolation | Telegram Privacy | Complete | `001-telegram-privacy-boundaries/stories/005-prove-cross-user-isolation.md` |

## 011-post-rebook-monitoring

| Unit | Stories | Status |
|------|---------|--------|
| `001-post-rebook-monitoring` | 5 stories | Complete (bolt 023; 788 tests) |

### 001-post-rebook-monitoring: Post-Rebook Monitoring

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-072` | Collect actual replacement facts | Post-Rebook Monitoring | Complete | `001-post-rebook-monitoring/stories/001-collect-actual-replacement-facts.md` |
| `US-073` | Propagate monitored replacement atomically | Post-Rebook Monitoring | Complete | `001-post-rebook-monitoring/stories/002-propagate-monitored-replacement-atomically.md` |
| `US-074` | Reconcile partial outcomes safely | Post-Rebook Monitoring | Complete | `001-post-rebook-monitoring/stories/003-reconcile-partial-outcomes-safely.md` |
| `US-075` | Preserve audit and invalidate stale savings | Post-Rebook Monitoring | Complete | `001-post-rebook-monitoring/stories/004-preserve-audit-and-invalidate-stale-savings.md` |
| `US-076` | Preserve access and visible completion | Post-Rebook Monitoring | Complete | `001-post-rebook-monitoring/stories/005-preserve-access-and-visible-completion.md` |

## 012-per-user-booking-sessions

| Unit | Stories | Status |
|------|---------|--------|
| `001-per-user-booking-sessions` | 6 stories | Complete (bolt 024) |
| `002-remote-authentication-gateway` | 6 stories | Complete (bolt 026) |

### 001-per-user-booking-sessions: Per-User Booking.com Sessions

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-077` | Isolate Booking.com sessions by user | Authenticated Sessions | Complete | `001-per-user-booking-sessions/stories/001-isolate-booking-sessions-by-user.md` |
| `US-078` | Import a user session securely | Authenticated Sessions | Complete | `001-per-user-booking-sessions/stories/002-import-user-session-securely.md` |
| `US-079` | Protect user session at rest | Authenticated Sessions | Complete | `001-per-user-booking-sessions/stories/003-protect-user-session-at-rest.md` |
| `US-080` | Inspect session health safely | Authenticated Sessions | Complete | `001-per-user-booking-sessions/stories/004-inspect-session-health-safely.md` |
| `US-081` | Enforce authenticated check policy | Authenticated Sessions | Complete | `001-per-user-booking-sessions/stories/005-enforce-authenticated-check-policy.md` |
| `US-082` | Preserve session safety and lifecycle | Authenticated Sessions | Complete | `001-per-user-booking-sessions/stories/006-preserve-session-safety-and-lifecycle.md` |

### 002-remote-authentication-gateway: Remote Authentication Gateway

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-089` | Request a user-bound login | Remote Authentication | Complete | `002-remote-authentication-gateway/stories/001-request-user-bound-login.md` |
| `US-090` | Verify Mini App identity and prevent replay | Remote Authentication | Complete | `002-remote-authentication-gateway/stories/002-verify-mini-app-identity.md` |
| `US-091` | Operate a transient remote mobile browser | Remote Authentication | Complete | `002-remote-authentication-gateway/stories/003-operate-transient-remote-browser.md` |
| `US-092` | Capture authenticated state and tear down | Remote Authentication | Complete | `002-remote-authentication-gateway/stories/004-capture-and-teardown-session.md` |
| `US-093` | Report outcomes and request reconnect | Remote Authentication | Complete | `002-remote-authentication-gateway/stories/005-report-and-reconnect.md` |
| `US-094` | Deploy the gateway behind HTTPS | Remote Authentication | Complete | `002-remote-authentication-gateway/stories/006-deploy-gateway-behind-https.md` |

## 013-authenticated-mobile-web-monitoring

| Unit | Stories | Status |
|------|---------|--------|
| `001-authenticated-mobile-web-monitoring` | 6 stories | Complete (bolt 025) |

### 001-authenticated-mobile-web-monitoring: Authenticated Mobile-Web Monitoring

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-083` | Run every check in a configured mobile-web profile | Authenticated Mobile Web | Complete | `001-authenticated-mobile-web-monitoring/stories/001-run-checks-in-mobile-profile.md` |
| `US-084` | Bind each check to its owner's authenticated session | Authenticated Mobile Web | Complete | `001-authenticated-mobile-web-monitoring/stories/002-bind-owner-authenticated-session.md` |
| `US-085` | Fail closed when authenticated context is unverified | Authenticated Mobile Web | Complete | `001-authenticated-mobile-web-monitoring/stories/003-fail-closed-unverified-auth.md` |
| `US-086` | Preserve scripted search and bounded LLM escalation | Authenticated Mobile Web | Complete | `001-authenticated-mobile-web-monitoring/stories/004-preserve-scripted-and-llm-journey.md` |
| `US-087` | Explain every authenticated mobile-web price source | Authenticated Mobile Web | Complete | `001-authenticated-mobile-web-monitoring/stories/005-explain-price-source.md` |
| `US-088` | Keep final booking action on the user's real phone | Authenticated Mobile Web | Complete | `001-authenticated-mobile-web-monitoring/stories/006-keep-final-action-on-phone.md` |

## 014-remote-auth-display-reliability

| Unit | Stories | Status |
|------|---------|--------|
| `001-remote-auth-display-reliability` | 2 stories | Complete (bolt 027; 871 tests) |

### 001-remote-auth-display-reliability: Remote Authentication Display Reliability

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-095` | Render the remote mobile-browser framebuffer | Remote Auth Reliability | Complete | `001-remote-auth-display-reliability/stories/001-render-remote-browser-framebuffer.md` |
| `US-096` | Explain remote viewer connection failures | Remote Auth Reliability | Complete | `001-remote-auth-display-reliability/stories/002-explain-viewer-connection-failures.md` |

## 015-authentication-boundary-hardening

| Unit | Stories | Status |
|------|---------|--------|
| `001-complete-user-purge` | 2 stories | Complete (bolt 028; 883 tests) |
| `002-direct-booking-auth-only` | 2 stories | Complete (bolt 029; 883 tests) |

### 001-complete-user-purge: Complete User Purge

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-097` | Remove encrypted authentication state during purge | Authentication Boundary | Complete | `001-complete-user-purge/stories/001-remove-encrypted-authentication-state.md` |
| `US-098` | Prevent in-flight authentication from surviving purge | Authentication Boundary | Complete | `001-complete-user-purge/stories/002-prevent-inflight-authentication-survival.md` |

### 002-direct-booking-auth-only: Direct Booking Authentication Only

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-099` | Block external identity-provider navigation | Authentication Boundary | Complete | `002-direct-booking-auth-only/stories/001-block-external-provider-navigation.md` |
| `US-100` | Guide users to direct Booking.com login | Authentication Boundary | Complete | `002-direct-booking-auth-only/stories/002-guide-direct-booking-login.md` |

## 016-device-aware-remote-auth-viewer

| Unit | Stories | Status |
|------|---------|--------|
| `001-device-aware-remote-auth-viewer` | 6 stories | Complete (bolts 030–031, 067) |
| `002-device-adaptive-login-browser` | 3 stories | Complete (bolt 069) |

### 001-device-aware-remote-auth-viewer: Device-Aware Remote Authentication Viewer

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-101` | Present a device-adaptive streamed viewer | Remote Auth Viewer | Complete | `001-device-aware-remote-auth-viewer/stories/001-present-device-adaptive-viewer.md` |
| `US-102` | Type with the native mobile keyboard | Remote Auth Viewer | Complete | `001-device-aware-remote-auth-viewer/stories/002-type-with-native-mobile-keyboard.md` |
| `US-103` | Preserve viewport and lifecycle usability | Remote Auth Viewer | Complete | `001-device-aware-remote-auth-viewer/stories/003-preserve-viewport-and-lifecycle-usability.md` |
| `US-104` | Preserve credential and desktop safety | Remote Auth Viewer | Complete | `001-device-aware-remote-auth-viewer/stories/004-preserve-credential-and-desktop-safety.md` |
| `US-105` | Recover from an abandoned viewer | Remote Auth Viewer | Complete | `001-device-aware-remote-auth-viewer/stories/005-recover-from-abandoned-viewer.md` |
| `US-173` | Enlarge the desktop viewer | Remote Auth Viewer | Complete | `001-device-aware-remote-auth-viewer/stories/006-enlarge-desktop-viewer.md` |

### 002-device-adaptive-login-browser: Device-Adaptive Login Browser

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-175` | Discover login device class | Remote Auth Viewer | Complete | `002-device-adaptive-login-browser/stories/001-discover-login-device.md` |
| `US-176` | Bind device before browser launch | Remote Auth Viewer | Complete | `002-device-adaptive-login-browser/stories/002-bind-device-before-browser-launch.md` |
| `US-177` | Separate login profile from mobile checks | Remote Auth Viewer | Complete | `002-device-adaptive-login-browser/stories/003-separate-login-profile-from-mobile-checks.md` |

## 017-current-rebook-opportunities

| Unit | Stories | Status |
|------|---------|--------|
| `001-current-rebook-opportunities` | 3 stories | Complete (bolt 032; 909 tests) |

### 001-current-rebook-opportunities: Current Rebook Opportunities

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-106` | Show one current opportunity per booking | Current Rebook | Complete | `001-current-rebook-opportunities/stories/001-show-one-current-opportunity-per-booking.md` |
| `US-107` | Reject superseded rebook selections | Current Rebook | Complete | `001-current-rebook-opportunities/stories/002-reject-superseded-rebook-selection.md` |
| `US-108` | Preserve savings audit and access boundaries | Current Rebook | Complete | `001-current-rebook-opportunities/stories/003-preserve-savings-audit-and-access-boundaries.md` |

## 018-conclusive-rebook-opportunity-lifecycle

| Unit | Stories | Status |
|------|---------|--------|
| `001-conclusive-opportunity-lifecycle` | 3 stories | Complete (bolt 033; 937 tests) |

### 001-conclusive-opportunity-lifecycle: Conclusive Opportunity Lifecycle

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-109` | Preserve opportunity across technical failures | Opportunity Lifecycle | Complete | `001-conclusive-opportunity-lifecycle/stories/001-preserve-opportunity-across-technical-failures.md` |
| `US-110` | Supersede opportunity on conclusive check | Opportunity Lifecycle | Complete | `001-conclusive-opportunity-lifecycle/stories/002-supersede-opportunity-on-conclusive-check.md` |
| `US-111` | Enforce conclusive currentness atomically | Opportunity Lifecycle | Complete | `001-conclusive-opportunity-lifecycle/stories/003-enforce-conclusive-currentness-atomically.md` |

## 019-booking-account-synchronization

| Unit | Stories | Status |
|------|---------|--------|
| `001-booking-account-sync-core` | 4 stories | Complete (bolts 034–035; 959 tests) |
| `002-synchronized-booking-interface` | 3 stories | Complete (bolt 036; 959 tests) |

### 001-booking-account-sync-core: Booking Account Sync Core

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-112` | Discover the complete authenticated reservation inventory | Account Synchronization | Complete | `001-booking-account-sync-core/stories/001-discover-complete-authenticated-inventory.md` |
| `US-113` | Reconcile remote reservation snapshots atomically | Account Synchronization | Complete | `001-booking-account-sync-core/stories/002-reconcile-remote-snapshots-atomically.md` |
| `US-114` | Explain eligibility and preserve price-source boundaries | Account Synchronization | Complete | `001-booking-account-sync-core/stories/003-explain-eligibility-and-price-boundary.md` |
| `US-115` | Cut over legacy state and recover from synchronization failures | Account Synchronization | Complete | `001-booking-account-sync-core/stories/004-cut-over-legacy-and-recover-failures.md` |

### 002-synchronized-booking-interface: Synchronized Booking Interface

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-116` | Synchronize at every freshness boundary | Synchronized Interface | Complete | `002-synchronized-booking-interface/stories/001-synchronize-every-freshness-boundary.md` |
| `US-117` | Show future upcoming reservations and eligibility reasons | Synchronized Interface | Complete | `002-synchronized-booking-interface/stories/002-show-every-reservation-and-reason.md` |
| `US-118` | Remove manual booking mutation and guided rebooking | Synchronized Interface | Complete | `002-synchronized-booking-interface/stories/003-remove-manual-mutation-and-rebook.md` |

## 020-randomized-daily-booking-checks

| Unit | Stories | Status |
|------|---------|--------|
| `001-randomized-daily-booking-checks` | 3 stories | Complete (bolt 037; 1038 tests) |

### 001-randomized-daily-booking-checks: Randomized Daily Booking Checks

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-119` | Plan durable random daily slots | Randomized Scheduling | Complete | `001-randomized-daily-booking-checks/stories/001-plan-durable-random-daily-slots.md` |
| `US-120` | Dispatch due booking checks safely | Randomized Scheduling | Complete | `001-randomized-daily-booking-checks/stories/002-dispatch-due-booking-checks-safely.md` |
| `US-121` | Configure and observe randomized scheduling | Randomized Scheduling | Complete | `001-randomized-daily-booking-checks/stories/003-configure-and-observe-randomized-scheduling.md` |

## 021-booking-browser-llm-recovery

| Unit | Stories | Status |
|------|---------|--------|
| `001-shared-booking-browser-recovery` | 4 stories | Complete (bolt 038) |
| `002-agent-assisted-booking-inventory` | 4 stories | Complete (bolts 039–040) |

### 001-shared-booking-browser-recovery: Shared Booking Browser Recovery

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-122` | Detect and stop semantic no-progress | LLM Recovery | Complete | `001-shared-booking-browser-recovery/stories/001-detect-and-stop-semantic-no-progress.md` |
| `US-123` | Reorient with evidence-rich feedback | LLM Recovery | Complete | `001-shared-booking-browser-recovery/stories/002-reorient-with-evidence-rich-feedback.md` |
| `US-124` | Back every booking browser step with guarded recovery | LLM Recovery | Complete | `001-shared-booking-browser-recovery/stories/003-back-every-booking-browser-step-with-guarded-recovery.md` |
| `US-125` | Evaluate recovery with replay fixtures | LLM Recovery | Complete | `001-shared-booking-browser-recovery/stories/004-evaluate-recovery-with-replay-fixtures.md` |

### 002-agent-assisted-booking-inventory: Agent-Assisted Booking Inventory

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-126` | Recover complete booking inventory discovery | Inventory Recovery | Complete | `002-agent-assisted-booking-inventory/stories/001-recover-complete-booking-inventory-discovery.md` |
| `US-127` | Preserve completeness and safety under agent assistance | Inventory Recovery | Complete | `002-agent-assisted-booking-inventory/stories/002-preserve-completeness-and-safety-under-agent-assistance.md` |
| `US-128` | Explain and observe inventory recovery | Inventory Recovery | Complete | `002-agent-assisted-booking-inventory/stories/003-explain-and-observe-inventory-recovery.md` |
| `US-129` | Recover initial inventory navigation from current evidence | Inventory Recovery | Complete | `002-agent-assisted-booking-inventory/stories/004-recover-initial-inventory-navigation-from-current-evidence.md` |

## 022-adaptive-booking-browser-resilience

| Unit | Stories | Status |
|------|---------|--------|
| `001-adaptive-model-policy` | 3 stories | Complete (bolt 041) |
| `002-dom-resilient-browser-workflows` | 7 stories | Complete (bolts 042, 043, 045–049) |
| `003-dom-drift-incident-operations` | 3 stories | Complete (bolt 044) |

### 001-adaptive-model-policy: Adaptive Model Policy

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-130` | Escalate Sonnet to Opus on quality failure | Adaptive Resilience | Complete | `001-adaptive-model-policy/stories/001-escalate-sonnet-to-opus-on-quality-failure.md` |
| `US-131` | Enforce browser-job and daily dollar ceilings | Adaptive Resilience | Complete | `001-adaptive-model-policy/stories/002-enforce-browser-job-and-daily-dollar-ceilings.md` |
| `US-132` | Qualify adaptive model profiles | Adaptive Resilience | Complete | `001-adaptive-model-policy/stories/003-qualify-adaptive-model-profiles.md` |

### 002-dom-resilient-browser-workflows: DOM-Resilient Browser Workflows

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-133` | Register every DOM-sensitive browser step | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/001-register-every-dom-sensitive-browser-step.md` |
| `US-134` | Classify the current page with LLM fallback | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/002-classify-current-page-with-llm-fallback.md` |
| `US-135` | Recover and interpret safe DOM drift | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/003-recover-and-interpret-safe-dom-drift.md` |
| `US-136` | Explain every terminal browser outcome | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/004-explain-every-terminal-browser-outcome.md` |
| `US-140` | Finalize verified remote authentication atomically | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/005-finalize-verified-remote-authentication-atomically.md` |
| `US-141` | Verify remote authentication from server evidence | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/006-verify-remote-authentication-from-server-evidence.md` |
| `US-142` | Admit the observed edge-pending negative control safely | Adaptive Resilience | Complete | `002-dom-resilient-browser-workflows/stories/007-admit-edge-pending-negative-control.md` |

### 003-dom-drift-incident-operations: DOM-Drift Incident Operations

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-137` | Correlate DOM-drift incidents | Adaptive Resilience | Complete | `003-dom-drift-incident-operations/stories/001-correlate-dom-drift-incidents.md` |
| `US-138` | Notify owner of maintenance required | Adaptive Resilience | Complete | `003-dom-drift-incident-operations/stories/002-notify-owner-of-maintenance-required.md` |
| `US-139` | Retain encrypted incident diagnostics | Adaptive Resilience | Complete | `003-dom-drift-incident-operations/stories/003-retain-encrypted-incident-diagnostics.md` |

## 023-replaceable-agentic-browser-executor

| Unit | Stories | Status |
|------|---------|--------|
| `001-agentic-executor-control-plane` | 4 stories | Complete (bolt 050) |
| `002-local-agentic-price-executor` | 5 stories | Complete (bolts 051 and 054) |
| `003-agentic-browser-qualification` | 2 stories | Complete (bolt 052; live promotion descoped 2026-10-13) |
| `004-agentic-inventory-executor` | 9 stories | Complete (bolt 063) |
| `006-browser-use-price-executor` | 6 stories | Complete (bolt 064) |
| `007-shared-browser-use-access` | 2 stories | Complete (bolt 065) |
| `008-connect-refresh-status` | 1 story | Complete (bolt 066) |
| `009-price-rejection-diagnostics` | 1 story | Complete (bolt 068) |
| `013-confirmation-booked-total` | 3 stories | Complete (bolt 092; released baf9b29) |

### 001-agentic-executor-control-plane: Agentic Executor Control Plane

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-143` | Define the executor evidence contract | Agentic Browser | Complete | `001-agentic-executor-control-plane/stories/001-define-executor-evidence-contract.md` |
| `US-144` | Validate every observation independently | Agentic Browser | Complete | `001-agentic-executor-control-plane/stories/002-validate-every-observation-independently.md` |
| `US-145` | Lease transient owner sessions safely | Agentic Browser | Complete | `001-agentic-executor-control-plane/stories/003-lease-transient-owner-sessions-safely.md` |
| `US-146` | Route and account for bounded execution | Agentic Browser | Complete | `001-agentic-executor-control-plane/stories/004-route-and-account-for-bounded-execution.md` |

### 002-local-agentic-price-executor: Local Agentic Price Executor

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-147` | Run Stagehand in a transient local browser | Agentic Browser | Complete | `002-local-agentic-price-executor/stories/001-run-stagehand-in-transient-local-browser.md` |
| `US-148` | Guard semantic navigation and extract typed rates | Agentic Browser | Complete | `002-local-agentic-price-executor/stories/002-guard-semantic-navigation-and-extract-rates.md` |
| `US-149` | Recover visually through guarded computer use | Agentic Browser | Complete | `002-local-agentic-price-executor/stories/003-recover-visually-through-guarded-computer-use.md` |
| `US-150` | Confine content and disclose Anthropic processing | Agentic Browser | Complete | `002-local-agentic-price-executor/stories/004-confine-content-and-disclose-processing.md` |
| `US-155` | Launch Stagehand in the Docker runtime | Agentic Browser | Complete | `002-local-agentic-price-executor/stories/005-launch-stagehand-in-docker-runtime.md` |

### 003-agentic-browser-qualification: Agentic Browser Qualification

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-151` | Prove DOM resilience and privacy boundaries | Agentic Browser | Complete | `003-agentic-browser-qualification/stories/001-prove-dom-resilience-and-privacy-boundaries.md` |
| `US-152` | Govern canary promotion and regression rollback | Agentic Browser | Complete | `003-agentic-browser-qualification/stories/002-govern-canary-promotion-and-regression-rollback.md` |

### 004-agentic-inventory-executor: Agentic Inventory Executor

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-153` | Execute positive-only agentic inventory | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/001-execute-positive-only-agentic-inventory.md` |
| `US-156` | Tolerate read-only destinations and diagnose rejections | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/002-tolerate-read-only-destinations-and-diagnose-rejections.md` |
| `US-157` | Keep agentic cost accounting thread-affine | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/003-keep-agentic-cost-ledger-thread-affine.md` |
| `US-158` | Use provider-compatible agentic schemas | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/004-use-provider-compatible-agentic-schemas.md` |
| `US-159` | Preserve mobile session identity and classify navigation failure | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/005-preserve-mobile-session-identity-and-classify-navigation-failure.md` |
| `US-160` | Execute `/bookings` inventory with Browser Use | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/006-execute-bookings-inventory-with-browser-use.md` |
| `US-161` | Enter Browser Use inventory through canonical HTTPS | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/007-enter-browser-use-inventory-through-canonical-https.md` |
| `US-162` | Discover previously unknown Browser Use inventory | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/008-discover-previously-unknown-browser-use-inventory.md` |
| `US-163` | Report accepted positive inventory refreshes accurately | Agentic Browser | Complete | `004-agentic-inventory-executor/stories/009-report-positive-only-bookings-refresh.md` |

### 006-browser-use-price-executor: Browser Use Price Executor

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-164` | Default manual and scheduled price checks to Browser Use | Agentic Browser | Complete | `006-browser-use-price-executor/stories/001-default-price-checks-to-browser-use.md` |
| `US-165` | Execute a guarded typed Browser Use price episode | Agentic Browser | Complete | `006-browser-use-price-executor/stories/002-execute-guarded-browser-use-price-episode.md` |
| `US-166` | Diagnose the model-visible price page before paid inference | Agentic Browser | Complete | `006-browser-use-price-executor/stories/003-diagnose-model-visible-price-page.md` |
| `US-167` | Preserve explicit rollback and qualify Browser Use independently | Agentic Browser | Complete | `006-browser-use-price-executor/stories/004-preserve-rollback-and-qualify-browser-use.md` |
| `US-168` | Replay the deployed Browser Use price path without Telegram | Agentic Browser | Complete | `006-browser-use-price-executor/stories/005-replay-deployed-browser-use-price-path.md` |
| `US-169` | Remove the Stagehand inventory prerequisite from price operations | Agentic Browser | Complete | `006-browser-use-price-executor/stories/006-remove-stagehand-inventory-price-prerequisite.md` |

### 007-shared-browser-use-access: Shared Browser Use Access

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-170` | Route disclosed invitees through Browser Use | Agentic Browser | Complete | `007-shared-browser-use-access/stories/001-route-disclosed-invitees-through-browser-use.md` |
| `US-171` | Show secret-safe API-key provenance | Telegram Administration | Complete | `007-shared-browser-use-access/stories/002-show-secret-safe-api-key-provenance.md` |

### 008-connect-refresh-status: Connect Refresh Status

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-172` | Explain connect refresh lifecycle | Telegram | Complete | `008-connect-refresh-status/stories/001-explain-connect-refresh-lifecycle.md` |

### 009-price-rejection-diagnostics

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-174` | Explain price offer rejections | Agentic Browser | Complete | `009-price-rejection-diagnostics/stories/001-explain-price-offer-rejections.md` |

### 010-caller-inventory-outcomes: Caller Inventory Outcomes

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-184` | Recognize safe empty and partial inventory outcomes | Agentic Browser | Complete | `010-caller-inventory-outcomes/stories/001-recognize-safe-empty-and-partial-inventory.md` |
| `US-185` | Explain caller login and reservation status plainly | Agentic Browser | Complete | `010-caller-inventory-outcomes/stories/002-explain-caller-login-and-reservation-status.md` |
| `US-186` | Qualify caller outcomes with isolated replay | Agentic Browser | Complete | `010-caller-inventory-outcomes/stories/003-qualify-caller-outcomes-with-isolated-replay.md` |

### 011-grouped-trip-discovery: Grouped Trip Discovery

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-187` | Discover every grouped reservation and detail | Agentic Browser | Complete | `011-grouped-trip-discovery/stories/001-discover-grouped-reservations-and-details.md` |
| `US-188` | Preserve strict eligibility and distinguish current stays | Agentic Browser | Complete | `011-grouped-trip-discovery/stories/002-preserve-eligibility-and-distinguish-current-stays.md` |
| `US-189` | Qualify grouped discovery for the actual caller and final image | Agentic Browser | Complete | `011-grouped-trip-discovery/stories/003-qualify-grouped-discovery-and-final-image.md` |
| `US-190` | Close grouped-discovery review edge cases | Agentic Browser | Complete | `011-grouped-trip-discovery/stories/004-close-grouped-discovery-review-edges.md` |
| `US-191` | Close the price submission contract | Agentic Browser | Complete | `011-grouped-trip-discovery/stories/005-close-price-terminal-contract.md` |

### 012-trusted-inventory-reconciliation: Trusted Inventory Reconciliation

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-192` | Prove current-list coverage and retire absent reservations | Agentic Browser | Complete | `012-trusted-inventory-reconciliation/stories/001-prove-current-list-and-retire-absent.md` |
| `US-193` | Distinguish cancellations, replacements and unverified records | Agentic Browser | Complete | `012-trusted-inventory-reconciliation/stories/002-distinguish-cancellation-and-unverified-records.md` |
| `US-194` | Qualify trusted reconciliation for the affected caller | Agentic Browser | Complete | `012-trusted-inventory-reconciliation/stories/003-qualify-trusted-reconciliation.md` |

### 013-confirmation-booked-total: Confirmation Booked Total

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-226` | Record the confirmation total in its printed currency | Agentic Browser | Complete | `013-confirmation-booked-total/stories/001-record-confirmation-total-in-printed-currency.md` |
| `US-227` | Replace a stale saved total with the page-verified total | Agentic Browser | Complete | `013-confirmation-booked-total/stories/002-replace-saved-total-with-page-verified-total.md` |
| `US-228` | Qualify the confirmation total for the affected caller | Agentic Browser | Complete | `013-confirmation-booked-total/stories/003-qualify-confirmation-total-for-affected-caller.md` |

## 024-repository-streamlining

### 001-retired-runtime

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-178` | Remove retired mutation workflows | Maintenance | Complete | `001-retired-runtime/stories/001-remove-retired-mutation-workflows.md` |
| `US-179` | Remove legacy monitor scaffolding | Maintenance | Complete | `001-retired-runtime/stories/002-remove-legacy-monitor-scaffolding.md` |

### 002-shared-browser-and-tests

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-180` | Share browser runtime infrastructure | Maintenance | Complete | `002-shared-browser-and-tests/stories/001-share-browser-runtime-infrastructure.md` |
| `US-181` | Consolidate test support | Maintenance | Complete | `002-shared-browser-and-tests/stories/002-consolidate-test-support.md` |

### 003-lifecycle-and-branch-hygiene

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-182` | Align documentation and validation | Maintenance | Complete | `003-lifecycle-and-branch-hygiene/stories/001-align-documentation-and-validation.md` |
| `US-183` | Delete obsolete branches | Maintenance | Complete | `003-lifecycle-and-branch-hygiene/stories/002-delete-obsolete-branches.md` |

## Summary

| Intent | Units | Stories | Status |
|--------|-------|---------|--------|
| `001-booksaver-agent-mvp` | 5 | 16 | MVP complete (14/14 MVP stories); Unit 5 (extensibility) is post-MVP |
| `002-agentic-search-monitor` | 2 | 6 | Complete (bolts 006–007; 345 tests) |
| `003-telegram-interface` | 5 | 14 | Complete (bolts 008–012; all 14 stories US-023–036) |
| `004-production-hardening` | 1 | 6 | Complete (bolts 013–015; 641 tests after property availability correction) |
| `005-telegram-command-navigation` | 1 | 5 | Complete (bolts 016 and 018; 668 tests) |
| `006-telegram-booking-management` | 1 | 4 | Complete (bolt 017; 696 tests) |
| `007-telegram-on-demand-checks` | 1 | 5 | Complete (bolt 019; 713 tests) |
| `008-currency-aligned-price-checks` | 1 | 5 | Complete (bolt 020; 721 tests) |
| `009-invite-first-sharing` | 1 | 5 | Complete (bolt 021; 763 tests) |
| `010-telegram-privacy-boundaries` | 1 | 5 | Complete (bolt 022; 763 tests) |
| `011-post-rebook-monitoring` | 1 | 5 | Complete (bolt 023; 788 tests) |
| `012-per-user-booking-sessions` | 2 | 12 | Complete (bolts 024 and 026; 867 tests) |
| `013-authenticated-mobile-web-monitoring` | 1 | 6 | Complete (bolt 025; 867 tests) |
| `014-remote-auth-display-reliability` | 1 | 2 | Complete (bolt 027; 871 tests) |
| `015-authentication-boundary-hardening` | 2 | 4 | Complete (bolts 028–029; 883 tests) |
| `016-device-aware-remote-auth-viewer` | 2 | 9 | Complete (bolt 069; 1999 tests) |
| `017-current-rebook-opportunities` | 1 | 3 | Complete (bolt 032; 909 tests) |
| `018-conclusive-rebook-opportunity-lifecycle` | 1 | 3 | Complete (bolt 033; 937 tests) |
| `019-booking-account-synchronization` | 2 | 7 | Complete (bolts 034–036; 959 tests) |
| `020-randomized-daily-booking-checks` | 1 | 3 | Complete (bolt 037; 1038 tests) |
| `021-booking-browser-llm-recovery` | 2 | 8 | Complete (bolts 038–040; 1230 tests) |
| `022-adaptive-booking-browser-resilience` | 3 | 13 | Complete (bolts 041–049) |
| `023-replaceable-agentic-browser-executor` | 12 | 44 | Complete. Unit 005 (legacy price selector retirement, US-154, bolt 055) and bolt 052's live promotion were descoped on 2026-10-13 after Jev became the price method; see the requirements amendment |

| `024-repository-streamlining` | 3 | 6 | Complete locally (bolts 070–072) |

| `025-session-continuity-and-paste` | 4 | 9 | Complete |
| `026-jev-price-comparison` | 4 | 16 | Complete (bolts 084–089); Jev is the production price method since 2026-10-12; US-219's error-page reload is unobserved in production |
| `027-meal-plan-equivalence` | 2 | 6 | Complete (bolts 090–091); meal plan recorded per reservation and required of offers; descoped and unproven items in the requirements amendment of 2026-10-13 |

For intents 001–024, all 194 stories (190 complete; remaining stories retain the statuses above)
are assigned exactly once. Intents 025 and 026 add 9 complete and 12 planned stories respectively.
Intent 023 Unit013 adds US-226–228 (complete), assigned only to Bolt092.

## 025-session-continuity-and-paste

### 001-session-continuity

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-195` | Renew server-verified sessions | Reliability | Complete | `001-session-continuity/stories/001-renew-server-verified-session.md` |
| `US-196` | Schedule quiet background maintenance | Reliability | Complete | `001-session-continuity/stories/002-schedule-quiet-maintenance.md` |
| `US-197` | Qualify legacy recovery and session races | Reliability | Complete | `001-session-continuity/stories/003-qualify-session-recovery.md` |

### 002-remote-login-paste

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-198` | Paste on desktop and mobile | Reliability | Complete | `002-remote-login-paste/stories/001-paste-desktop-and-mobile.md` |
| `US-199` | Guard and qualify clipboard input | Reliability | Complete | `002-remote-login-paste/stories/002-guard-and-qualify-paste.md` |
| `US-200` | Seamless mobile paste | Reliability | Complete | `002-remote-login-paste/stories/003-seamless-mobile-paste.md` |

### 003-remote-login-resume

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-201` | Resume /connect after leaving for a code | Reliability | Complete | `003-remote-login-resume/stories/001-resume-connect-after-leaving.md` |

### 004-full-width-stream

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-202` | Full-width login stream on phones | Usability | Complete | `004-full-width-stream/stories/001-full-width-login-stream.md` |
| `US-203` | Touch presentation without a cursor, tablet-sized | Usability | Complete | `004-full-width-stream/stories/002-touch-presentation.md` |

## 026-jev-price-comparison

Paired Jev comparison ran 2026-10-01 to 2026-10-10 (82 pairs). Owner chose adoption on 2026-10-06: bolt 089 makes Jev the price method with the LLM path kept as rollback.

### 001-jev-price-executor

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-204` | Prove Jev price feasibility | Jev comparison | Complete | `001-jev-price-executor/stories/001-prove-jev-price-feasibility.md` |
| `US-205` | Access TypeSafe safely | Jev comparison | Complete | `001-jev-price-executor/stories/002-access-typesafe-safely.md` |
| `US-206` | Guard Jev browser decisions | Jev comparison | Complete | `001-jev-price-executor/stories/003-guard-jev-browser-decisions.md` |
| `US-207` | Extract complete Jev price evidence | Jev comparison | Complete | `001-jev-price-executor/stories/004-extract-complete-jev-price-evidence.md` |
| `US-208` | Account for Jev provider cost | Jev comparison | Complete | `001-jev-price-executor/stories/005-account-jev-provider-cost.md` |

### 002-paired-price-execution

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-209` | Pair every eligible price check | Jev comparison | Complete | `002-paired-price-execution/stories/001-pair-every-price-check.md` |
| `US-210` | Isolate pair state and recovery | Jev comparison | Complete | `002-paired-price-execution/stories/002-isolate-pair-state-and-recovery.md` |
| `US-211` | Bound pair resources | Jev comparison | Complete | `002-paired-price-execution/stories/003-bound-pair-resources.md` |
| `US-212` | Report two Telegram results | Jev comparison | Complete | `002-paired-price-execution/stories/004-report-two-telegram-results.md` |

### 003-price-comparison-qualification

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-213` | Analyze paired results | Jev comparison | Complete | `003-price-comparison-qualification/stories/001-analyze-paired-results.md` |
| `US-214` | Qualify paired price release | Jev comparison | Complete | `003-price-comparison-qualification/stories/002-qualify-paired-price-release.md` |
| `US-215` | Activate and roll back comparison | Jev comparison | Complete | `003-price-comparison-qualification/stories/003-activate-and-rollback-comparison.md` |

### 004-jev-price-promotion

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-216` | Price member-discounted rate cards | Jev comparison | Complete | `004-jev-price-promotion/stories/001-price-discounted-rate-cards.md` |
| `US-217` | Run Jev as the price method with the LLM path as rollback | Jev comparison | Complete | `004-jev-price-promotion/stories/002-run-jev-as-the-price-method.md` |
| `US-218` | Explain Jev runs that produce no price | Jev comparison | Complete | `004-jev-price-promotion/stories/003-explain-unobserved-jev-runs.md` |
| `US-219` | Recover from Booking.com's transient error page | Jev comparison | Complete | `004-jev-price-promotion/stories/004-recover-from-booking-error-page.md` |

## 027-meal-plan-equivalence

Meal plan as part of offer equivalence. Both releases are in production; descoped and unproven
items are listed in the requirements amendment of 2026-10-13.

### 001-reservation-meal-plan

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-220` | Record the reservation's meal plan | Meal plan | Complete | `001-reservation-meal-plan/stories/001-record-reservation-meal-plan.md` |
| `US-221` | Show the meal plan in /bookings | Meal plan | Complete | `001-reservation-meal-plan/stories/002-show-meal-plan-in-bookings.md` |

### 002-meal-aware-offers

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-222` | Read each offer's meal plan | Meal plan | Complete | `002-meal-aware-offers/stories/001-read-offer-meal-plans.md` |
| `US-223` | Exclude offers with a worse meal plan | Meal plan | Complete | `002-meal-aware-offers/stories/002-exclude-worse-meal-offers.md` |
| `US-224` | State meal plans in savings alerts | Meal plan | Complete | `002-meal-aware-offers/stories/003-state-meals-in-alerts.md` |
| `US-225` | Apply the meal rule to every price method | Meal plan | Complete | `002-meal-aware-offers/stories/004-apply-meal-rule-to-every-price-method.md` |

## 028-reservation-change-reconciliation

Accept code-read reservation changes, keep Jev on the booked currency, and report stalled monitoring. Released and verified in production 2026-11-03; unproven items are in the requirements amendment.

### 001-reservation-change-sync

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-233` | Accept code-read reservation changes | Reservation change | Complete | `001-reservation-change-sync/stories/001-accept-code-read-changes.md` |
| `US-234` | Clear stale facts and hold | Reservation change | Complete | `001-reservation-change-sync/stories/002-clear-stale-facts-and-hold.md` |
| `US-235` | Read the total under a conversion line | Reservation change | Complete | `001-reservation-change-sync/stories/003-read-total-under-conversion.md` |

### 002-jev-currency-pin

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-236` | Keep the Jev page in the booked currency | Reservation change | Complete | `002-jev-currency-pin/stories/001-pin-page-currency.md` |

### 003-monitoring-stall-notice

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-237` | Tell the user monitoring has stalled | Reservation change | Complete | `003-monitoring-stall-notice/stories/001-notify-stalled-monitoring.md` |
| `US-238` | Report recovery without repeats | Reservation change | Complete | `003-monitoring-stall-notice/stories/002-recover-without-repeats.md` |

### 004-codex-merge-gate

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-239` | Require the Codex review before merge | Merge gate | Complete | `004-codex-merge-gate/stories/001-require-codex-review.md` |

## 029-jev-reservation-facts

Jev selects and code proves booked totals and refund terms the code reader cannot read.

### 001-jev-reservation-facts

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-240` | Prove a Jev-selected booked total | Jev sync | Complete | `001-jev-reservation-facts/stories/001-prove-selected-total.md` |
| `US-241` | Prove Jev-selected refund terms | Jev sync | Complete | `001-jev-reservation-facts/stories/002-prove-selected-refund-terms.md` |
| `US-242` | Keep assisted syncs bounded and visible | Jev sync | Complete | `001-jev-reservation-facts/stories/003-bound-and-surface-assisted-syncs.md` |

## 030-jev-only-booksaver

Run BookSaver on Jev alone. Unit 1: Jev reads totals and refund terms; Claude removal units follow.

### 001-jev-reservation-reader

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-243` | Read totals and refund terms with Jev alone | Jev only | Complete | `001-jev-reservation-reader/stories/001-read-with-jev-alone.md` |
| `US-244` | Remove the code price and refund parsing | Jev only | Complete | `001-jev-reservation-reader/stories/002-remove-code-price-and-refund-parsing.md` |
| `US-245` | Keep failures visible without notices | Jev only | Complete | `001-jev-reservation-reader/stories/003-keep-failures-visible.md` |

### 002-no-anthropic-key

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-246` | Route every user to Jev | Jev only | Complete | `002-no-anthropic-key/stories/001-route-everyone-to-jev.md` |
| `US-247` | Drop the Claude discovery fallback | Jev only | Complete | `002-no-anthropic-key/stories/002-drop-claude-discovery-fallback.md` |
| `US-248` | Start without the Anthropic key | Jev only | Complete | `002-no-anthropic-key/stories/003-start-without-anthropic-key.md` |

### 003-delete-claude-code

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-249` | Move shared helpers out of Claude modules | Jev only | Complete | `003-delete-claude-code/stories/001-extract-shared-helpers.md` |
| `US-250` | Delete the Claude-only code | Jev only | Complete | `003-delete-claude-code/stories/002-delete-claude-only-code.md` |

### 004-claude-data-config-docs

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-251` | Drop the Claude tables | Jev only | Complete | `004-claude-data-config-docs/stories/001-drop-claude-tables.md` |
| `US-252` | Retire the Claude config keys | Jev only | Complete | `004-claude-data-config-docs/stories/002-retire-claude-config.md` |
| `US-253` | Update docs and close the issues | Jev only | Complete | `004-claude-data-config-docs/stories/003-update-docs-and-issues.md` |

## 031-cancelled-card-trip-count

A trip with a cancelled card can be verified.

### 001-trip-count-ignores-cancelled

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-254` | Verify a trip that contains a cancelled card | Account sync | Complete | `001-trip-count-ignores-cancelled/stories/001-verify-trip-with-cancelled-card.md` |

## 032-jev-no-availability

"No availability for your dates" is a conclusive result.

### 001-no-availability-is-conclusive

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-255` | Record "no availability for your dates" as conclusive | Jev price | Complete | `001-no-availability-is-conclusive/stories/001-record-no-availability.md` |

## 033-jev-reads-room-type

Jev reads the booked room type; agreed totals are not dropped.

### 001-jev-reads-room-type

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-256` | Jev reads the room type and agreed totals count | Jev sync | Complete | `001-jev-reads-room-type/stories/001-jev-reads-room-type.md` |

## 034-jev-reads-reservation-facts

Jev reads the booked party, meals and (when needed) dates.

### 001-jev-reads-party-meals-dates

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-257` | Jev reads the booked party, meals and missing dates | Jev sync | Complete (release A; releases B and C are outside intent 034) | `001-jev-reads-party-meals-dates/stories/001-jev-reads-party-meals-dates.md` |

## 035-jev-judges-price-offers

Jev judges the room, hotel, meals, refund and taxes of price offers.

### 001-jev-judges-room-and-rate-terms

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-258` | Jev judges the booked room and each rate's terms | Jev price | Complete | `001-jev-judges-room-and-rate-terms/stories/001-jev-judges-room-and-rate-terms.md` |
| `US-261` | A cheaper same-or-better room counts as a saving | Jev price | Complete | `001-jev-judges-room-and-rate-terms/stories/002-same-or-better-room.md` |

## 036-per-user-limits

Per-user check limit sized for real bookings; Jev daily cap per user, not shared.

### 001-per-user-jev-cap

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-259` | Each user has their own Jev daily cap and a check limit that fits their bookings | Limits | Complete | `001-per-user-jev-cap/stories/001-per-user-jev-cap.md` |

### 002-remove-booking-cap

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-260` | Remove the booking cap that was never enforced | Limits | Complete | `002-remove-booking-cap/stories/001-remove-booking-cap.md` |

## 037-jev-classifies-trip-cards

Jev classifies trip cards during discovery.

### 001-jev-classifies-trip-cards

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-262` | Jev classifies trip cards | Jev sync | Complete | `001-jev-classifies-trip-cards/stories/001-jev-classifies-trip-cards.md` |

## 038-booking-currency

Bookings are stored and checked in the currency they were made in.

### 001-total-in-booking-currency

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-263` | The booked total is read in the booking's currency | Jev sync | Complete | `001-total-in-booking-currency/stories/001-total-in-booking-currency.md` |

## 039-minimum-saving

A saving alert needs at least 5 in the booking's currency.

### 001-minimum-saving

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-264` | No alert for a saving under 5 in the booking currency | Alerts | Complete | `001-minimum-saving/stories/001-minimum-saving.md` |

## 040-legible-reports

Accurate, legible reports for users.

### 001-legible-reports

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-265` | A passed free-cancellation date is read as ended | Jev sync | Complete | `001-legible-reports/stories/001-cancellation-ended.md` |
| `US-266` | /bookings and /savings are legible | Telegram | Complete | `001-legible-reports/stories/002-bookings-and-savings.md` |
| `US-267` | /checks, /checknow and the alert speak plainly | Telegram | Complete | `001-legible-reports/stories/003-checks-and-alert.md` |

## 041-desktop-price-trial

One-week silent desktop price trial (GitHub issue #7).

### 001-desktop-price-trial

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-268` | A desktop profile reads a Booking.com price | Trial | Complete | `001-desktop-price-trial/stories/001-desktop-profile-reads-prices.md` |
| `US-269` | Trial users get a silent desktop reading after each scheduled slot | Trial | Complete | `001-desktop-price-trial/stories/002-silent-desktop-readings.md` |
| `US-270` | The desktop price trial is removed | Trial | Complete | `001-desktop-price-trial/stories/003-retire-the-trial.md` |

## 042-home-server-migration

Move BookSaver production from the VPS to the owner's home server.

### 001-home-server-host

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-271` | The server stays up with the lid closed and recovers by itself | Home server | Complete | `001-home-server-host/stories/001-stays-up-and-recovers.md` |
| `US-272` | The owner administers the server from anywhere without an open port | Home server | Complete | `001-home-server-host/stories/002-private-admin-access.md` |
| `US-273` | Containers start unattended behind one front door | Home server | Complete | `001-home-server-host/stories/003-containers-start-unattended.md` |

### 002-booksaver-on-home-server

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-274` | BookSaver runs natively on ARM64 | Home server | Complete | `002-booksaver-on-home-server/stories/001-runs-natively-on-arm64.md` |
| `US-275` | Users reach the login page through Funnel and Caddy | Home server | Complete | `002-booksaver-on-home-server/stories/002-login-page-through-funnel.md` |
| `US-280` | The session check recognises Booking.com's sign-out answer as served at home | Home server | Complete | `002-booksaver-on-home-server/stories/003-session-check-reads-home-signout.md` |
| `US-281` | The login page reconnects after the user switches apps | Home server | Complete | `002-booksaver-on-home-server/stories/004-login-survives-app-switch.md` |

### 003-backup-and-liveness

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-276` | A bad command or a dead VM disk loses at most a day of data | Home server | Complete | `003-backup-and-liveness/stories/001-encrypted-off-site-backup.md` |
| `US-277` | The owner is alerted when the server goes dark | Home server | Complete | `003-backup-and-liveness/stories/002-alert-when-dark.md` |
| `US-282` | healthchecks.io tells the owner when the server goes dark | Home server | Complete | `003-backup-and-liveness/stories/003-healthchecks-dead-man.md` |

### 004-cutover

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-278` | BookSaver is rehearsed at home on a copy of production | Home server | Complete | `004-cutover/stories/001-rehearsal-on-a-copy.md` |
| `US-279` | Production moves home with the VPS held as rollback | Home server | Complete | `004-cutover/stories/002-cutover-with-rollback.md` |

## 043-isolated-login-browser

Run the `/connect` login browser in its own container with no secrets or data (issue #6).

### 001-isolated-login-browser

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-283` | The login browser runs in a fresh, locked-down container with nothing to steal | Login isolation | Complete | `001-isolated-login-browser/stories/001-fresh-locked-down-login-container.md` |
| `US-284` | The daemon drives the remote login browser and pulls only cookies | Login isolation | Complete | `001-isolated-login-browser/stories/002-daemon-drives-remote-login-browser.md` |
| `US-285` | Only the daemon's own browser decides that a login worked | Login isolation | Complete | `001-isolated-login-browser/stories/003-daemon-decides-login-success.md` |

## 044-car-rental-checks

Monitor Booking.com car rentals like hotels: sync, signed-in checks, car equivalence, alerts (GitHub issue #1; supersedes US-016).

### 001-car-reservation-sync

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-286` | Car pages load signed in | Car rental | Complete | `001-car-reservation-sync/stories/001-car-pages-load-signed-in.md` |
| `US-287` | A car rental is stored as a booking | Car rental | Complete | `001-car-reservation-sync/stories/002-car-rental-is-a-booking.md` |
| `US-288` | Account sync reads upcoming car rentals | Car rental | Complete | `001-car-reservation-sync/stories/003-sync-reads-car-rentals.md` |
| `US-289` | `/bookings` and the CLI list show cars | Car rental | Complete | `001-car-reservation-sync/stories/004-bookings-list-shows-cars.md` |

### 002-car-price-check

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-290` | The car search opens at the booked rental in the booked currency | Car rental | Complete | `002-car-price-check/stories/001-search-opens-at-booked-rental.md` |
| `US-291` | Jev picks matching cars and code proves the deal price | Car rental | Complete | `002-car-price-check/stories/002-jev-picks-code-proves-deal.md` |
| `US-292` | Car equivalence rules decide a saving | Car rental | Complete | `002-car-price-check/stories/003-car-equivalence-rules.md` |

### 003-car-alerts-and-surfaces

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-293` | Car savings alert tells the user to review it in Booking.com | Car rental | Complete | `003-car-alerts-and-surfaces/stories/001-car-savings-alert.md` |
| `US-294` | Checks, savings, `/checknow` and notices name the car | Car rental | Complete | `003-car-alerts-and-surfaces/stories/002-commands-and-notices-show-cars.md` |

## 045-reliable-mobile-paste

A paste from a phone arrives whole in Booking.com's code boxes, and a dropped paste says so.

### 001-reliable-mobile-paste

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-295` | A pasted code arrives whole, and a dropped paste says so | Remote login paste | Complete | `001-reliable-mobile-paste/stories/001-paste-arrives-whole.md` |

## 046-owner-stall-alerts

The owner gets a content-free Telegram line when another user's monitoring stalls or recovers.

### 001-owner-stall-alerts

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-296` | The owner hears when another user's monitoring stalls or recovers | Owner alerts | Complete | `001-owner-stall-alerts/stories/001-owner-hears-of-stalls.md` |

## 047-login-worker-liveness

The login worker cannot be jammed, and the owner is told when it did not recycle (follow-up to 043, issue #6).

### 001-login-worker-liveness

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-297` | A half-sent request cannot jam the login worker | Login isolation | Complete | `001-login-worker-liveness/stories/001-worker-cannot-be-jammed.md` |
| `US-298` | The owner is told when the login worker did not recycle | Login isolation | Complete | `001-login-worker-liveness/stories/002-owner-told-when-worker-stuck.md` |

## 048-maintenance-closeout

Close out loose ends before maintenance mode (records, stranded evidence, docs, retired Jev comparison, hygiene).

### 001-records-closeout

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-299` | Every shipped piece of work is closed in the records | Maintenance | Complete | `001-records-closeout/stories/001-shipped-work-closed.md` |
| `US-300` | Release evidence left outside main is merged | Maintenance | Complete | `001-records-closeout/stories/002-stranded-evidence-merged.md` |
| `US-301` | The README and deployment docs describe what runs today | Maintenance | Complete | `001-records-closeout/stories/003-docs-match-today.md` |

### 002-retire-jev-comparison

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-302` | The retired Jev comparison is removed from code, config and database | Maintenance | Complete | `002-retire-jev-comparison/stories/001-comparison-removed.md` |
| `US-303` | The repository is tidy and watched for vulnerable dependencies | Maintenance | Complete | `002-retire-jev-comparison/stories/002-repository-hygiene.md` |

## 049-final-readme-accuracy

Make the README accurate before the project goes quiet (hosts, retired paired mode, Jev is a model).

### 001-readme-accuracy

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-304` | README describes the shipped system accurately | Maintenance | Complete | `001-readme-accuracy/stories/001-readme-accurate.md` |

## 050-install-and-docs-accuracy

Give the root install the isolated login container and correct stale README and adjacent text.

### 001-install-and-docs-accuracy

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-305` | The recommended install runs the /connect login browser in its own container | Maintenance | Complete | `001-install-and-docs-accuracy/stories/001-root-install-isolated-login.md` |
| `US-306` | The README matches the shipped code | Maintenance | Complete | `001-install-and-docs-accuracy/stories/002-readme-matches-code.md` |
| `US-307` | Stale text outside the README is corrected | Maintenance | Complete | `001-install-and-docs-accuracy/stories/003-stale-text-corrected.md` |

## 051-car-offer-coverage

### 001-car-offer-coverage

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-308` | Check terminal alternatives | Car | Complete | `001-car-offer-coverage/stories/001-terminal-alternatives.md` |
| `US-309` | Explain car decisions | Car | Complete | `001-car-offer-coverage/stories/002-car-diagnostics.md` |
| `US-310` | Verify discounted totals | Car | Complete | `001-car-offer-coverage/stories/003-final-price.md` |
| `US-311` | Separate terminal alerts from savings | Car | Complete | `001-car-offer-coverage/stories/004-alternative-alerts.md` |

## 052-grouped-inventory-recovery

### 001-grouped-inventory-recovery

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-312` | Read fresh car evidence | Inventory | Complete | `001-grouped-inventory-recovery/stories/001-fresh-car-evidence.md` |
| `US-313` | Continue on a verified trip | Inventory | Complete | `001-grouped-inventory-recovery/stories/002-verified-continuation.md` |

## 053-car-deal-price

### 001-car-deal-price

| Story | Title | Tag | Status | File |
|-------|-------|-----|--------|------|
| `US-322` | Verify stable car deal totals | Car | Complete | `001-car-deal-price/stories/001-stable-price.md` |
| `US-323` | Explain unread car deals | Car | Complete | `001-car-deal-price/stories/002-unread-evidence.md` |

## 054-monitoring-recovery

### 001-monitoring-recovery

| Story | Title | Tag | Status | File |
|---|---|---|---|---|
| `US-332` | Preserve verified savings | Monitoring | Complete | `001-monitoring-recovery/stories/001-market-evidence.md` |
| `US-333` | Account for every monitored reservation | Monitoring | Complete | `001-monitoring-recovery/stories/002-slot-coverage.md` |
| `US-334` | Report genuine recovery | Monitoring | Complete | `001-monitoring-recovery/stories/003-stall-recovery.md` |
| `US-335` | Retry transient failures within daily limits | Monitoring | Complete | `001-monitoring-recovery/stories/004-bounded-retries.md` |

## 055-price-check-reliability

### 001-price-check-reliability

| Story | Title | Tag | Status | File |
|---|---|---|---|---|
| `US-336` | Compare prices shown without tax | Monitoring | In progress | `001-price-check-reliability/stories/001-stated-taxes.md` |
| `US-337` | Give every booking its own allowance | Monitoring | In progress | `001-price-check-reliability/stories/002-own-allowance.md` |
| `US-338` | Recognise a cancelled car rental | Inventory | In progress | `001-price-check-reliability/stories/003-cancelled-rental.md` |
| `US-339` | Alert only on lasting problems | Monitoring | In progress | `001-price-check-reliability/stories/004-lasting-problems.md` |
