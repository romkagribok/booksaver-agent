"""Durable per-reservation coverage and bounded follow-ups (ADR-075)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from booksaver.domain.account_sync import SynchronizationFailureCode, SynchronizationReport
from booksaver.domain.check_result import CheckResult, FailureCode
from booksaver.domain.schedule import ScheduleSettings, SlotIdentity

from .sqlite_store import SqliteStore


class SqliteCheckCounter:
    """Reserve before dispatch, including manual checks. Seed from v28 history once."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def snapshot(self) -> dict[int, int]:
        # On upgrade the admin view and planner can run before the first admission.
        # Use the same history floor as try_increment until a durable count exists.
        day = datetime.now(UTC).date().isoformat()
        with SqliteStore(self._path) as store:
            return dict(
                store.conn.execute(
                    """SELECT user_id, checks FROM daily_check_counts WHERE day = :day
                       UNION ALL
                       SELECT b.user_id, COUNT(*) FROM bookings b
                       JOIN check_history h ON h.booking_id=b.booking_id
                       WHERE h.checked_at>=:day AND h.failure_code IS NOT :skip
                         AND NOT EXISTS (SELECT 1 FROM daily_check_counts d
                                         WHERE d.user_id=b.user_id AND d.day=:day)
                       GROUP BY b.user_id""",
                    {"day": day, "skip": FailureCode.USER_CHECK_LIMIT_REACHED.value},
                )
            )

    def try_increment(self, key: int, limit: int) -> bool:
        day = datetime.now(UTC).date().isoformat()
        with SqliteStore(self._path) as store:
            conn = store.conn
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                if not conn.execute(
                    "SELECT 1 FROM daily_check_counts WHERE user_id=? AND day=?", (key, day)
                ).fetchone():
                    conn.execute(
                        """INSERT INTO daily_check_counts(user_id, day, checks)
                           SELECT ?, ?, COUNT(*) FROM check_history h
                           JOIN bookings b ON b.booking_id=h.booking_id
                           WHERE b.user_id=? AND h.checked_at >= ?
                             AND h.failure_code IS NOT ?""",
                        (key, day, key, day, FailureCode.USER_CHECK_LIMIT_REACHED.value),
                    )
                return (
                    conn.execute(
                        "UPDATE daily_check_counts SET checks=checks+1 "
                        "WHERE user_id=? AND day=? AND checks<? AND EXISTS "
                        "(SELECT 1 FROM users WHERE user_id=? AND access_state='active')",
                        (key, day, limit, key),
                    ).rowcount
                    == 1
                )


_RETRYABLE = frozenset(
    {
        FailureCode.OFFER_UNVERIFIED,
        FailureCode.EXTRACTION_FAILED,
        FailureCode.TIMEOUT,
        FailureCode.TIME_LIMIT,
        FailureCode.PROVIDER_UNAVAILABLE,
        FailureCode.NAVIGATION_ERROR,
        FailureCode.OBSERVATION_UNAVAILABLE,
        FailureCode.INFRASTRUCTURE_FAILURE,
    }
)
_SYNC_RETRYABLE = frozenset(
    {
        None,
        SynchronizationFailureCode.NAVIGATION_FAILED,
        SynchronizationFailureCode.PAGINATION_INCOMPLETE,
        SynchronizationFailureCode.EXTRACTION_AMBIGUOUS,
    }
)


@dataclass(frozen=True)
class MonitoringBatch:
    id: int
    user_id: int
    retry_number: int


class MonitoringBatches:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def start_regular(self, identity: SlotIdentity, now: datetime) -> None:
        """Called inside the regular slot claim. A new slot supersedes any follow-up."""
        self.conn.execute(
            "UPDATE monitoring_batches SET retry_at=NULL WHERE user_id=? AND retry_at IS NOT NULL",
            (identity.user_id,),
        )
        cursor = self.conn.execute(
            """INSERT INTO monitoring_batches(user_id,slot_day,ordinal,started_at,retry_number)
               VALUES (?,?,?,?,0)""",
            (
                identity.user_id,
                identity.schedule_date.isoformat(),
                identity.ordinal,
                now.isoformat(),
            ),
        )
        assert cursor.lastrowid is not None
        self._snapshot(MonitoringBatch(cursor.lastrowid, identity.user_id, 0))

    def regular(self, identity: SlotIdentity) -> MonitoringBatch:
        row = self.conn.execute(
            "SELECT id FROM monitoring_batches WHERE user_id=? AND slot_day=? AND ordinal=? "
            "AND retry_number=0",
            (identity.user_id, identity.schedule_date.isoformat(), identity.ordinal),
        ).fetchone()
        return MonitoringBatch(row[0], identity.user_id, 0)

    def _snapshot(self, batch: MonitoringBatch) -> None:
        self.conn.execute(
            """INSERT OR IGNORE INTO monitoring_outcomes
               (batch_id,user_id,reservation_id,revision,booking_id,disposition)
               SELECT ?,user_id,account_reservation_id,snapshot_revision,monitoring_booking_id,
                      'interrupted'
               FROM account_reservations WHERE user_id=? AND remote_lifecycle='upcoming'""",
            (batch.id, batch.user_id),
        )

    def synchronize(
        self,
        batch: MonitoringBatch,
        report: SynchronizationReport,
        *,
        agentic: bool,
    ) -> set[str]:
        """Only exact-run, still eligible positives can become dispatch targets."""
        with self.conn:
            self.conn.execute(
                "UPDATE monitoring_batches SET run_id=? WHERE id=?", (report.run_id, batch.id)
            )
            if not batch.retry_number:
                self._snapshot(batch)
            metrics = self.conn.execute(
                "SELECT terminal_status, safety_codes_json FROM agentic_inventory_executions "
                "WHERE run_id=? AND user_id=?",
                (report.run_id, batch.user_id),
            ).fetchone()
            retryable = (
                agentic
                and report.failure_code in _SYNC_RETRYABLE
                and metrics is not None
                and metrics[1] == "[]"
                and metrics[0] in {"observed", "timeout", "provider_failure", "unavailable"}
            )
            targets: set[str] = set()
            rows = self.conn.execute(
                """SELECT o.reservation_id,o.revision,o.booking_id,r.snapshot_revision,
                          r.monitoring_booking_id,r.last_sync_run_id,r.remote_lifecycle,
                          r.eligibility_status
                   FROM monitoring_outcomes o JOIN account_reservations r
                     ON r.account_reservation_id=o.reservation_id AND r.user_id=o.user_id
                   WHERE o.batch_id=?""",
                (batch.id,),
            ).fetchall()
            for key, old_rev, old_booking, rev, booking, run, lifecycle, eligible in rows:
                if lifecycle != "upcoming":
                    state = "retired"
                elif batch.retry_number and (old_rev != rev or old_booking != booking):
                    state = "superseded"
                elif eligible != "eligible" or not booking:
                    state = "held"
                elif run != report.run_id or (not agentic and not report.succeeded):
                    state = "unseen"
                else:
                    targets.add(booking)
                    state = "interrupted"  # Replace only after an explicit outcome.
                self.conn.execute(
                    """UPDATE monitoring_outcomes SET revision=?, booking_id=?, disposition=?,
                       reason=?,retryable=? WHERE batch_id=? AND reservation_id=?""",
                    (
                        rev,
                        booking,
                        state,
                        report.failure_code.value
                        if state == "unseen" and report.failure_code
                        else None,
                        state == "unseen" and retryable,
                        batch.id,
                        key,
                    ),
                )
            return targets

    def record(self, batch: MonitoringBatch, result: CheckResult) -> None:
        code = result.failure_reason.code if result.failure_reason else None
        if code is None:
            state = "verified"
        elif code in (FailureCode.NO_AVAILABILITY, FailureCode.NO_EQUIVALENT_OFFER):
            state = code.value
        elif code in (
            FailureCode.USER_CHECK_LIMIT_REACHED,
            FailureCode.BUDGET_EXCEEDED,
            FailureCode.DAILY_COST_LIMIT,
        ):
            state = "limited"
        elif code in (FailureCode.OFFER_UNVERIFIED, FailureCode.EXTRACTION_FAILED):
            state = "unverifiable"
        else:
            state = "failed"
        with self.conn:
            self.conn.execute(
                """UPDATE monitoring_outcomes SET disposition=?, reason=?, check_id=?, retryable=?
                   WHERE batch_id=? AND user_id=? AND booking_id=?""",
                (
                    state,
                    code.value if code else None,
                    result.check_id,
                    code in _RETRYABLE,
                    batch.id,
                    batch.user_id,
                    result.booking_id,
                ),
            )

    def _count(self, user_id: int, now: datetime) -> int:
        return int(
            self.conn.execute(
                "SELECT COUNT(*) FROM monitoring_batches WHERE user_id=? AND retry_number>0 "
                "AND started_at>=?",
                (user_id, now.date().isoformat()),
            ).fetchone()[0]
        )

    def finish(self, batch: MonitoringBatch, now: datetime, settings: ScheduleSettings) -> None:
        count = self._count(batch.user_id, now)
        delay = max(settings.minimum_spacing, timedelta(hours=2 if count == 0 else 4))
        due = now + delay
        with self.conn:
            self.conn.execute(
                """UPDATE monitoring_batches SET finished_at=?,
                   retry_at=CASE WHEN substr(started_at,1,10)=? AND EXISTS
                     (SELECT 1 FROM monitoring_outcomes WHERE batch_id=? AND retryable=1)
                     THEN ? END WHERE id=? AND finished_at IS NULL""",
                (
                    now.isoformat(),
                    due.date().isoformat(),
                    batch.id,
                    due.isoformat() if count < 2 else None,
                    batch.id,
                ),
            )

    def next_retry(self) -> datetime | None:
        value = self.conn.execute("SELECT MIN(retry_at) FROM monitoring_batches").fetchone()[0]
        return datetime.fromisoformat(value) if value else None

    def claim_retry(
        self,
        now: datetime,
        settings: ScheduleSettings,
        *,
        max_checks: int,
        max_cost: int,
        job_duration: timedelta,
    ) -> MonitoringBatch | None:
        """Consume one due request once, after acquiring the shared execution gate."""
        day = now.date().isoformat()
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            row = self.conn.execute(
                "SELECT * FROM monitoring_batches WHERE retry_at<=? ORDER BY retry_at,id LIMIT 1",
                (now.isoformat(),),
            ).fetchone()
            if row is None:
                return None
            self.conn.execute(
                "UPDATE monitoring_batches SET retry_at=NULL WHERE id=?", (row["id"],)
            )
            user = row["user_id"]
            count = self._count(user, now)
            if (
                row["started_at"][:10] != day
                or (now + job_duration).date() != now.date()
                or count >= 2
            ):
                return None
            # Do not steal a regular opportunity or compress the configured spacing.
            if self.conn.execute(
                """SELECT 1 FROM scheduled_check_slots WHERE status='running'
                   OR (status='planned' AND planned_at<=?)
                   OR (user_id=? AND planned_at>? AND planned_at<?)""",
                (
                    (now + job_duration).isoformat(),
                    user,
                    row["started_at"],
                    (now + settings.minimum_spacing).isoformat(),
                ),
            ).fetchone():
                return None
            if not self.conn.execute(
                """SELECT 1 FROM users WHERE user_id=? AND access_state='active'
                   AND COALESCE((SELECT checks FROM daily_check_counts
                                 WHERE user_id=? AND day=?),0) < ?
                   AND (SELECT COALESCE(SUM(cost_nano_usd),0) FROM jev_price_runs
                        WHERE user_id=? AND created_at>=?) < ?""",
                (user, user, day, max_checks, user, day, max_cost),
            ).fetchone():
                return None
            targets = self.conn.execute(
                """SELECT o.reservation_id,o.revision,o.booking_id
                   FROM monitoring_outcomes o JOIN account_reservations r
                     ON r.user_id=o.user_id AND r.account_reservation_id=o.reservation_id
                    AND r.snapshot_revision=o.revision AND r.monitoring_booking_id=o.booking_id
                   JOIN bookings b ON b.booking_id=o.booking_id AND b.user_id=o.user_id
                   WHERE o.batch_id=? AND o.retryable=1 AND b.status='active'
                     AND r.remote_lifecycle='upcoming' AND r.eligibility_status='eligible'
                     AND r.check_out>? AND NOT EXISTS (
                       SELECT 1 FROM check_history h WHERE h.booking_id=o.booking_id
                        AND h.checked_at>=? AND (h.outcome='success' OR
                            h.failure_code IN ('no_equivalent_offer','no_availability')))""",
                (row["id"], day, row["started_at"]),
            ).fetchall()
            if not targets:
                return None
            cursor = self.conn.execute(
                """INSERT INTO monitoring_batches(user_id,slot_day,ordinal,started_at,retry_number)
                   VALUES (?,?,?,?,?)""",
                (user, row["slot_day"], row["ordinal"], now.isoformat(), count + 1),
            )
            assert cursor.lastrowid is not None
            self.conn.executemany(
                """INSERT INTO monitoring_outcomes
                   (batch_id,user_id,reservation_id,revision,booking_id,disposition)
                   VALUES (?,?,?,?,?,'interrupted')""",
                [(cursor.lastrowid, user, *target) for target in targets],
            )
            return MonitoringBatch(cursor.lastrowid, user, count + 1)
