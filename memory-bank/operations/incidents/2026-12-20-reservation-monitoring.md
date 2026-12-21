# Incomplete reservation checks and unread rental prices

## Release readiness

The owner approved implementation of intents 052–054 and a controlled staging
investigation. The integrated candidate is based on `a8e9a8b`. As of
2026-12-21T01:50:32Z the production daemon was healthy on the prior image, the login
worker answered its health check, and production SQLite remained at version 28.
No release or production replay was performed.

## Evidence and changes

- The first two scheduled scans on December 20 UTC read five then three of seven
  eligible reservations. The reader reported missing car data and then a failed
  hotel navigation. Two subsequent scans found all seven while car prices still
  failed. The original timing and page contents are unknown.
- [Bolt 133](../../bolts/133-grouped-inventory-recovery/test-walkthrough.md)
  isolates missing details, checks fresh car data and requires a verified return to
  the same trip. A skipped detail blocks absence-based reconciliation.
- [Bolt 134](../../bolts/134-car-deal-price/staging-investigation.md)
  verifies stable deal totals and the observed mobile USD payment and EUR display
  layout. The separate clipping defect could produce a false saving in a synthetic
  replay. There is no evidence that a clipped price triggered a real alert.
- [Bolt 135](../../bolts/135-monitoring-recovery/test-walkthrough.md)
  separates ambiguous evidence from confirmed negatives and records individual
  reservation outcomes. A transient failure can trigger up to two additional
  batches per user per UTC day, subject to the existing limits and regular slots.
  The integrated admin view counts same-day history before the first admission on
  upgrade and correctly reports the UTC reset.

## Isolated staging results

A disposable Linux container ran candidate modules over the installed dependencies.
The source connection was read-only. Session material stayed on the host. All
staging persistence was temporary, with no production mount, notifications or
booking actions. No application services were restarted. Probe containers were
removed. Staging cost was accounted for separately during probe admission.

The first inventory attempt stopped after one hotel. A diagnostic repeat showed the
same trip, reservation links, labels, counts and rendered card text after return.
A link outside the recognized inventory changed URL. The integrated comparison
requires exact inventory membership and compares auxiliary card text with duplicate
counts preserved. Auxiliary URLs grant no navigation authority. Regression tests
reject changed identities, changed status and added or removed cards.

A fresh sync then saved five eligible hotels and two eligible rentals in an empty
schema 29 database. All seven amounts and currencies matched the corresponding
monitoring baselines. This checks saved reservation totals. It does not establish
live hotel availability or tax-inclusive market prices.

The final integrated price replay repeated both car searches after parser cleanup.
The 32-card search validated three exact-desk offers. The 48-card search validated
one exact-desk offer and one terminal alternative. Every validated offer matched
the booking currency. These observations do not guarantee savings. Terminal
alternatives remain separate. The checks exercised the admitted deal pages within
the existing limits.

The original seven price probes used 14 Jev calls. Three inventory runs used 20
calls and two final price checks used four. Total measured staging cost across
all probes was 5,364,156 nano-USD. No staging entries were added to production.

## Integrated checks and release conditions

- 3,003 local tests passed. The Linux-only worker cleanup test passed in the
  network-disabled Linux run alongside 242 other tests with the integrated source.
- Ruff, mypy across 124 source files, CLI help, 16 validator tests and AI-DLC
  validation passed. The 471 existing framework warnings remained.
- A synthetic populated version 28 database with two users, eight bookings,
  existing notices, savings, history, traces and planned slots upgraded to 29.
  On upgrade and reopen, all original values matched, integrity was OK and no
  foreign key violations were found.
- Before a release, obtain authorization, review the final PR head and run the
  repository merge gate. Build the reviewed source and verify the candidate image.
  Use the [home server runbook](../home-server-runbook.md) and the
  [schema 29 backup and rollback procedure](../../bolts/135-monitoring-recovery/migration.md).
  Verify daemon health, login worker, logs, ports, database integrity and actual
  check outcomes after cutover. A rollback requires the matching backup and
  application. An older reader cannot interpret every new failure code.
