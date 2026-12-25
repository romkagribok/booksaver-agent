"""Durable stall notices and the facts needed to evaluate them, scoped to one user."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import date, datetime

from booksaver.domain.account_sync import EligibilityReason, EligibilityStatus
from booksaver.domain.car_rental import CarFacts
from booksaver.domain.check_result import CheckOutcome, FailureCode
from booksaver.domain.monitoring_stall import MonitoredReservation, StallReason
from booksaver.infrastructure.persistence.sqlite_store import SqliteStore


def _sync_blocks_checks(sync: Sequence[object] | None, observed_in_run: object) -> bool:
    """Whether the latest sync stops this reservation's check, as the scheduled run decides it."""
    if sync is None or sync[1] == "complete":
        return False
    if sync[1] != "incomplete":
        return True
    # An incomplete agentic sync still checks what it positively observed; other syncs do not.
    return not sync[2] or observed_in_run != sync[0]


class SqliteMonitoringStallRepository:
    def __init__(self, store: SqliteStore) -> None:
        self._conn = store.conn

    def list_upcoming(self, user_id: int, today: date) -> tuple[MonitoredReservation, ...]:
        sync = self._conn.execute(
            "SELECT s.run_id, s.completeness, "
            "EXISTS (SELECT 1 FROM agentic_inventory_executions e "
            "WHERE e.run_id = s.run_id AND e.user_id = s.user_id) "
            "FROM booking_sync_runs s WHERE s.user_id = ? "
            "ORDER BY s.started_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        rows = self._conn.execute(
            """
            SELECT r.account_reservation_id, r.property_name, r.eligibility_status,
                   r.eligibility_reasons, r.first_observed_at, r.last_sync_run_id,
                   h.checked_at, r.car_facts, h.failure_code,
                   (SELECT l.failure_code FROM check_history l
                     WHERE l.booking_id=r.monitoring_booking_id
                       AND l.reservation_revision=r.snapshot_revision
                     ORDER BY l.checked_at DESC,l.id DESC LIMIT 1),
                   (SELECT MAX(old.checked_at) FROM check_history old
                     WHERE old.booking_id=r.monitoring_booking_id
                       AND old.reservation_revision IS NULL
                       AND (old.outcome='success' OR old.failure_code='no_equivalent_offer')),
                   (SELECT COUNT(*) FROM monitoring_outcomes o
                     JOIN monitoring_batches m ON m.id=o.batch_id
                     WHERE o.user_id=r.user_id AND o.reservation_id=r.account_reservation_id
                       AND o.revision=r.snapshot_revision
                       AND m.started_at > COALESCE(h.checked_at, '')
                       AND o.disposition IN ('unseen','held','unverifiable','limited','failed',
                                             'interrupted'))
            FROM account_reservations r
            LEFT JOIN check_history h ON h.id=(
                SELECT c.id FROM check_history c
                JOIN bookings b ON b.booking_id=c.booking_id AND b.user_id=r.user_id
                WHERE c.booking_id=r.monitoring_booking_id
                  AND c.reservation_revision=r.snapshot_revision
                  AND (c.outcome=? OR c.failure_code IN (?,?))
                ORDER BY c.checked_at DESC,c.id DESC LIMIT 1
            )
            WHERE r.user_id = ? AND r.remote_lifecycle = 'upcoming' AND r.check_out > ?
            """,
            (
                CheckOutcome.SUCCESS.value,
                FailureCode.NO_EQUIVALENT_OFFER.value,
                FailureCode.NO_AVAILABILITY.value,
                user_id,
                today.isoformat(),
            ),
        ).fetchall()
        return tuple(
            MonitoredReservation(
                reservation_key=row[0],
                property_name=(
                    CarFacts.from_json(row[7]).label if row[7] else row[1] or "Your reservation"
                ),
                eligibility=EligibilityStatus(row[2]),
                eligibility_reasons=frozenset(
                    EligibilityReason(value) for value in json.loads(row[3] or "[]")
                ),
                first_observed_at=datetime.fromisoformat(row[4]),
                last_conclusive_at=datetime.fromisoformat(row[6]) if row[6] else None,
                latest_sync_failed=_sync_blocks_checks(sync, row[5]),
                failed_attempts=row[11],
                negative=FailureCode(row[8]) if row[8] else None,
                latest_failure=FailureCode(row[9]) if row[9] else None,
                # Preserve the existing countdown across migration, never infer recovery.
                legacy_at=datetime.fromisoformat(row[10]) if row[10] else None,
            )
            for row in rows
        )

    def notices(self, user_id: int) -> dict[str, datetime]:
        rows = self._conn.execute(
            "SELECT booking_id, notified_at FROM monitoring_stall_notices WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        return {row[0]: datetime.fromisoformat(row[1]) for row in rows}

    def record(self, user_id: int, booking_id: str, reason: StallReason, at: datetime) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO monitoring_stall_notices "
            "(booking_id, user_id, reason, notified_at) VALUES (?, ?, ?, ?)",
            (booking_id, user_id, reason.value, at.isoformat()),
        )
        self._conn.commit()

    def delete(self, user_id: int, booking_id: str) -> None:
        self._conn.execute(
            "DELETE FROM monitoring_stall_notices WHERE user_id = ? AND booking_id = ?",
            (user_id, booking_id),
        )
        self._conn.commit()
