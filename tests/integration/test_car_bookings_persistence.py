"""Car rentals in persistence (intent 044, bolt 122): schema v27, reconcile, check plan."""

import sqlite3
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from booksaver.domain.account_sync import (
    EligibilityReason,
    InventoryCompleteness,
    InventoryDiscoveryResult,
    ReservationLifecycle,
    ReservationObservation,
    SynchronizationTrigger,
)
from booksaver.domain.car_rental import CarDepot, CarFacts
from booksaver.domain.user import User, UserAccessState, UserRole
from booksaver.domain.value_objects import Money, Occupancy, ProductType
from booksaver.infrastructure.persistence.sqlite_store import (
    SCHEMA_VERSION,
    SqliteAccountReservationRepository,
    SqliteBookingRepository,
    SqliteStore,
    SqliteUserRepository,
)
from booksaver.monitor.user_limits import build_check_plan

NOW = datetime(2026, 12, 1, tzinfo=UTC)
CAR_REF = "https://cars.booking.com/my-booking/1234567890"

FACTS = CarFacts(
    pick_up=CarDepot("Example Airport", "Exampleville", 45.63, 8.72, "Car rental desk"),
    drop_off=CarDepot("Example Airport", "Exampleville", 45.63, 8.72, "Car rental desk"),
    pick_up_at=datetime.fromisoformat("2027-02-10T10:00:00+01:00"),
    drop_off_at=datetime.fromisoformat("2027-02-14T10:00:00+01:00"),
    supplier="Budget",
    car_class="Premium",
    model="Example Estate",
    transmission="automatic",
    payment="pay_at_pickup",
    inclusions=("Theft protection",),
)


def _car(**changes: object) -> ReservationObservation:
    base = ReservationObservation(
        remote_id="car-remote-1",
        lifecycle=ReservationLifecycle.UPCOMING,
        observed_at=NOW,
        confirmation_id="1234567890",
        property_name="Budget",
        property_ref=CAR_REF,
        check_in=date(2027, 2, 10),
        check_out=date(2027, 2, 14),
        room_type="Premium",
        booked_total=Money.of("281.95", "EUR"),
        refundable=True,
        refund_deadline=date(2027, 1, 25),
        product_type=ProductType.CAR,
        car_facts=FACTS,
    )
    return replace(base, **changes)


def _hotel() -> ReservationObservation:
    return ReservationObservation(
        remote_id="hotel-remote-1",
        lifecycle=ReservationLifecycle.UPCOMING,
        observed_at=NOW,
        confirmation_id="CONF-1",
        property_name="Hotel Example",
        property_ref="hotel-example",
        check_in=date(2027, 1, 10),
        check_out=date(2027, 1, 12),
        room_type="King room",
        booked_total=Money.of("200", "USD"),
        refundable=True,
        occupancy=Occupancy(2, 0, 1),
    )


def _reconcile(
    repo: SqliteAccountReservationRepository,
    user_id: int,
    run_id: str,
    *obs: ReservationObservation,
) -> None:
    repo.reconcile(
        user_id=user_id,
        run_id=run_id,
        trigger=SynchronizationTrigger.BOOKINGS,
        session_revision="session-1",
        result=InventoryDiscoveryResult(obs, InventoryCompleteness.COMPLETE),
        observed_at=NOW,
    )


def _bookings_shape(conn: sqlite3.Connection) -> list[tuple[object, ...]]:
    return [tuple(r)[1:] for r in conn.execute("PRAGMA table_info(bookings)")]


def _partial_car_cancellation(user_id: int, ref: str | None = CAR_REF) -> InventoryDiscoveryResult:
    cancellation = ReservationObservation(
        remote_id="1234567890", confirmation_id="1234567890", observed_at=NOW,
        property_ref=ref, product_type=ProductType.CAR,
        lifecycle=ReservationLifecycle.CANCELLED, extraction_method="agentic_inventory",
    )
    return InventoryDiscoveryResult(
        (cancellation,), InventoryCompleteness.INCOMPLETE,
        reconciliation_user_id=user_id,
        trusted_cancelled_confirmation_ids=frozenset({"1234567890"}),
    )


@pytest.mark.parametrize("saved,ref", [
    (replace(_hotel(), remote_id="1234567890", confirmation_id="1234567890"), CAR_REF),
    (_car(), "https://cars.booking.com/my-booking/87654321"),
    (_car(), None),
])
def test_car_cancellation_cannot_cross_products_or_routes(
    tmp_path: Path, saved: ReservationObservation, ref: str | None,
) -> None:
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user_id = SqliteUserRepository(store).get_owner().user_id
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user_id, "first", saved)
        before = repo.list_for_user(user_id)
        report = repo.reconcile(
            user_id=user_id, run_id="partial", trigger=SynchronizationTrigger.BOOKINGS,
            session_revision="session-1", observed_at=NOW,
            result=_partial_car_cancellation(user_id, ref),
        )
        assert report.completeness is InventoryCompleteness.FAILED
        assert repo.list_for_user(user_id) == before
        assert len(SqliteBookingRepository(store).list_active_for_user(user_id)) == 1


def test_partial_cancellation_archives_only_the_exact_car_and_keeps_history(tmp_path: Path) -> None:
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user_id = SqliteUserRepository(store).get_owner().user_id
        repo = SqliteAccountReservationRepository(store)
        replacement = _car(remote_id="car-remote-2", confirmation_id="9999999999",
                           property_ref="https://cars.booking.com/my-booking/87654321")
        _reconcile(repo, user_id, "first", _car(), replacement)
        repo.reconcile(
            user_id=user_id, run_id="partial", trigger=SynchronizationTrigger.BOOKINGS,
            session_revision="session-1", observed_at=NOW,
            result=_partial_car_cancellation(user_id),
        )
        rows = {r.observation.confirmation_id: r for r in repo.list_for_user(user_id)}
        cancelled = rows["1234567890"]
        assert cancelled.observation.lifecycle is ReservationLifecycle.CANCELLED
        assert EligibilityReason.CANCELLED in cancelled.eligibility.reasons
        assert cancelled.observation.booked_total == _car().booked_total
        assert cancelled.observation.car_facts == FACTS
        assert rows["9999999999"].last_sync_run_id == "first"
        assert rows["9999999999"].observation.lifecycle is ReservationLifecycle.UPCOMING
        (active,) = SqliteBookingRepository(store).list_active_for_user(user_id)
        assert active.booking_id == rows["9999999999"].monitoring_booking_id


def test_eligible_car_becomes_a_car_booking_with_round_tripping_facts(tmp_path: Path) -> None:
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user.user_id, "run-1", _hotel(), _car())

        row = store.conn.execute(
            "SELECT * FROM bookings WHERE product_type = 'car'"
        ).fetchone()
        booking = SqliteBookingRepository(store)._row_to_booking(row)
        reservation = next(
            r for r in repo.list_for_user(user.user_id) if r.observation.product_type.value == "car"
        )
        hotel_rows = store.conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE product_type = 'hotel' AND car_facts IS NULL"
        ).fetchone()[0]

    assert (row["occ_adults"], row["occ_children"], row["occ_rooms"], row["meal_plan"]) == (
        None, None, None, None,
    )
    assert row["property_ref"] == CAR_REF and row["room_type"] == "Premium"
    assert booking.product_type is ProductType.CAR
    assert booking.car_facts == FACTS
    assert booking.occupancy is None
    assert reservation.observation.car_facts == FACTS
    assert reservation.monitoring_booking_id == booking.booking_id
    assert hotel_rows == 1


def test_resync_updates_the_car_and_ineligible_car_is_archived(tmp_path: Path) -> None:
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user.user_id, "run-1", _car())
        _reconcile(repo, user.user_id, "run-2", _car())
        active = SqliteBookingRepository(store).list_active_for_user(user.user_id)
        _reconcile(repo, user.user_id, "run-3", _car(car_facts=None))
        after = SqliteBookingRepository(store).list_active_for_user(user.user_id)
        reasons = repo.list_for_user(user.user_id)[0].eligibility.reasons

    assert len(active) == 1 and active[0].car_facts == FACTS
    assert after == []
    assert EligibilityReason.MISSING_CAR_FACTS in reasons


def test_a_car_and_a_hotel_never_merge(tmp_path: Path) -> None:
    # Same confirmation number as the hotel, found by the agentic reader.
    clash = replace(
        _car(), extraction_method="agentic_inventory", confirmation_id="CONF-1",
        remote_id="car-remote-2",
    )
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user.user_id, "run-1", _hotel())
        hotel_row = store.conn.execute("SELECT * FROM account_reservations").fetchone()
        conflicts = SqliteAccountReservationRepository._agentic_observation_conflicts(
            hotel_row, clash, observed_at=NOW
        )
        # The fallback lookup skips the hotel row, so the insert collides with the saved
        # booking and the run fails closed instead of turning the hotel into a car.
        _reconcile(repo, user.user_id, "run-2", clash)
        rows = [
            (r["product_type"], r["property_name"])
            for r in store.conn.execute("SELECT product_type, property_name FROM bookings")
        ]
    assert "product_type" in conflicts
    assert rows == [("hotel", "Hotel Example")]


def test_check_plan_includes_car_bookings(tmp_path: Path) -> None:
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        _reconcile(
            SqliteAccountReservationRepository(store), user.user_id, "run-1", _hotel(), _car()
        )
        bookings = SqliteBookingRepository(store).list_active_for_user(user.user_id)
    owner = User(
        user_id=user.user_id,
        telegram_user_id=None,
        role=UserRole.OWNER,
        access_state=UserAccessState.ACTIVE,
        created_at=NOW,
    )

    plan = build_check_plan([owner], {user.user_id: bookings}, {}, 10)

    assert len(bookings) == 2
    assert sorted(b.product_type.value for _, b in plan.ordered) == ["car", "hotel"]


def _v26_database(path: Path) -> None:
    """A database as v26 left it: hotel-only bookings, no car columns, one hotel row."""
    with SqliteStore(path) as store:
        conn = store.conn
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("DROP TABLE bookings")
        conn.execute(
            """
            CREATE TABLE bookings (
                booking_id TEXT PRIMARY KEY,
                platform TEXT NOT NULL CHECK(platform = 'booking_com'),
                product_type TEXT NOT NULL CHECK(product_type = 'hotel'),
                confirmation_id TEXT NOT NULL, property_name TEXT NOT NULL,
                property_ref TEXT NOT NULL, check_in TEXT NOT NULL,
                check_out TEXT NOT NULL CHECK(check_out > check_in),
                room_type TEXT NOT NULL, baseline_amount TEXT NOT NULL,
                baseline_currency TEXT NOT NULL,
                refundable INTEGER NOT NULL CHECK(refundable = 1),
                refund_note TEXT NOT NULL DEFAULT '', refund_deadline TEXT,
                registered_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active',
                occ_adults INTEGER, occ_children INTEGER, occ_rooms INTEGER,
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                meal_plan TEXT, baseline_source TEXT NOT NULL DEFAULT 'code',
                UNIQUE(user_id, confirmation_id)
            )
            """
        )
        conn.execute(
            "INSERT INTO bookings VALUES ('b-1', 'booking_com', 'hotel', 'CONF-1', 'Hotel Example',"
            " 'hotel-example', '2027-01-10', '2027-01-12', 'King room', '200', 'USD', 1, '', NULL,"
            " '2026-12-01T00:00:00+00:00', 'active', 2, 0, 1, 1, 'HB', 'code')"
        )
        conn.execute("ALTER TABLE account_reservations DROP COLUMN product_type")
        conn.execute("ALTER TABLE account_reservations DROP COLUMN car_facts")
        conn.execute("DELETE FROM schema_meta")
        conn.execute("INSERT INTO schema_meta VALUES (26, '2026-12-01T00:00:00+00:00')")
        conn.commit()


def test_v26_to_v27_keeps_hotels_and_enforces_the_car_constraints(tmp_path: Path) -> None:
    db = tmp_path / "booksaver.db"
    _v26_database(db)
    insert = (
        "INSERT INTO bookings (booking_id, platform, product_type, confirmation_id, property_name,"
        " property_ref, check_in, check_out, room_type, baseline_amount, baseline_currency,"
        " refundable, registered_at, user_id, car_facts) VALUES "
        "(?, 'booking_com', ?, ?, 'Budget', 'ref', '2027-02-10', '2027-02-14', 'Premium', '1',"
        " 'EUR', 1, '2026-12-01T00:00:00+00:00', 1, ?)"
    )

    with SqliteStore(db) as store:
        conn = store.conn
        kept = conn.execute("SELECT * FROM bookings WHERE booking_id = 'b-1'").fetchone()
        version = conn.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0]
        reservation_columns = {
            r[1] for r in conn.execute("PRAGMA table_info(account_reservations)")
        }
        for args in (("c-1", "car", "C1", None), ("c-2", "car", "C2", "not json"),
                     ("c-3", "hotel", "C3", FACTS.to_json())):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(insert, args)
        conn.execute(insert, ("c-4", "car", "C4", FACTS.to_json()))
        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()

    assert version == SCHEMA_VERSION == 29
    assert (kept["confirmation_id"], kept["meal_plan"], kept["occ_adults"], kept["car_facts"]) == (
        "CONF-1", "HB", 2, None,
    )
    assert {"product_type", "car_facts"} <= reservation_columns
    assert fk_violations == []


def _constraint_probe(conn: sqlite3.Connection) -> list[bool]:
    """Whether each probe row is accepted; CHECKs only show their effect this way."""
    probes = (
        ("hotel", None, "2027-01-12", 1), ("car", FACTS.to_json(), "2027-01-12", 1),
        ("car", None, "2027-01-12", 1), ("hotel", FACTS.to_json(), "2027-01-12", 1),
        ("car", "not json", "2027-01-12", 1), ("hotel", None, "2027-01-10", 1),
        ("hotel", None, "2027-01-12", 0), ("plane", None, "2027-01-12", 1),
    )
    accepted = []
    for number, (product, facts, check_out, refundable) in enumerate(probes):
        try:
            conn.execute(
                "INSERT INTO bookings (booking_id, platform, product_type, confirmation_id,"
                " property_name, property_ref, check_in, check_out, room_type, baseline_amount,"
                " baseline_currency, refundable, registered_at, user_id, car_facts) VALUES "
                "(?, 'booking_com', ?, ?, 'N', 'r', '2027-01-10', ?, 'R', '1', 'EUR', ?,"
                " 't', 1, ?)",
                (f"p{number}", product, f"P{number}", check_out, refundable, facts),
            )
            accepted.append(True)
        except sqlite3.IntegrityError:
            accepted.append(False)
    return accepted


def test_migrated_bookings_schema_equals_the_fresh_schema(tmp_path: Path) -> None:
    _v26_database(tmp_path / "old.db")
    with SqliteStore(tmp_path / "old.db") as migrated, SqliteStore(tmp_path / "new.db") as fresh:
        assert _bookings_shape(migrated.conn) == _bookings_shape(fresh.conn)
        for conn in (migrated.conn, fresh.conn):
            assert [r[1] for r in conn.execute("PRAGMA index_list(bookings)")].count(
                "idx_bookings_user"
            ) == 1
        expected = [True, True, False, False, False, False, False, False]
        assert _constraint_probe(migrated.conn) == _constraint_probe(fresh.conn) == expected


def test_stall_watch_names_the_car(tmp_path: Path) -> None:
    from booksaver.infrastructure.persistence.monitoring_stall import (
        SqliteMonitoringStallRepository,
    )

    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        _reconcile(SqliteAccountReservationRepository(store), user.user_id, "run-1", _car())
        watched = SqliteMonitoringStallRepository(store).list_upcoming(user.user_id, NOW.date())
    assert [item.property_name for item in watched] == [
        _car().car_facts.label  # type: ignore[union-attr]
    ]


def test_unreadable_car_facts_on_an_agentic_resync_suspend_monitoring(tmp_path: Path) -> None:
    agentic = {"extraction_method": "agentic_inventory", "stay_facts_verified": True,
               "property_anchor_verified": True, "booked_total_verified": True}
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user.user_id, "run-1", _car(**agentic))
        assert SqliteBookingRepository(store).list_active_for_user(user.user_id)
        _reconcile(repo, user.user_id, "run-2", _car(car_facts=None, **agentic))
        (row,) = repo.list_for_user(user.user_id)
        active = SqliteBookingRepository(store).list_active_for_user(user.user_id)
    assert row.observation.car_facts is None
    assert EligibilityReason.MISSING_CAR_FACTS in row.eligibility.reasons
    assert active == []


def test_changed_car_terms_without_a_fresh_total_suspend_monitoring(tmp_path: Path) -> None:
    agentic = {"extraction_method": "agentic_inventory", "stay_facts_verified": True,
               "property_anchor_verified": True, "booked_total_verified": True}
    with SqliteStore(tmp_path / "booksaver.db") as store:
        user = SqliteUserRepository(store).get_owner()
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user.user_id, "run-1", _car(**agentic))
        changed = replace(FACTS, inclusions=())
        _reconcile(repo, user.user_id, "run-2", _car(
            car_facts=changed, booked_total=None, refundable=None, refund_deadline=None,
            **{**agentic, "booked_total_verified": False},
        ))
        (row,) = repo.list_for_user(user.user_id)
        active = SqliteBookingRepository(store).list_active_for_user(user.user_id)
    assert row.observation.car_facts == changed
    assert row.observation.booked_total is None and row.observation.refund_deadline is None
    assert not row.eligibility.is_eligible and active == []
