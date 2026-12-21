# Schema 29 upgrade and rollback

## Before an authorized upgrade

Stop the single writer. Make a private, consistent SQLite backup with the SQLite backup
API or a clean shutdown and checkpoint. Preserve the matching release and session vault.
Verify the backup opens and passes integrity and foreign-key checks. Keep copies local.

## What changes

Opening an existing database records version 29 and adds a nullable reservation revision
to check history plus three tables for daily check counts, monitoring batches and outcomes.
Fresh installs create that shape directly. No booking, history, notice, Jev ledger or
savings rows are rewritten. Legacy negatives cannot recover a notice or revive old
savings. Legacy conclusive timestamps can finish their original 24-hour countdown.
On the first check admission each UTC day, same-day history excluding explicit daily
limit skips seeds the counter. Pre-upgrade attempts without a history row cannot be
reconstructed. New reservations of allowance persist before browser dispatch.

## Verification

On a private copy, verify version 29 and unchanged existing row counts before a live run.
Check integrity, foreign keys, owner isolation and the next regular slots. After an
authorized run, inspect scoped disposition counts and daily admission totals. Verify
that one restart leaves completed work and daily costs intact. Batch records follow
schedule retention. Purging an invitee deletes their coverage and counters.

## Rollback

Stop the writer. Retain a protected copy of the newer database for reconciliation. Restore
the verified pre-upgrade database with its matching application version and vault. Never
run v28 against v29 history because it cannot decode the new failure codes. Use a clean
database location without mismatched WAL or SHM files. Verify integrity and owner access
before resuming. A restore discards later history, notices, sessions and accounting.
Reconcile post-backup activity before enabling sends or checks. If daily allowance cannot
be established, keep checks paused until the next UTC day.
