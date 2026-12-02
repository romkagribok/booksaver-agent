from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from threading import RLock

from booksaver.domain.models import Booking
from booksaver.domain.user import User
from booksaver.domain.value_objects import ProductType

Clock = Callable[[], datetime]


class DailyCounter:
    """In-memory per-key counter that resets at UTC midnight (US-031).

    Lives for the lifetime of the daemon process; a restart loses today's
    counts. That's an accepted trade-off, not an oversight — these are safety
    nets against runaway usage, not billing-grade accounting, and a restart
    already interrupts any in-flight checks (ADR-003, stdlib-first: no extra
    dependency or schema bump just to persist a rough daily counter across
    restarts). A small counter table would be a clean additive follow-up if
    daemon uptime turns out to be too short for this to hold in practice.
    """

    def __init__(self, clock: Clock = lambda: datetime.now(UTC)) -> None:
        self._clock = clock
        self._day: date = self._clock().date()
        self._counts: dict[int, int] = {}
        self._lock = RLock()

    def _maybe_roll(self) -> None:
        today = self._clock().date()
        if today != self._day:
            self._day = today
            self._counts = {}

    def increment(self, key: int, by: int = 1) -> int:
        if by < 0:
            raise ValueError("DailyCounter increments must be non-negative")
        with self._lock:
            self._maybe_roll()
            self._counts[key] = self._counts.get(key, 0) + by
            return self._counts[key]

    def try_increment(self, key: int, limit: int, by: int = 1) -> bool:
        """Atomically reserve ``by`` events without exceeding ``limit``."""
        if by < 0:
            raise ValueError("DailyCounter increments must be non-negative")
        with self._lock:
            self._maybe_roll()
            current = self._counts.get(key, 0)
            if current + by > limit:
                return False
            self._counts[key] = current + by
            return True

    def count(self, key: int) -> int:
        with self._lock:
            self._maybe_roll()
            return self._counts.get(key, 0)

    def snapshot(self) -> dict[int, int]:
        with self._lock:
            self._maybe_roll()
            return dict(self._counts)


@dataclass(frozen=True)
class CheckPlan:
    """A fair per-tick check order (US-031).

    `ordered` interleaves bookings round-robin across users — user A's 2nd
    booking is checked before user B's 3rd — so one user's many (or slow)
    bookings can't push another user's checks to the back of every tick.
    Users already at today's check ceiling are excluded entirely and listed
    in `capped_user_ids` so the caller can log/notify.
    """

    ordered: list[tuple[int, Booking]]
    capped_user_ids: list[int]
    skipped: list[tuple[int, Booking]]


def build_check_plan(
    users: Sequence[User],
    bookings_by_user: Mapping[int, Sequence[Booking]],
    checks_today: Mapping[int, int],
    max_checks_per_user_per_day: int,
) -> CheckPlan:
    eligible: list[int] = []
    capped: list[int] = []
    queues: dict[int, list[Booking]] = {}
    skipped: list[tuple[int, Booking]] = []

    for user in users:
        # shortcut: cars are stored but not price-checked until bolt 123
        bookings = [
            b for b in bookings_by_user.get(user.user_id, ()) if b.product_type is ProductType.HOTEL
        ]
        if not bookings:
            continue
        if checks_today.get(user.user_id, 0) >= max_checks_per_user_per_day:
            capped.append(user.user_id)
            skipped.extend((user.user_id, booking) for booking in bookings)
            continue
        remaining = max_checks_per_user_per_day - checks_today.get(user.user_id, 0)
        eligible.append(user.user_id)
        queues[user.user_id] = bookings[:remaining]
        if len(bookings) > remaining:
            capped.append(user.user_id)
            skipped.extend((user.user_id, booking) for booking in bookings[remaining:])

    ordered: list[tuple[int, Booking]] = []
    while any(queues[uid] for uid in eligible):
        for uid in eligible:
            queue = queues[uid]
            if queue:
                ordered.append((uid, queue.pop(0)))

    return CheckPlan(ordered=ordered, capped_user_ids=capped, skipped=skipped)


def users_needing_capped_notice(
    capped_user_ids: Sequence[int], notice_sent_today: DailyCounter
) -> list[int]:
    """Which of `capped_user_ids` haven't been sent today's daily-limit notice
    yet (US-031: notify once per day, not every tick a user stays capped).

    Marks each returned user as notified as a side effect (increments their
    counter), so calling this twice in the same tick won't double-report.
    """
    due: list[int] = []
    for user_id in capped_user_ids:
        if notice_sent_today.count(user_id) == 0:
            due.append(user_id)
            notice_sent_today.increment(user_id)
    return due
