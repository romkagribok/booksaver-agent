"""Intent 054. Local SQLite and synthetic, owner-bound execution only."""

from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from booksaver.daemon import check_coordinator as cc
from booksaver.domain.account_sync import InventoryCompleteness, InventoryDiscoveryResult
from booksaver.domain.check_result import CheckResult, FailureCode, FailureReason
from booksaver.domain.schedule import ScheduledCheckSlot, ScheduleSettings, SlotIdentity
from booksaver.domain.value_objects import Money
from booksaver.infrastructure.persistence.monitoring_batches import (
    MonitoringBatches,
    SqliteCheckCounter,
)
from booksaver.infrastructure.persistence.monitoring_stall import SqliteMonitoringStallRepository
from booksaver.infrastructure.persistence.sqlite_store import SqliteStore
from tests.integration import test_car_bookings_persistence as fixtures
from tests.unit import test_browser_executor as fake
from tests.unit.daemon import test_check_coordinator as helpers
from tests.unit.daemon.test_check_coordinator import _failed_batches


class Market:
    """Five hotels and two cars. No page data or live services."""

    def __init__(self, path, monkeypatch):
        self.path = path
        self.db = path / "booksaver.db"
        self.sessions = helpers._session_repo(path)
        self.now = datetime.now(UTC).replace(hour=1, minute=0, second=0, microsecond=0)
        future = self.now + timedelta(days=40)
        stay = dict(check_in=future.date(), check_out=(future + timedelta(days=4)).date())
        hotels = [
            replace(
                fixtures._hotel(),
                remote_id=f"h{i}",
                confirmation_id=f"HOTEL{i}",
                property_name=f"Hotel {i}",
                property_ref=f"hotel-{i}",
                room_type="Standard Double Room",
                booked_total=Money.of("500", "EUR"),
                **stay,
            )
            for i in range(5)
        ]
        cars = [
            fixtures._car(
                remote_id=f"car{i}",
                confirmation_id=str(8000000000 + i),
                property_ref=f"https://cars.booking.com/my-booking/{8000000000 + i}",
                car_facts=replace(
                    fixtures.FACTS, pick_up_at=future, drop_off_at=future + timedelta(days=4)
                ),
                refund_deadline=future.date() - timedelta(days=1),
                **stay,
            )
            for i in range(2)
        ]
        self.rows = hotels + cars
        self.syncs = 0
        self.messages = []
        self.calls = []
        self.visible = self.rows
        with SqliteStore(self.db) as store:
            user = cc.SqliteUserRepository(store).get_or_create_by_telegram_id(
                101, helpers.UserRole.USER
            )
            self.uid = user.user_id
            helpers._seed_session(self.sessions, self.uid)
            self.sync(store, self.uid, cc.SynchronizationTrigger.BOOKINGS)
        monkeypatch.setenv("BOOKSAVER_TELEGRAM_BOT_TOKEN", "synthetic")
        monkeypatch.setattr(
            cc.TelegramNotifier,
            "send",
            lambda _sender, subject, body: self.messages.append((subject, body)),
        )
        self.restart()

    def restart(self):
        self.co = helpers._build_coordinator(
            helpers._config(self.path, checks=50),
            session_repository=self.sessions,
            browser_factory=helpers.BrowserContext,
            agentic_executor_factory=lambda _: self,
        )
        self.co._synchronize_user_job = self.sync
        self.co._inform_provider_change = lambda _: None

    def sync(self, store, user, trigger):
        assert user == self.uid
        at = self.now - (timedelta(days=3) if not self.syncs else timedelta())
        self.syncs += 1
        key = f"run-{self.syncs}"
        report = cc.SqliteAccountReservationRepository(store).reconcile(
            user_id=user,
            run_id=key,
            trigger=trigger,
            session_revision="synthetic",
            result=InventoryDiscoveryResult(
                tuple(replace(r, observed_at=at) for r in self.visible),
                InventoryCompleteness.COMPLETE
                if len(self.visible) == 7
                else InventoryCompleteness.INCOMPLETE,
            ),
            observed_at=at,
        )
        cc.SqliteInventoryExecutionMetricsRepository(store).record(
            cc.InventoryExecutionMetrics(
                key,
                user,
                "fake",
                "observed",
                len(self.visible),
                0,
                1,
                1,
                len(self.visible),
                0,
                0,
                0,
                0,
                0,
                0,
                False,
            )
        )
        return report, True

    def execute(self, request):
        assert request.owner_user_id == self.uid
        self.calls.append(request.booking_id)
        query = request.query
        if query.car_facts:
            return fake.PriceExecutionResult(fake.PriceExecutionStatus.TIMEOUT)
        if query.property_name == "Hotel 4":
            return fake.PriceExecutionResult(fake.PriceExecutionStatus.UNAVAILABLE)
        facts = replace(
            fake._facts(),
            property_name=query.property_name,
            property_reference=query.property_reference,
            check_in=query.stay_dates.check_in,
            check_out=query.stay_dates.check_out,
            occupancy=query.occupancy,
        )
        offer = replace(fake._offer(), all_in=fake.AllInEvidence.UNKNOWN)
        return fake._result(facts=facts, offers=(offer,))

    def plan(self, hours=(0,)):
        slots = tuple(
            ScheduledCheckSlot(
                SlotIdentity(self.uid, self.now.date(), i), self.now + timedelta(hours=h)
            )
            for i, h in enumerate(hours)
        )
        with SqliteStore(self.db) as store:
            cc.SqliteScheduledCheckSlotRepository(store).insert_daily_schedule(slots)
        return slots

    def run(self, slot):
        self.now = slot.planned_at
        assert (
            self.co.run_scheduled_slot(slot.identity, ScheduleSettings(), self.now)
            is cc.ScheduledAdmission.COMPLETED
        )

    def failed(self, count=3):
        with SqliteStore(self.db) as store:
            _failed_batches(store, self.uid, count)
            store.conn.commit()

    def counts(self):
        with SqliteStore(self.db) as store:
            return Counter(
                r[0]
                for r in store.conn.execute(
                    "SELECT disposition FROM monitoring_outcomes "
                    "WHERE batch_id=(SELECT MAX(id) FROM monitoring_batches)"
                )
            )


@pytest.fixture
def market(tmp_path, monkeypatch):
    return Market(tmp_path, monkeypatch)


def test_partial_slots_report_seven_dispositions_and_deduplicate_on_restart(market):
    first, second, third = market.plan((0, 3, 6))
    market.visible = market.rows[:5]
    market.run(first)
    assert market.counts() == {"unverifiable": 4, "no_availability": 1, "unseen": 2}
    assert market.messages == []  # One failed batch is a one-off, even after a long pause.
    market.restart()
    assert market.co.checks_today[market.uid] == 5
    market.visible = market.rows[:3]
    market.run(second)
    assert market.counts() == {"unverifiable": 3, "unseen": 4}
    assert market.co.checks_today[market.uid] == len(market.calls) == 8
    assert market.messages == []
    market.run(third)
    assert len(market.messages) == 6  # The hotel with no availability never alerts.
    assert not any("Hotel 4" in subject for subject, _ in market.messages)
    assert sum("can't read" in body for _, body in market.messages) == 3
    assert sum("could not verify" in body for _, body in market.messages) == 3
    market.restart()
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 6
    with SqliteStore(market.db) as store:
        assert store.conn.execute("SELECT COUNT(*) FROM check_history").fetchone()[0] == 11
        assert not cc.SqliteSavingsRepository(store).list_current_for_user(market.uid)


@pytest.mark.parametrize("after", [False, True])
def test_booking_exception_continues_and_keeps_committed_result_once(market, after):
    original = market.co._run_booking
    visited = []

    def fail_second(store, browser, user, booking):
        visited.append(booking.booking_id)
        if len(visited) == 2:
            if after:
                original(store, browser, user, booking)
            store.conn.execute("UPDATE users SET access_state=access_state")
            raise RuntimeError("private text must not reach users")
        return original(store, browser, user, booking)

    market.co._run_booking = fail_second
    market.run(market.plan()[0])
    assert len(set(visited)) == 7
    with SqliteStore(market.db) as store:
        rows = store.conn.execute("SELECT booking_id,failure_code FROM check_history").fetchall()
        assert len(rows) == len(dict(rows)) == 7
        assert (dict(rows)[visited[1]] == "infrastructure_failure") is not after
    assert "private text" not in str(market.messages)


def test_delivery_failure_isolated_and_only_fresh_negative_recovers(market, monkeypatch):
    def fail_once(_sender, subject, body):
        if not market.messages:
            market.messages.append(("failed", ""))
            raise RuntimeError
        market.messages.append((subject, body))

    market.failed()
    monkeypatch.setattr(cc.TelegramNotifier, "send", fail_once)
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 7
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 8
    market.visible = market.rows[:5]
    market.run(market.plan()[0])
    assert len(market.messages) == 9
    assert "No availability" in market.messages[-1][1]
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 9


def claim(repo, now, **kwargs):
    return repo.claim_retry(
        now,
        ScheduleSettings(),
        max_checks=kwargs.get("checks", 50),
        max_cost=kwargs.get("cost", 100),
        job_duration=timedelta(minutes=8),
    )


def seed_batch(market, codes=(FailureCode.TIMEOUT,), *, hours=(0,)):
    first = market.plan(hours)[0]
    with SqliteStore(market.db) as store:
        slots = cc.SqliteScheduledCheckSlotRepository(store)
        slots.claim(first.identity, market.now, timedelta(hours=1), timedelta(hours=2))
        slots.complete(first.identity, market.now)
        repo = MonitoringBatches(store.conn)
        batch = repo.regular(first.identity)
        ids = [
            r[0]
            for r in store.conn.execute(
                "SELECT booking_id FROM monitoring_outcomes ORDER BY booking_id"
            )
        ]
        for bid, code in zip(ids, codes, strict=False):
            result = CheckResult.failure(bid, market.now, FailureReason(code, "synthetic"))
            cc.SqliteCheckHistoryRepository(store).add(result)
            repo.record(batch, result)
        repo.finish(batch, market.now, ScheduleSettings())
        return ids[0]


def test_two_spaced_retries_revalidate_just_the_targets_and_survive_restart(market):
    bid = seed_batch(
        market,
        (
            FailureCode.TIMEOUT,
            FailureCode.BUDGET_EXCEEDED,
            FailureCode.AUTH_REQUIRED,
            FailureCode.BOT_WALL,
        ),
    )
    at = market.now + timedelta(hours=2)
    with SqliteStore(market.db) as store:
        repo = MonitoringBatches(store.conn)
        assert repo.next_retry() == at
        assert claim(repo, at - timedelta(seconds=1)) is None
        first = claim(repo, at)
        assert first.retry_number == 1 and claim(repo, at) is None
        report, _ = market.sync(store, market.uid, cc.SynchronizationTrigger.SCHEDULED)
        assert repo.synchronize(first, report, agentic=True) == {bid}
        repo.record(first, CheckResult.failure(bid, at, FailureReason(FailureCode.TIMEOUT, "slow")))
        repo.finish(first, at, ScheduleSettings())
        assert repo.next_retry() == at + timedelta(hours=4)
    with SqliteStore(market.db) as store:
        repo = MonitoringBatches(store.conn)
        at += timedelta(hours=4)
        second = claim(repo, at)
        assert second.retry_number == 2
        repo.record(
            second, CheckResult.failure(bid, at, FailureReason(FailureCode.TIMEOUT, "slow"))
        )
        repo.finish(second, at, ScheduleSettings())
        assert repo.next_retry() is None


@pytest.mark.parametrize(
    "block", ["day", "overlap", "manual", "revision", "revoked", "cost", "checks"]
)
def test_retry_is_retired_without_spend_when_superseded_or_blocked(market, block):
    bid = seed_batch(market, hours=(0, 3) if block == "overlap" else (0,))
    at = market.now + timedelta(hours=2)
    with SqliteStore(market.db) as store:
        if block == "day":
            at += timedelta(days=1)
        elif block == "revision":
            store.conn.execute("UPDATE account_reservations SET snapshot_revision=2")
        elif block == "revoked":
            store.conn.execute(
                "UPDATE users SET access_state='revoked' WHERE user_id=?", (market.uid,)
            )
        elif block == "manual":
            cc.SqliteCheckHistoryRepository(store).add(
                CheckResult.failure(
                    bid,
                    market.now + timedelta(minutes=30),
                    FailureReason(FailureCode.NO_EQUIVALENT_OFFER, "no match"),
                )
            )
        elif block == "checks":
            store.conn.execute(
                "INSERT INTO daily_check_counts VALUES(?,?,50)", (market.uid, at.date().isoformat())
            )
        elif block == "cost":
            store.conn.execute(
                "INSERT INTO jev_price_runs(execution_id,user_id,booking_id,created_at,status,"
                "cost_nano_usd,adapter) VALUES('fake',?,?,?,'timeout',100,'fake')",
                (market.uid, bid, market.now.isoformat()),
            )
        store.conn.commit()
        repo = MonitoringBatches(store.conn)
        assert claim(repo, at) is None and repo.next_retry() is None
        assert store.conn.execute("SELECT COUNT(*) FROM monitoring_batches").fetchone()[0] == 1


def test_upgrade_keeps_legacy_evidence_out_of_recovery_and_seeds_daily_count(market):
    market.failed()
    market.co._report_monitoring_stalls(market.uid)
    with SqliteStore(market.db) as store:
        conn = store.conn
        conn.execute("DELETE FROM schema_meta WHERE version=29")
        conn.execute("INSERT INTO schema_meta VALUES(28,?)", (market.now.isoformat(),))
        conn.execute("ALTER TABLE check_history DROP COLUMN reservation_revision")
        for table in ("daily_check_counts", "monitoring_outcomes", "monitoring_batches"):
            conn.execute(f"DROP TABLE {table}")
        conn.execute(
            "INSERT INTO check_history(check_id,booking_id,checked_at,outcome,"
            "extraction_method,failure_code) SELECT 'old',booking_id,?,'failure',"
            "'none','no_equivalent_offer' FROM bookings LIMIT 1",
            (datetime.now(UTC).isoformat(),),
        )
        conn.commit()
    market.restart()
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 7
    assert market.co.checks_today == {market.uid: 1}
    assert not SqliteCheckCounter(market.db).try_increment(market.uid, 1)
    assert market.co.checks_today == {market.uid: 1}
    with SqliteStore(market.db) as store:
        assert len(SqliteMonitoringStallRepository(store).notices(market.uid)) == 7
        assert store.conn.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.parametrize("change", ["same", "unseen", "revision"])
def test_retry_gate_and_fresh_inventory_before_price(market, monkeypatch, change):
    bid = seed_batch(market)
    market.restart()
    market.now += timedelta(hours=2)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return market.now

    monkeypatch.setattr(cc, "datetime", Clock)
    if change == "unseen":
        market.visible = []
    elif change == "revision":
        market.visible = [replace(row, booked_total=Money.of("700", "EUR")) for row in market.rows]
    with market.co._execution_gate:
        assert market.co.run_monitoring_retry() == market.now + timedelta(seconds=30)
    assert market.syncs == 1
    market.co.run_monitoring_retry()
    assert market.syncs == 2
    assert market.calls == ([bid] if change == "same" else [])
    if change == "revision":
        assert market.counts() == {"superseded": 1}
    if change == "unseen":
        assert market.counts() == {"unseen": 1}
    market.restart()
    market.co.run_monitoring_retry()
    assert market.syncs == 2


def test_crash_after_retry_claim_does_not_replay_and_purge_is_scoped(market):
    seed_batch(market)
    now = market.now + timedelta(hours=2)
    with SqliteStore(market.db) as store:
        assert claim(MonitoringBatches(store.conn), now) is not None
    counter = SqliteCheckCounter(market.db)
    assert counter.try_increment(market.uid, 2)
    assert not SqliteCheckCounter(market.db).try_increment(market.uid, 2)
    with SqliteStore(market.db) as store:
        users = cc.SqliteUserRepository(store)
        owner = users.get_owner()
        assert counter.try_increment(owner.user_id, 1)
        cc.SqliteScheduledCheckSlotRepository(store).recover_running(now)
        assert claim(MonitoringBatches(store.conn), now) is None
        store.conn.execute("PRAGMA foreign_keys=OFF")
        users.purge(market.uid)
        for table in ("daily_check_counts", "monitoring_outcomes", "monitoring_batches"):
            assert not store.conn.execute(
                f"SELECT 1 FROM {table} WHERE user_id=?", (market.uid,)
            ).fetchall()
        assert counter.snapshot() == {owner.user_id: 1}


def test_revision_mismatch_cannot_close_a_stall(market):
    market.failed()
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 7
    with SqliteStore(market.db) as store:
        bid = store.conn.execute("SELECT booking_id FROM bookings LIMIT 1").fetchone()[0]
        cc.SqliteCheckHistoryRepository(store).add(
            CheckResult.failure(
                bid, datetime.now(UTC), FailureReason(FailureCode.NO_AVAILABILITY, "negative")
            )
        )
        store.conn.execute("UPDATE account_reservations SET snapshot_revision=snapshot_revision+1")
        store.conn.commit()
    market.co._report_monitoring_stalls(market.uid)
    assert len(market.messages) == 7


def test_complete_sync_mixed_failures_and_budget_do_not_qualify_for_same_retries(market):
    def outcomes(req):
        if req.query.car_facts:
            return fake.PriceExecutionResult(fake.PriceExecutionStatus.TIMEOUT)
        return fake.PriceExecutionResult(fake.PriceExecutionStatus.BUDGET_EXHAUSTED)

    market.execute = outcomes
    market.failed(2)
    market.run(market.plan()[0])
    assert market.counts() == {"limited": 5, "failed": 2}
    with SqliteStore(market.db) as store:
        assert store.conn.execute(
            "SELECT DISTINCT reason FROM monitoring_outcomes WHERE retryable=1"
        ).fetchone()[0] == "timeout"
        assert store.conn.execute(
            "SELECT SUM(retryable) FROM monitoring_outcomes"
        ).fetchone()[0] == 2
    assert sum("reached a limit" in body for _, body in market.messages) == 5
