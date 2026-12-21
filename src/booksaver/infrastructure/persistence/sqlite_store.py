from __future__ import annotations

import json
import logging
import re
import secrets
import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from booksaver.domain.account_sync import (
    AccountReservation,
    EligibilityDecision,
    EligibilityReason,
    EligibilityStatus,
    InventoryCompleteness,
    InventoryDiscoveryResult,
    InventoryRecoveryAudit,
    InventoryRecoveryOutcome,
    InventoryRecoveryTraceEvent,
    ReservationLifecycle,
    ReservationObservation,
    SynchronizationFailureCode,
    SynchronizationReport,
    SynchronizationTrigger,
    evaluate_eligibility,
    remote_key_hash,
)
from booksaver.domain.agent import CheckTrace, TraceEvent, TraceKind
from booksaver.domain.agentic_qualification import (
    AgenticCanaryCheck,
    AgenticDisclosureConsent,
    CriticalAgenticViolation,
    evaluate_agentic_canary,
)
from booksaver.domain.browser_executor import (
    BROWSER_USE_PRICE_POLICY_VERSION,
    QualificationState,
    QualificationStatus,
    english_booking_property_identity,
)
from booksaver.domain.car_rental import CarFacts
from booksaver.domain.check_result import (
    CheckOutcome,
    CheckResult,
    ExtractedBookingFields,
    ExtractionMethod,
    FailureCode,
    FailureReason,
    RefundIndicators,
)
from booksaver.domain.meal_plan import MealPlan
from booksaver.domain.mobile_web import (
    AuthenticationEvidence,
    GeniusEvidence,
    MobileProfileId,
    PriceSourceChannel,
    PriceSourceProvenance,
)
from booksaver.domain.model_policy import UsdAmount
from booksaver.domain.models import Booking, BookingStatus
from booksaver.domain.savings import SavingsOpportunity
from booksaver.domain.user import InviteCode, User, UserAccessState, UserRole
from booksaver.domain.value_objects import (
    ConfirmationId,
    Money,
    Occupancy,
    Platform,
    ProductType,
    Property,
    RefundabilityPolicy,
    RoomType,
    StayDates,
)

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 29
_SCHEMA_SQL = Path(__file__).parent / "schema.sql"
_MACHINE_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


@dataclass(frozen=True, slots=True)
class AdminUserAggregate:
    """Allowlisted admin projection; contains no secret, Telegram id, or booking data."""

    user_id: int
    telegram_username: str | None
    role: UserRole
    access_state: UserAccessState
    active_booking_count: int


@dataclass(frozen=True, slots=True)
class InventoryExecutionMetrics:
    """Content-free operational metrics for one agentic inventory sync run."""

    run_id: str
    user_id: int
    source: str
    terminal_status: str
    accepted_count: int
    rejected_count: int
    scope_count: int
    page_count: int
    detail_count: int
    semantic_action_count: int
    computer_action_count: int
    input_tokens: int
    output_tokens: int
    model_cost_micro_usd: int
    latency_ms: int
    fallback_used: bool
    safety_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("run_id", "source", "terminal_status"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or _MACHINE_CODE.fullmatch(value) is None:
                raise ValueError(f"{field_name} must be bounded machine metadata")
        if type(self.user_id) is not int or self.user_id <= 0:
            raise ValueError("user_id must be a positive integer")
        for field_name in (
            "accepted_count",
            "rejected_count",
            "scope_count",
            "page_count",
            "detail_count",
            "semantic_action_count",
            "computer_action_count",
            "input_tokens",
            "output_tokens",
            "model_cost_micro_usd",
            "latency_ms",
        ):
            value = getattr(self, field_name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{field_name} must be a non-negative integer")
        if type(self.fallback_used) is not bool:
            raise ValueError("fallback_used must be a boolean")
        if not isinstance(self.safety_codes, tuple) or len(self.safety_codes) > 16:
            raise ValueError("safety_codes must contain at most 16 machine codes")
        if len(set(self.safety_codes)) != len(self.safety_codes):
            raise ValueError("safety_codes must not contain duplicates")
        if any(
            not isinstance(code, str) or _MACHINE_CODE.fullmatch(code) is None
            for code in self.safety_codes
        ):
            raise ValueError("safety_codes must contain bounded machine metadata")


# Columns shared by the v2/v4 and v5 check_history definitions (v5 only relaxes
# the extraction_method CHECK to include 'agent'); used to copy data across the
# table rebuild.
_CHECK_HISTORY_COLUMNS = (
    "id, check_id, booking_id, checked_at, outcome, extraction_method, "
    "live_amount, live_currency, refundable, cancellation_deadline, "
    "refund_raw_text, extracted_property, extracted_room, "
    "extracted_check_in, extracted_check_out, failure_code, failure_detail"
)

# An opportunity is actionable only when its source check is the booking's
# latest conclusive market observation.  Successful checks establish a price;
# NO_EQUIVALENT_OFFER and NO_AVAILABILITY both rule out a bookable match.
# Every other failure is technical or ambiguous and must not erase the last
# successfully verified saving.
_CURRENT_OPPORTUNITIES_CTE = """
WITH current_opportunities AS (
    SELECT
        selected.*,
        b.user_id AS owner_user_id,
        source.checked_at AS source_checked_at,
        source.id AS source_check_order,
        selected.id AS opportunity_order
    FROM savings_opportunities AS selected
    JOIN check_history AS source
      ON source.check_id = selected.check_id
     AND source.booking_id = selected.booking_id
    JOIN bookings AS b ON b.booking_id = selected.booking_id
    WHERE b.status = 'active'
      AND source.outcome = :success_outcome
      AND NOT EXISTS (
          SELECT 1
          FROM check_history AS newer
          WHERE newer.booking_id = source.booking_id
            AND (
                newer.outcome = :success_outcome
                OR newer.failure_code IN (:no_equivalent_code, :unavailable_code)
            )
            AND (
                newer.checked_at > source.checked_at
                OR (
                    newer.checked_at = source.checked_at
                    AND newer.id > source.id
                )
            )
      )
      AND NOT EXISTS (
          SELECT 1
          FROM savings_opportunities AS duplicate
          WHERE duplicate.booking_id = selected.booking_id
            AND duplicate.check_id = selected.check_id
            AND duplicate.id > selected.id
      )
)
"""


def _current_opportunity_params(**scope: object) -> dict[str, object]:
    return {
        "success_outcome": CheckOutcome.SUCCESS.value,
        "unavailable_code": FailureCode.NO_AVAILABILITY.value,
        "no_equivalent_code": FailureCode.NO_EQUIVALENT_OFFER.value,
        **scope,
    }


def _delete_booking_rows(conn: sqlite3.Connection, booking_id: str) -> None:
    """Delete rows owned through one booking; caller controls the transaction."""
    conn.execute("DELETE FROM savings_opportunities WHERE booking_id = ?", (booking_id,))
    conn.execute(
        "DELETE FROM rebook_events WHERE session_id IN "
        "(SELECT session_id FROM rebook_sessions WHERE booking_id = ?)",
        (booking_id,),
    )
    conn.execute("DELETE FROM rebook_sessions WHERE booking_id = ?", (booking_id,))
    conn.execute("DELETE FROM check_traces WHERE booking_id = ?", (booking_id,))
    conn.execute("DELETE FROM check_history WHERE booking_id = ?", (booking_id,))
    conn.execute("DELETE FROM jev_price_runs WHERE booking_id = ?", (booking_id,))
    conn.execute("DELETE FROM bookings WHERE booking_id = ?", (booking_id,))


def _migrate_v2(conn: sqlite3.Connection) -> None:
    # The v1 check_history table was a contract-only stub (id, booking_id,
    # recorded_at) that never held real data; drop it so schema.sql recreates it
    # with the full column set.
    conn.execute("DROP TABLE IF EXISTS check_history")


def _migrate_v5(conn: sqlite3.Connection) -> None:
    # bookings occupancy columns (ADR-014, NULL = legacy occupancy-missing) and a
    # check_history rebuild so extraction_method also allows 'agent' (bolt 007) —
    # SQLite cannot alter a CHECK constraint in place. Guarded per table: a very
    # old database may not have these tables yet (schema.sql creates them fresh,
    # already in v5 shape, after migrations run).
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}

    if "bookings" in tables:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(bookings)")}
        if "occ_adults" not in columns:
            conn.execute(
                "ALTER TABLE bookings ADD COLUMN occ_adults INTEGER "
                "CHECK(occ_adults IS NULL OR occ_adults >= 1)"
            )
            conn.execute(
                "ALTER TABLE bookings ADD COLUMN occ_children INTEGER "
                "CHECK(occ_children IS NULL OR occ_children >= 0)"
            )
            conn.execute(
                "ALTER TABLE bookings ADD COLUMN occ_rooms INTEGER "
                "CHECK(occ_rooms IS NULL OR occ_rooms >= 1)"
            )

    if "check_history" in tables:
        row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'check_history'"
        ).fetchone()
        if row and "'agent'" not in row[0]:
            conn.execute(
                """
                CREATE TABLE check_history_v5 (
                    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
                    check_id              TEXT    NOT NULL UNIQUE,
                    booking_id            TEXT    NOT NULL REFERENCES bookings(booking_id),
                    checked_at            TEXT    NOT NULL,
                    outcome               TEXT    NOT NULL
                        CHECK(outcome IN ('success', 'failure')),
                    extraction_method     TEXT    NOT NULL
                        CHECK(extraction_method IN ('dom', 'llm', 'none', 'agent')),
                    live_amount           TEXT,
                    live_currency         TEXT,
                    refundable            INTEGER,
                    cancellation_deadline TEXT,
                    refund_raw_text       TEXT,
                    extracted_property    TEXT,
                    extracted_room        TEXT,
                    extracted_check_in    TEXT,
                    extracted_check_out   TEXT,
                    failure_code          TEXT,
                    failure_detail        TEXT
                )
                """
            )
            conn.execute(
                f"INSERT INTO check_history_v5 ({_CHECK_HISTORY_COLUMNS}) "
                f"SELECT {_CHECK_HISTORY_COLUMNS} FROM check_history"
            )
            conn.execute("DROP TABLE check_history")
            conn.execute("ALTER TABLE check_history_v5 RENAME TO check_history")


# Columns of the pre-v7 bookings table (no user_id yet); used to copy data
# across the v7 table rebuild.
_BOOKINGS_COLUMNS = (
    "booking_id, platform, product_type, confirmation_id, property_name, "
    "property_ref, check_in, check_out, room_type, baseline_amount, "
    "baseline_currency, refundable, refund_note, refund_deadline, "
    "registered_at, status, occ_adults, occ_children, occ_rooms"
)


def _ensure_owner_user(conn: sqlite3.Connection) -> int:
    """Idempotently ensure exactly one 'owner' row exists in `users`; return
    its user_id. Safe to call on both a freshly-created `users` table (fresh
    init) and an already-migrated one (re-open) — a partial unique index on
    `users(role) WHERE role = 'owner'` backs the "exactly one owner" invariant
    at the DB level too.
    """
    row = conn.execute("SELECT user_id FROM users WHERE role = 'owner'").fetchone()
    if row is not None:
        return int(row[0])
    cursor = conn.execute(
        "INSERT INTO users (telegram_user_id, role, access_state, encrypted_key, created_at) "
        "VALUES (NULL, 'owner', 'active', NULL, ?)",
        (datetime.now(UTC).isoformat(),),
    )
    assert cursor.lastrowid is not None
    return int(cursor.lastrowid)


def _migrate_v7(conn: sqlite3.Connection) -> None:
    # users table + owner row (ADR-018 scope amendment, US-029). Guarded per
    # table/column the same way _migrate_v5 is: a very old database may not
    # have `bookings` yet (schema.sql creates it fresh, already in v7 shape).
    #
    # check_history/rebook_sessions REFERENCES bookings(booking_id); PRAGMA
    # foreign_keys only takes effect with no pending transaction, so commit
    # first, then disable it for the duration of the bookings table rebuild
    # below (DROP TABLE bookings would otherwise raise FOREIGN KEY constraint
    # failed even though no row is actually orphaned).
    conn.commit()
    conn.execute("PRAGMA foreign_keys=OFF")

    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}

    if "users" not in tables:
        conn.execute(
            """
            CREATE TABLE users (
                user_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_user_id INTEGER UNIQUE,
                role             TEXT    NOT NULL CHECK(role IN ('owner', 'user')),
                access_state     TEXT    NOT NULL DEFAULT 'active'
                    CHECK(access_state IN ('active', 'revoked')),
                encrypted_key    BLOB,
                created_at       TEXT    NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE UNIQUE INDEX idx_users_single_owner ON users(role) WHERE role = 'owner'"
        )

    owner_id = _ensure_owner_user(conn)

    if "bookings" in tables:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(bookings)")}
        if "user_id" not in columns:
            conn.execute(
                """
                CREATE TABLE bookings_v7 (
                    booking_id       TEXT    PRIMARY KEY,
                    platform         TEXT    NOT NULL CHECK(platform = 'booking_com'),
                    product_type     TEXT    NOT NULL CHECK(product_type = 'hotel'),
                    confirmation_id  TEXT    NOT NULL UNIQUE,
                    property_name    TEXT    NOT NULL,
                    property_ref     TEXT    NOT NULL,
                    check_in         TEXT    NOT NULL,
                    check_out        TEXT    NOT NULL CHECK(check_out > check_in),
                    room_type        TEXT    NOT NULL,
                    baseline_amount  TEXT    NOT NULL,
                    baseline_currency TEXT   NOT NULL,
                    refundable       INTEGER NOT NULL CHECK(refundable = 1),
                    refund_note      TEXT    NOT NULL DEFAULT '',
                    refund_deadline  TEXT,
                    registered_at    TEXT    NOT NULL,
                    status           TEXT    NOT NULL DEFAULT 'active',
                    occ_adults       INTEGER CHECK(occ_adults IS NULL OR occ_adults >= 1),
                    occ_children     INTEGER CHECK(occ_children IS NULL OR occ_children >= 0),
                    occ_rooms        INTEGER CHECK(occ_rooms IS NULL OR occ_rooms >= 1),
                    user_id          INTEGER NOT NULL REFERENCES users(user_id)
                )
                """
            )
            conn.execute(
                f"INSERT INTO bookings_v7 ({_BOOKINGS_COLUMNS}, user_id) "
                f"SELECT {_BOOKINGS_COLUMNS}, ? FROM bookings",
                (owner_id,),
            )
            conn.execute("DROP TABLE bookings")
            conn.execute("ALTER TABLE bookings_v7 RENAME TO bookings")
            conn.execute("CREATE INDEX idx_bookings_user ON bookings(user_id)")

    conn.commit()
    conn.execute("PRAGMA foreign_keys=ON")


def _migrate_v9(conn: sqlite3.Connection) -> None:
    """Add optional Telegram username display metadata (US-063).

    Guard both the table and the column so reopening a database after a
    partially applied migration is safe. Fresh databases already receive the
    v9 shape from ``schema.sql``.
    """
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if "users" not in tables:
        return

    columns = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
    if "telegram_username" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN telegram_username TEXT")


def _migrate_v10(conn: sqlite3.Connection) -> None:
    """Add durable, non-secret authenticated mobile price provenance."""
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if "check_history" not in tables:
        return
    columns = {row[1] for row in conn.execute("PRAGMA table_info(check_history)")}
    additions = {
        "source_channel": "TEXT",
        "source_device_profile": "TEXT",
        "source_session_revision": "TEXT",
        "source_authentication": "TEXT",
        "source_genius_evidence": "TEXT",
        "source_observed_at": "TEXT",
    }
    for name, column_type in additions.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE check_history ADD COLUMN {name} {column_type}")


def _migrate_v11(conn: sqlite3.Connection) -> None:
    """Destructive pre-launch cutover to authoritative account inventory.

    The product owner confirmed there are no active users of legacy booking
    state. Preserve access/session/key data, remove every booking-scoped row,
    and rebuild `bookings` with caller-scoped confirmation uniqueness.
    """
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    # Earlier version upgrades run in the same connection transaction. Commit
    # those non-destructive steps before starting the all-or-nothing v11 cutover.
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    try:
        for table in (
            "account_reservations",
            "booking_sync_runs",
            "rebook_events",
            "rebook_sessions",
            "savings_opportunities",
            "check_traces",
            "check_history",
            "bookings",
        ):
            if table in tables:
                conn.execute(f"DELETE FROM {table}")
        for table in ("account_reservations", "booking_sync_runs"):
            if table in tables:
                conn.execute(f"DROP TABLE {table}")
        if "bookings" in tables:
            conn.execute("DROP TABLE bookings")
        conn.execute(
            """
            CREATE TABLE bookings (
                booking_id TEXT PRIMARY KEY,
                platform TEXT NOT NULL CHECK(platform = 'booking_com'),
                product_type TEXT NOT NULL CHECK(product_type = 'hotel'),
                confirmation_id TEXT NOT NULL,
                property_name TEXT NOT NULL,
                property_ref TEXT NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL CHECK(check_out > check_in),
                room_type TEXT NOT NULL,
                baseline_amount TEXT NOT NULL,
                baseline_currency TEXT NOT NULL,
                refundable INTEGER NOT NULL CHECK(refundable = 1),
                refund_note TEXT NOT NULL DEFAULT '',
                refund_deadline TEXT,
                registered_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                occ_adults INTEGER CHECK(occ_adults IS NULL OR occ_adults >= 1),
                occ_children INTEGER CHECK(occ_children IS NULL OR occ_children >= 0),
                occ_rooms INTEGER CHECK(occ_rooms IS NULL OR occ_rooms >= 1),
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                UNIQUE(user_id, confirmation_id)
            )
            """
        )
        conn.execute("CREATE INDEX idx_bookings_user ON bookings(user_id)")
        conn.execute(
            """
            CREATE TABLE booking_sync_runs (
                run_id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                trigger TEXT NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                completeness TEXT NOT NULL
                    CHECK(completeness IN ('complete', 'incomplete', 'failed')),
                failure_code TEXT,
                failure_detail TEXT,
                discovered_count INTEGER NOT NULL,
                eligible_count INTEGER NOT NULL,
                ineligible_count INTEGER NOT NULL,
                session_revision TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX idx_booking_sync_runs_user "
            "ON booking_sync_runs(user_id, completed_at DESC)"
        )
        conn.execute(
            """
            CREATE TABLE account_reservations (
                account_reservation_id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(user_id),
                remote_key_hash TEXT NOT NULL,
                confirmation_id TEXT,
                property_name TEXT,
                property_ref TEXT,
                check_in TEXT,
                check_out TEXT,
                room_type TEXT,
                baseline_amount TEXT,
                baseline_currency TEXT,
                refundable INTEGER,
                refund_note TEXT NOT NULL DEFAULT '',
                refund_deadline TEXT,
                occ_adults INTEGER,
                occ_children INTEGER,
                occ_rooms INTEGER,
                remote_lifecycle TEXT NOT NULL,
                eligibility_status TEXT NOT NULL
                    CHECK(eligibility_status IN ('eligible', 'ineligible')),
                eligibility_reasons TEXT NOT NULL DEFAULT '[]',
                snapshot_revision INTEGER NOT NULL DEFAULT 1,
                first_observed_at TEXT NOT NULL,
                last_observed_at TEXT NOT NULL,
                last_sync_run_id TEXT NOT NULL REFERENCES booking_sync_runs(run_id),
                monitoring_booking_id TEXT UNIQUE REFERENCES bookings(booking_id),
                UNIQUE(user_id, remote_key_hash)
            )
            """
        )
        conn.execute(
            "CREATE INDEX idx_account_reservations_user "
            "ON account_reservations(user_id, last_observed_at DESC)"
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def _migrate_v12(conn: sqlite3.Connection) -> None:
    """Add durable randomized daily schedule state without touching v11 data."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS scheduled_check_slots (
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            schedule_date TEXT NOT NULL,
            ordinal INTEGER NOT NULL CHECK(ordinal >= 0),
            planned_at TEXT NOT NULL,
            status TEXT NOT NULL
                CHECK(status IN ('planned', 'running', 'completed', 'missed')),
            started_at TEXT,
            finished_at TEXT,
            miss_reason TEXT,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, schedule_date, ordinal)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_scheduled_slots_due "
        "ON scheduled_check_slots(status, planned_at, user_id, ordinal)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_scheduled_slots_user_next "
        "ON scheduled_check_slots(user_id, status, planned_at)"
    )


def _migrate_v13(conn: sqlite3.Connection) -> None:
    """Add content-free inventory recovery audit fields to v12 sync runs."""
    table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'booking_sync_runs'"
    ).fetchone()
    if table is None:
        return
    existing = {row[1] for row in conn.execute("PRAGMA table_info(booking_sync_runs)")}
    additions = {
        "recovery_outcome": (
            "TEXT CHECK(recovery_outcome IS NULL OR recovery_outcome IN ("
            "'not_needed', 'recovered', 'partial', 'unavailable', 'gave_up', "
            "'blocked', 'provider_error', 'budget_exhausted'))"
        ),
        "recovery_step": "TEXT",
        "recovery_providers_json": "TEXT",
        "recovery_models_json": "TEXT",
        "recovery_roles_json": "TEXT",
        "recovery_prompt_versions_json": "TEXT",
        "recovery_llm_calls": (
            "INTEGER CHECK(recovery_llm_calls IS NULL OR recovery_llm_calls >= 0)"
        ),
        "recovery_input_tokens": (
            "INTEGER CHECK(recovery_input_tokens IS NULL OR recovery_input_tokens >= 0)"
        ),
        "recovery_output_tokens": (
            "INTEGER CHECK(recovery_output_tokens IS NULL OR recovery_output_tokens >= 0)"
        ),
        "recovery_action_count": (
            "INTEGER CHECK(recovery_action_count IS NULL OR recovery_action_count >= 0)"
        ),
        "recovery_duration_ms": (
            "INTEGER CHECK(recovery_duration_ms IS NULL OR recovery_duration_ms >= 0)"
        ),
        "recovery_trace_json": "TEXT",
    }
    for name, declaration in additions.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE booking_sync_runs ADD COLUMN {name} {declaration}")


def _migrate_v15(conn: sqlite3.Connection) -> None:
    """Add content-free DOM-drift incidents and encrypted diagnostics."""
    schema = _SCHEMA_SQL.read_text()
    start = schema.index("CREATE TABLE IF NOT EXISTS dom_drift_incidents")
    end = schema.index("-- v16: redacted agentic-browser", start)
    conn.executescript(schema[start:end])


def _migrate_v16(conn: sqlite3.Connection) -> None:
    """Add redacted agentic canary, promotion, and disclosure-consent state."""
    schema = _SCHEMA_SQL.read_text()
    start = schema.index("CREATE TABLE IF NOT EXISTS agentic_canary_checks")
    end = schema.index("-- v17: content-free agentic inventory", start)
    conn.executescript(schema[start:end])


def _migrate_v17(conn: sqlite3.Connection) -> None:
    """Add content-free agentic inventory execution metrics."""
    schema = _SCHEMA_SQL.read_text()
    start = schema.index("CREATE TABLE IF NOT EXISTS agentic_inventory_executions")
    end = schema.index("-- v2: finalised by Unit 2", start)
    conn.executescript(schema[start:end])


def _migrate_v18(conn: sqlite3.Connection) -> None:
    """Tag canary evidence by executor policy so adapters qualify independently."""

    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(agentic_canary_checks)")
    }
    if "policy_version" not in columns:
        conn.execute(
            "ALTER TABLE agentic_canary_checks ADD COLUMN policy_version TEXT NOT NULL "
            "DEFAULT 'agentic-price-v1'"
        )


def _migrate_v21(conn: sqlite3.Connection) -> None:
    """Add the booked meal plan to synchronized reservations and their projection."""

    for table, name, declaration in (
        ("bookings", "meal_plan", "TEXT"),
        ("account_reservations", "meal_plan", "TEXT"),
        ("account_reservations", "meal_plan_text", "TEXT NOT NULL DEFAULT ''"),
    ):
        columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if columns and name not in columns:
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {declaration}")
            except sqlite3.OperationalError as error:
                # The daemon opens the store from several threads at start; another
                # connection may add the column between the check and the ALTER.
                if "duplicate column name" not in str(error):
                    raise


def _migrate_v23(conn: sqlite3.Connection) -> None:
    """Record whether a saved booked total was read by code or filled by Jev (ADR-060)."""

    for table, name in (
        ("account_reservations", "booked_total_source"),
        ("bookings", "baseline_source"),
    ):
        columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if columns and name not in columns:
            try:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN {name} TEXT NOT NULL DEFAULT 'code'"
                )
            except sqlite3.OperationalError as error:
                if "duplicate column name" not in str(error):
                    raise


def _migrate_v24(conn: sqlite3.Connection) -> None:
    """Remove the retired Claude spend ledgers and personal Anthropic keys (intent 030)."""

    # The reservation table references llm_spend_days, so it goes first.
    for table in ("llm_cost_reservations", "llm_spend_days", "llm_profile_qualifications"):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute("UPDATE users SET encrypted_key = NULL WHERE encrypted_key IS NOT NULL")


def _migrate_v26(conn: sqlite3.Connection) -> None:
    """Drop the readings of the retired desktop price trial (intent 041, schema 25)."""

    conn.execute("DROP TABLE IF EXISTS desktop_trial_readings")


def _migrate_v27(conn: sqlite3.Connection) -> None:
    """Allow car rentals (intent 044, ADR-068): rebuild `bookings`, extend reservations."""

    # Same rebuild dance as _migrate_v7: other tables REFERENCE bookings(booking_id).
    conn.commit()
    conn.execute("PRAGMA foreign_keys=OFF")
    columns = {r[1] for r in conn.execute("PRAGMA table_info(bookings)")}
    if columns and "car_facts" not in columns:
        conn.execute(
            """
            CREATE TABLE bookings_v27 (
                booking_id       TEXT    PRIMARY KEY,
                platform         TEXT    NOT NULL CHECK(platform = 'booking_com'),
                product_type     TEXT    NOT NULL CHECK(product_type IN ('hotel', 'car')),
                confirmation_id  TEXT    NOT NULL,
                property_name    TEXT    NOT NULL,
                property_ref     TEXT    NOT NULL,
                check_in         TEXT    NOT NULL,
                check_out        TEXT    NOT NULL CHECK(check_out > check_in),
                room_type        TEXT    NOT NULL,
                baseline_amount  TEXT    NOT NULL,
                baseline_currency TEXT   NOT NULL,
                refundable       INTEGER NOT NULL CHECK(refundable = 1),
                refund_note      TEXT    NOT NULL DEFAULT '',
                refund_deadline  TEXT,
                registered_at    TEXT    NOT NULL,
                status           TEXT    NOT NULL DEFAULT 'active',
                occ_adults       INTEGER CHECK(occ_adults IS NULL OR occ_adults >= 1),
                occ_children     INTEGER CHECK(occ_children IS NULL OR occ_children >= 0),
                occ_rooms        INTEGER CHECK(occ_rooms IS NULL OR occ_rooms >= 1),
                user_id          INTEGER NOT NULL REFERENCES users(user_id),
                meal_plan        TEXT,
                baseline_source  TEXT NOT NULL DEFAULT 'code',
                car_facts        TEXT,
                CHECK(
                    (product_type = 'hotel' AND car_facts IS NULL)
                    OR (product_type = 'car' AND car_facts IS NOT NULL AND json_valid(car_facts))
                ),
                UNIQUE(user_id, confirmation_id)
            )
            """
        )
        copied = (
            f"{_BOOKINGS_COLUMNS}, user_id, meal_plan, baseline_source"
        )
        conn.execute(f"INSERT INTO bookings_v27 ({copied}) SELECT {copied} FROM bookings")
        conn.execute("DROP TABLE bookings")
        conn.execute("ALTER TABLE bookings_v27 RENAME TO bookings")
        conn.execute("CREATE INDEX idx_bookings_user ON bookings(user_id)")
    violations = conn.execute("PRAGMA foreign_key_check").fetchall()
    if violations:
        raise sqlite3.IntegrityError(f"Foreign key violations after bookings rebuild: {violations}")
    conn.commit()
    conn.execute("PRAGMA foreign_keys=ON")

    columns = {r[1] for r in conn.execute("PRAGMA table_info(account_reservations)")}
    for name, declaration in (
        ("product_type", "TEXT NOT NULL DEFAULT 'hotel' CHECK(product_type IN ('hotel', 'car'))"),
        ("car_facts", "TEXT"),
    ):
        if columns and name not in columns:
            try:
                conn.execute(f"ALTER TABLE account_reservations ADD COLUMN {name} {declaration}")
            except sqlite3.OperationalError as error:
                if "duplicate column name" not in str(error):
                    raise


def _migrate_v28(conn: sqlite3.Connection) -> None:
    """Drop the retired paired Jev comparison's tables (intent 026, schema 19)."""

    conn.execute("DROP TABLE IF EXISTS price_comparison_arms")
    conn.execute("DROP TABLE IF EXISTS price_comparisons")


def _migrate_v29(conn: sqlite3.Connection) -> None:
    """Legacy history cannot prove which reservation revision was checked."""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(check_history)")}
    if columns and "reservation_revision" not in columns:
        conn.execute("ALTER TABLE check_history ADD COLUMN reservation_revision INTEGER")


# v2 -> v3: savings_opportunities is purely additive (CREATE IF NOT EXISTS covers it).
# v3 -> v4: rebook_sessions + rebook_events, also purely additive.
# v5 -> v6: check_traces, also purely additive.
# v6 -> v7: users table + bookings.user_id (US-029).
# v7 -> v8: invite_codes table, also purely additive (US-026) — no migrate
# function needed; schema.sql's CREATE TABLE IF NOT EXISTS covers it, same as
# v3/v4/v6.
# v8 -> v9: users.telegram_username optional display metadata (US-063).
# v9 -> v10: durable authenticated-mobile price provenance (US-087).
# v10 -> v11: destructive booking cutover + authoritative synchronized inventory.
# v11 -> v12: persisted per-user randomized schedule slots (ADR-029), additive.
# v12 -> v13: caller-scoped inventory recovery audit columns, additive.
# v13 -> v14: model spend/qualification ledgers, additive (dropped again in v24).
# v14 -> v15: DOM-drift incidents, alert state, and encrypted diagnostics.
# v15 -> v16: redacted agentic canary, promotion, and disclosure consent.
# v16 -> v17: content-free agentic inventory execution metrics.
# v17 -> v18: tag agentic price canary evidence by executor policy.
# v18 -> v19: paired Jev price comparisons, purely additive (intent 026).
# v19 -> v20: authoritative Jev price-run ledger, purely additive (ADR-056).
# v20 -> v21: booked meal plan on reservations and bookings (intent 027).
# v22 -> v23: booked total provenance (code or Jev) on reservations and bookings (ADR-060).
# v23 -> v24: drop the Claude spend/qualification ledgers and clear personal Anthropic keys.
# v24 -> v25: silent desktop price trial readings (intent 041), dropped again in v26.
# v25 -> v26: drop the retired desktop price trial's readings.
# v26 -> v27: car rentals: bookings.product_type admits 'car' + car_facts (intent 044).
# v27 -> v28: drop the retired paired Jev comparison tables (intent 026).
# v28 -> v29: reservation revision on checks and durable monitoring batches (ADR-075).
_MIGRATIONS: dict[int, Callable[[sqlite3.Connection], None]] = {
    2: _migrate_v2,
    5: _migrate_v5,
    7: _migrate_v7,
    9: _migrate_v9,
    10: _migrate_v10,
    11: _migrate_v11,
    12: _migrate_v12,
    13: _migrate_v13,
    15: _migrate_v15,
    16: _migrate_v16,
    17: _migrate_v17,
    18: _migrate_v18,
    21: _migrate_v21,
    23: _migrate_v23,
    24: _migrate_v24,
    26: _migrate_v26,
    27: _migrate_v27,
    28: _migrate_v28,
    29: _migrate_v29,
}


class SqliteStore:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> None:
        self._db_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        is_new = not self._db_path.exists()
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.row_factory = sqlite3.Row
        if is_new:
            self._db_path.chmod(0o600)
        self._apply_schema()

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> SqliteStore:
        self.connect()
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("Store not connected. Use connect() or a context manager.")
        return self._conn

    def _apply_schema(self) -> None:
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_meta ("
            "version INTEGER NOT NULL, applied_at TEXT NOT NULL)"
        )
        row = self.conn.execute("SELECT MAX(version) FROM schema_meta").fetchone()
        current: int | None = row[0]

        if current is not None and current < SCHEMA_VERSION:
            for version in range(current + 1, SCHEMA_VERSION + 1):
                migrate = _MIGRATIONS.get(version)
                if migrate is not None:
                    migrate(self.conn)
                self.conn.execute(
                    "INSERT INTO schema_meta (version, applied_at) VALUES (?, ?)",
                    (version, datetime.now(UTC).isoformat()),
                )

        self.conn.executescript(_SCHEMA_SQL.read_text())

        # Fresh init skips the migration loop entirely (schema.sql already
        # creates the v7 shape), so the owner row must still be created here;
        # a migrated database already has one and this is then a no-op.
        _ensure_owner_user(self.conn)

        if current is None:
            self.conn.execute(
                "INSERT INTO schema_meta (version, applied_at) VALUES (?, ?)",
                (SCHEMA_VERSION, datetime.now(UTC).isoformat()),
            )
        self.conn.commit()


class SqliteBookingRepository:
    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def get_by_id(self, booking_id: str) -> Booking | None:
        row = self._store.conn.execute(
            "SELECT * FROM bookings WHERE booking_id = ?", (booking_id,)
        ).fetchone()
        return self._row_to_booking(row) if row else None

    def list_active_for_user(self, user_id: int) -> list[Booking]:
        """US-029 scoping: only this user's active bookings — used by CLI/bot
        read paths so no query path can surface another user's data.
        """
        rows = self._store.conn.execute(
            "SELECT * FROM bookings WHERE status = 'active' AND user_id = ? "
            "ORDER BY registered_at DESC",
            (user_id,),
        ).fetchall()
        return [self._row_to_booking(r) for r in rows]

    def list_all_for_user(self, user_id: int) -> list[Booking]:
        rows = self._store.conn.execute(
            "SELECT * FROM bookings WHERE user_id = ? ORDER BY registered_at DESC",
            (user_id,),
        ).fetchall()
        return [self._row_to_booking(r) for r in rows]

    def get_owner_user_id(self, booking_id: str) -> int | None:
        """Resolve the local `user_id` that owns `booking_id` (US-030 alert
        routing). None if the booking doesn't exist.
        """
        row = self._store.conn.execute(
            "SELECT user_id FROM bookings WHERE booking_id = ?", (booking_id,)
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _row_to_booking(self, row: sqlite3.Row) -> Booking:
        deadline_str: str | None = row["refund_deadline"]
        occupancy = (
            Occupancy(
                adults=row["occ_adults"],
                children=row["occ_children"] if row["occ_children"] is not None else 0,
                rooms=row["occ_rooms"] if row["occ_rooms"] is not None else 1,
            )
            if row["occ_adults"] is not None
            else None
        )
        return Booking(
            booking_id=row["booking_id"],
            platform=Platform(row["platform"]),
            product_type=ProductType(row["product_type"]),
            confirmation_id=ConfirmationId(row["confirmation_id"]),
            property=Property(
                name=row["property_name"],
                booking_com_ref=row["property_ref"],
            ),
            stay_dates=StayDates(
                check_in=date.fromisoformat(row["check_in"]),
                check_out=date.fromisoformat(row["check_out"]),
            ),
            room_type=RoomType(label=row["room_type"]),
            baseline_price=Money(
                amount=Decimal(row["baseline_amount"]),
                currency=row["baseline_currency"],
            ),
            refundability=RefundabilityPolicy(
                is_refundable=bool(row["refundable"]),
                note=row["refund_note"],
                deadline=date.fromisoformat(deadline_str) if deadline_str else None,
            ),
            registered_at=datetime.fromisoformat(row["registered_at"]),
            status=BookingStatus(row["status"]),
            occupancy=occupancy,
            meal_plan=MealPlan.parse(row["meal_plan"]),
            baseline_source=row["baseline_source"],
            car_facts=CarFacts.from_json(row["car_facts"]) if row["car_facts"] else None,
        )


_MAX_RECOVERY_TRACE_JSON_BYTES = 131_072


def _serialize_inventory_recovery_audit(
    audit: InventoryRecoveryAudit,
) -> tuple[str, str, str, str, str]:
    providers_json = json.dumps(list(audit.providers), separators=(",", ":"))
    models_json = json.dumps(list(audit.models), separators=(",", ":"))
    roles_json = json.dumps(list(audit.roles), separators=(",", ":"))
    prompts_json = json.dumps(list(audit.prompt_versions), separators=(",", ":"))
    trace_json = json.dumps(
        [event.as_dict() for event in audit.trace],
        separators=(",", ":"),
        sort_keys=True,
    )
    if len(trace_json.encode()) > _MAX_RECOVERY_TRACE_JSON_BYTES:
        raise ValueError("Inventory recovery trace exceeds the persistence limit")
    return providers_json, models_json, roles_json, prompts_json, trace_json


def _load_recovery_code_list(raw: object, *, field_name: str) -> tuple[str, ...]:
    if not isinstance(raw, str):
        raise ValueError(f"Stored inventory recovery {field_name} are invalid")
    try:
        values = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Stored inventory recovery {field_name} are invalid") from exc
    if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
        raise ValueError(f"Stored inventory recovery {field_name} are invalid")
    return tuple(values)


def _load_recovery_trace(raw: object) -> tuple[InventoryRecoveryTraceEvent, ...]:
    if not isinstance(raw, str) or len(raw.encode()) > _MAX_RECOVERY_TRACE_JSON_BYTES:
        raise ValueError("Stored inventory recovery trace is invalid")
    try:
        values = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Stored inventory recovery trace is invalid") from exc
    if not isinstance(values, list):
        raise ValueError("Stored inventory recovery trace is invalid")
    events: list[InventoryRecoveryTraceEvent] = []
    for value in values:
        if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
            raise ValueError("Stored inventory recovery trace is invalid")
        event: dict[str, str | bool | int] = {}
        for key, item in value.items():
            if isinstance(item, str) or type(item) in {bool, int}:
                event[key] = item
            else:
                raise ValueError("Stored inventory recovery trace is invalid")
        events.append(InventoryRecoveryTraceEvent.from_mapping(event))
    return tuple(events)


def _inventory_recovery_audit_from_row(
    row: sqlite3.Row,
) -> InventoryRecoveryAudit | None:
    outcome = row["recovery_outcome"]
    if outcome is None:
        return None
    integer_fields = (
        "recovery_llm_calls",
        "recovery_input_tokens",
        "recovery_output_tokens",
        "recovery_action_count",
        "recovery_duration_ms",
    )
    if any(type(row[field]) is not int for field in integer_fields):
        raise ValueError("Stored inventory recovery counters are invalid")
    return InventoryRecoveryAudit(
        outcome=InventoryRecoveryOutcome(outcome),
        step=row["recovery_step"],
        providers=_load_recovery_code_list(row["recovery_providers_json"], field_name="providers"),
        models=_load_recovery_code_list(row["recovery_models_json"], field_name="models"),
        roles=_load_recovery_code_list(row["recovery_roles_json"], field_name="roles"),
        prompt_versions=_load_recovery_code_list(
            row["recovery_prompt_versions_json"], field_name="prompt versions"
        ),
        llm_calls_used=row["recovery_llm_calls"],
        input_tokens=row["recovery_input_tokens"],
        output_tokens=row["recovery_output_tokens"],
        action_count=row["recovery_action_count"],
        duration_ms=row["recovery_duration_ms"],
        trace=_load_recovery_trace(row["recovery_trace_json"]),
    )


class SqliteAccountReservationRepository:
    """Atomic account-inventory reconciliation (ADRs 027-028)."""

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def reconcile(
        self,
        *,
        user_id: int,
        run_id: str,
        trigger: SynchronizationTrigger,
        session_revision: str,
        result: InventoryDiscoveryResult,
        observed_at: datetime,
    ) -> SynchronizationReport:
        conn = self._store.conn
        decisions = [
            (observation, evaluate_eligibility(observation, today=observed_at.date()))
            for observation in result.observations
        ]
        eligible_count = sum(decision.is_eligible for _, decision in decisions)
        report = SynchronizationReport(
            run_id=run_id,
            completeness=result.completeness,
            discovered=len(decisions),
            eligible=eligible_count,
            ineligible=len(decisions) - eligible_count,
            failure_code=result.failure_code,
            failure_detail=result.failure_detail,
        )
        conn.execute("BEGIN IMMEDIATE")
        try:
            if (
                result.reconciliation_user_id is not None
                and result.reconciliation_user_id != user_id
            ):
                raise sqlite3.IntegrityError("Inventory reconciliation caller binding differs")
            owner = conn.execute(
                "SELECT access_state FROM users WHERE user_id = ?", (user_id,)
            ).fetchone()
            if owner is None or owner["access_state"] != UserAccessState.ACTIVE.value:
                raise PermissionError("Synchronization owner is no longer an active user")
            conn.execute(
                """
                INSERT INTO booking_sync_runs (
                    run_id, user_id, trigger, started_at, completed_at,
                    completeness, failure_code, failure_detail,
                    discovered_count, eligible_count, ineligible_count,
                    session_revision
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    user_id,
                    trigger.value,
                    observed_at.isoformat(),
                    observed_at.isoformat(),
                    result.completeness.value,
                    result.failure_code.value if result.failure_code else None,
                    (result.failure_detail or "")[:500] or None,
                    report.discovered,
                    report.eligible,
                    report.ineligible,
                    session_revision,
                ),
            )
            if result.completeness is not InventoryCompleteness.FAILED:
                for observation, decision in decisions:
                    self._upsert_observation(
                        conn,
                        user_id=user_id,
                        run_id=run_id,
                        observation=observation,
                        decision=decision,
                        observed_at=observed_at,
                        trusted_cancellation=(
                            observation.confirmation_id in result.trusted_cancelled_confirmation_ids
                        ),
                    )
                # Agentic positives may intentionally carry only enough semantic evidence to
                # identify a saved row.  The safe merge above restores established facts and can
                # therefore change eligibility.  Report the persisted post-merge result rather
                # than the pre-merge sparse candidate.
                persisted_eligible = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM account_reservations "
                        "WHERE user_id = ? AND last_sync_run_id = ? "
                        "AND eligibility_status = ?",
                        (user_id, run_id, EligibilityStatus.ELIGIBLE.value),
                    ).fetchone()[0]
                )
                report = replace(
                    report,
                    eligible=persisted_eligible,
                    ineligible=report.discovered - persisted_eligible,
                )
                conn.execute(
                    "UPDATE booking_sync_runs SET eligible_count = ?, ineligible_count = ? "
                    "WHERE run_id = ? AND user_id = ?",
                    (report.eligible, report.ineligible, run_id, user_id),
                )
                if result.completeness is InventoryCompleteness.COMPLETE:
                    self._mark_unseen_absent(
                        conn, user_id, run_id, observed_at,
                        lifecycles=result.reconciliation_lifecycles,
                    )
            conn.commit()
        except sqlite3.IntegrityError as error:
            conn.rollback()
            # Field names only: no reservation content reaches the ordinary logs.
            logger.warning(
                "Inventory persistence conflict run_id=%s user_id=%s: %s", run_id, user_id, error,
            )
            failed = SynchronizationReport(
                run_id=run_id,
                completeness=InventoryCompleteness.FAILED,
                discovered=report.discovered,
                eligible=0,
                ineligible=report.discovered,
                failure_code=SynchronizationFailureCode.PERSISTENCE_CONFLICT,
                failure_detail=(
                    "The synchronized reservation identities conflict with existing "
                    "caller-scoped state."
                ),
            )
            conn.execute(
                """
                INSERT INTO booking_sync_runs (
                    run_id, user_id, trigger, started_at, completed_at,
                    completeness, failure_code, failure_detail,
                    discovered_count, eligible_count, ineligible_count,
                    session_revision
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    user_id,
                    trigger.value,
                    observed_at.isoformat(),
                    observed_at.isoformat(),
                    failed.completeness.value,
                    SynchronizationFailureCode.PERSISTENCE_CONFLICT.value,
                    failed.failure_detail,
                    failed.discovered,
                    failed.eligible,
                    failed.ineligible,
                    session_revision,
                ),
            )
            conn.commit()
            return failed
        except Exception:
            conn.rollback()
            raise
        return report

    def list_for_user(self, user_id: int) -> list[AccountReservation]:
        rows = self._store.conn.execute(
            "SELECT * FROM account_reservations WHERE user_id = ? "
            "ORDER BY COALESCE(check_in, '9999-12-31'), first_observed_at",
            (user_id,),
        ).fetchall()
        return [self._row_to_account_reservation(row) for row in rows]

    def latest_run_for_user(self, user_id: int) -> SynchronizationReport | None:
        row = self._store.conn.execute(
            "SELECT s.*, e.terminal_status AS inventory_terminal_status "
            "FROM booking_sync_runs s LEFT JOIN agentic_inventory_executions e "
            "ON e.run_id = s.run_id AND e.user_id = s.user_id WHERE s.user_id = ? "
            "ORDER BY s.completed_at DESC, s.rowid DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        if row is None:
            return None
        audit = _inventory_recovery_audit_from_row(row)
        code = SynchronizationFailureCode(row["failure_code"]) if row["failure_code"] else None
        return SynchronizationReport(
            run_id=row["run_id"],
            completeness=InventoryCompleteness(row["completeness"]),
            discovered=row["discovered_count"],
            eligible=row["eligible_count"],
            ineligible=row["ineligible_count"],
            failure_code=code,
            failure_detail=row["failure_detail"],
            upcoming_empty_observed=(
                row["inventory_terminal_status"] == "empty_upcoming"
                and row["completeness"] == InventoryCompleteness.INCOMPLETE.value
                and row["discovered_count"] == 0
                and code is None
            ),
            recovery_outcome=(
                audit.outcome if audit is not None else InventoryRecoveryOutcome.NOT_NEEDED
            ),
            recovery_step=audit.step if audit is not None else None,
            llm_calls_used=audit.llm_calls_used if audit is not None else 0,
            recovery_audit=audit,
        )

    def positively_observed_booking_ids_for_run(
        self,
        *,
        user_id: int,
        run_id: str,
    ) -> tuple[str, ...]:
        """Return active monitoring projections positively observed in this exact run.

        Complete reconciliation also stamps unseen rows with the current run id
        when marking them absent. Requiring eligible, non-absent reservation
        state and an active projection prevents those negative observations from
        being mistaken for positive evidence.
        """
        if type(user_id) is not int or user_id <= 0:
            raise ValueError("user_id must be a positive integer")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("Synchronization run id must be non-empty")
        rows = self._store.conn.execute(
            """
            SELECT ar.monitoring_booking_id
            FROM account_reservations AS ar
            JOIN bookings AS b
              ON b.booking_id = ar.monitoring_booking_id
             AND b.user_id = ar.user_id
            WHERE ar.user_id = ?
              AND ar.last_sync_run_id = ?
              AND ar.monitoring_booking_id IS NOT NULL
              AND ar.eligibility_status = 'eligible'
              AND ar.remote_lifecycle != 'absent'
              AND b.status = 'active'
            ORDER BY ar.monitoring_booking_id
            """,
            (user_id, run_id),
        ).fetchall()
        return tuple(str(row["monitoring_booking_id"]) for row in rows)

    def attach_recovery_audit(
        self,
        *,
        user_id: int,
        run_id: str,
        audit: InventoryRecoveryAudit,
    ) -> None:
        """Attach one complete redacted audit to a caller-owned sync run."""
        if not run_id.strip():
            raise ValueError("Synchronization run id must be non-empty")
        (
            providers_json,
            models_json,
            roles_json,
            prompts_json,
            trace_json,
        ) = _serialize_inventory_recovery_audit(audit)
        cursor = self._store.conn.execute(
            """
            UPDATE booking_sync_runs
            SET recovery_outcome = ?, recovery_step = ?, recovery_providers_json = ?,
                recovery_models_json = ?, recovery_roles_json = ?,
                recovery_prompt_versions_json = ?, recovery_llm_calls = ?,
                recovery_input_tokens = ?, recovery_output_tokens = ?,
                recovery_action_count = ?, recovery_duration_ms = ?,
                recovery_trace_json = ?
            WHERE user_id = ? AND run_id = ? AND recovery_outcome IS NULL
            """,
            (
                audit.outcome.value,
                audit.step,
                providers_json,
                models_json,
                roles_json,
                prompts_json,
                audit.llm_calls_used,
                audit.input_tokens,
                audit.output_tokens,
                audit.action_count,
                audit.duration_ms,
                trace_json,
                user_id,
                run_id,
            ),
        )
        if cursor.rowcount != 1:
            existing_row = self._store.conn.execute(
                "SELECT * FROM booking_sync_runs WHERE user_id = ? AND run_id = ?",
                (user_id, run_id),
            ).fetchone()
            self._store.conn.rollback()
            if existing_row is None:
                raise LookupError("Caller-scoped synchronization run was not found")
            if _inventory_recovery_audit_from_row(existing_row) == audit:
                return
            raise ValueError("Synchronization recovery audit is already attached")
        self._store.conn.commit()

    def recovery_audit_for_run(self, *, user_id: int, run_id: str) -> InventoryRecoveryAudit | None:
        """Return only the audit attached to the caller-owned run."""
        if not run_id.strip():
            raise ValueError("Synchronization run id must be non-empty")
        row = self._store.conn.execute(
            "SELECT * FROM booking_sync_runs WHERE user_id = ? AND run_id = ?",
            (user_id, run_id),
        ).fetchone()
        if row is None:
            return None
        return _inventory_recovery_audit_from_row(row)

    def _upsert_observation(
        self,
        conn: sqlite3.Connection,
        *,
        user_id: int,
        run_id: str,
        observation: ReservationObservation,
        decision: EligibilityDecision,
        observed_at: datetime,
        trusted_cancellation: bool = False,
    ) -> None:
        fingerprint = remote_key_hash(user_id, observation.remote_id)
        existing = conn.execute(
            "SELECT * FROM account_reservations WHERE user_id = ? AND remote_key_hash = ?",
            (user_id, fingerprint),
        ).fetchone()
        if (
            existing is None
            and observation.extraction_method == "agentic_inventory"
            and observation.confirmation_id is not None
        ):
            # The legacy inventory may key the same reservation by Booking's internal reservation
            # ID while the semantic executor can safely recover only its visible confirmation ID.
            # Reconcile through the caller-scoped unique confirmation before considering an insert;
            # the existing agentic conflict checks below still protect every established fact.
            existing = conn.execute(
                "SELECT * FROM account_reservations "
                "WHERE user_id = ? AND confirmation_id = ? AND product_type = ?",
                (user_id, observation.confirmation_id, observation.product_type.value),
            ).fetchone()
        if existing is not None and observation.extraction_method == "agentic_inventory":
            conflicts = self._agentic_observation_conflicts(
                existing, observation, observed_at=observed_at,
                trusted_cancellation=trusted_cancellation,
            )
            if conflicts:
                raise sqlite3.IntegrityError(
                    "Agentic inventory conflicts with last-safe reservation facts: "
                    + ", ".join(conflicts)
                )
            observation = self._merge_agentic_existing_observation(
                existing,
                observation,
                observed_at=observed_at,
                trusted_cancellation=trusted_cancellation,
            )
            observed_date = (
                observed_at.astimezone(UTC).date()
                if observed_at.tzinfo is not None and observed_at.utcoffset() is not None
                else observed_at.date()
            )
            decision = evaluate_eligibility(observation, today=observed_date)
        if existing is not None and observation.extraction_method == "llm_inventory":
            self._merge_assisted_existing_observation(
                conn,
                existing=existing,
                run_id=run_id,
                observation=observation,
                observed_at=observed_at,
            )
            return
        monitoring_booking_id = (
            str(existing["monitoring_booking_id"])
            if existing is not None and existing["monitoring_booking_id"]
            else None
        )
        meal_plan, meal_plan_text = self._meal_plan_to_store(existing, observation)
        total_source = observation.booked_total_source if observation.booked_total else "code"
        if decision.is_eligible:
            monitoring_booking_id = self._upsert_projection(
                conn,
                user_id=user_id,
                existing_booking_id=monitoring_booking_id,
                observation=observation,
                observed_at=observed_at,
            )
            # Kept out of the projection's change detection: recording a meal plan or the total's
            # source does not invalidate a saved opportunity.
            conn.execute(
                "UPDATE bookings SET meal_plan = ?, baseline_source = ? "
                "WHERE booking_id = ? AND user_id = ?",
                (meal_plan, total_source, monitoring_booking_id, user_id),
            )
        elif monitoring_booking_id is not None:
            self._archive_projection(conn, monitoring_booking_id)

        values = self._observation_values(observation, decision)
        if existing is None:
            conn.execute(
                """
                INSERT INTO account_reservations (
                    account_reservation_id, user_id, remote_key_hash,
                    confirmation_id, property_name, property_ref, check_in, check_out,
                    room_type, baseline_amount, baseline_currency, refundable,
                    refund_note, refund_deadline, occ_adults, occ_children, occ_rooms,
                    remote_lifecycle, eligibility_status, eligibility_reasons,
                    product_type, car_facts,
                    snapshot_revision, first_observed_at, last_observed_at,
                    last_sync_run_id, monitoring_booking_id, meal_plan, meal_plan_text,
                    booked_total_source
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1,
                    ?, ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    str(uuid.uuid4()),
                    user_id,
                    fingerprint,
                    *values,
                    observed_at.isoformat(),
                    observed_at.isoformat(),
                    run_id,
                    monitoring_booking_id,
                    meal_plan,
                    meal_plan_text,
                    total_source,
                ),
            )
            return

        current = tuple(
            existing[column]
            for column in (
                "confirmation_id",
                "property_name",
                "property_ref",
                "check_in",
                "check_out",
                "room_type",
                "baseline_amount",
                "baseline_currency",
                "refundable",
                "refund_note",
                "refund_deadline",
                "occ_adults",
                "occ_children",
                "occ_rooms",
                "remote_lifecycle",
                "eligibility_status",
                "eligibility_reasons",
                "product_type",
                "car_facts",
            )
        )
        changed = current != values or (
            existing["meal_plan"], existing["meal_plan_text"], existing["booked_total_source"]
        ) != (meal_plan, meal_plan_text, total_source)
        conn.execute(
            """
            UPDATE account_reservations SET
                confirmation_id = ?, property_name = ?, property_ref = ?,
                check_in = ?, check_out = ?, room_type = ?,
                baseline_amount = ?, baseline_currency = ?, refundable = ?,
                refund_note = ?, refund_deadline = ?,
                occ_adults = ?, occ_children = ?, occ_rooms = ?,
                remote_lifecycle = ?, eligibility_status = ?,
                eligibility_reasons = ?, product_type = ?, car_facts = ?,
                snapshot_revision = snapshot_revision + ?,
                last_observed_at = ?, last_sync_run_id = ?,
                monitoring_booking_id = ?, meal_plan = ?, meal_plan_text = ?,
                booked_total_source = ?
            WHERE account_reservation_id = ?
            """,
            (
                *values,
                1 if changed else 0,
                observed_at.isoformat(),
                run_id,
                monitoring_booking_id,
                meal_plan,
                meal_plan_text,
                total_source,
                existing["account_reservation_id"],
            ),
        )

    @staticmethod
    def _agentic_lifecycle_progresses(
        existing: sqlite3.Row,
        observation: ReservationObservation,
        *,
        observed_at: datetime,
    ) -> bool:
        """Allow dated progress or reappearance with unchanged identity and host UTC time."""
        if (
            not observation.confirmation_id
            or observation.confirmation_id != existing["confirmation_id"]
            or observation.check_in is None or observation.check_out is None
            or observation.check_in >= observation.check_out
            or observation.check_in.isoformat() != existing["check_in"]
            or observation.check_out.isoformat() != existing["check_out"]
            or observed_at.tzinfo is None or observed_at.utcoffset() is None
        ):
            return False
        transition = (existing["remote_lifecycle"], observation.lifecycle)
        allowed = {
            (ReservationLifecycle.UPCOMING.value, ReservationLifecycle.CURRENT),
            (ReservationLifecycle.UPCOMING.value, ReservationLifecycle.COMPLETED),
            (ReservationLifecycle.CURRENT.value, ReservationLifecycle.COMPLETED),
            (ReservationLifecycle.ABSENT.value, ReservationLifecycle.UPCOMING),
            (ReservationLifecycle.ABSENT.value, ReservationLifecycle.CURRENT),
        }
        if transition not in allowed:
            return False
        today = observed_at.astimezone(UTC).date()
        if observation.lifecycle is ReservationLifecycle.UPCOMING:
            return today < observation.check_in
        if observation.lifecycle is ReservationLifecycle.CURRENT:
            return observation.check_in <= today < observation.check_out
        return observation.check_out <= today

    @staticmethod
    def _trusted_cancellation_matches(
        existing: sqlite3.Row, observation: ReservationObservation, trusted_cancellation: bool,
    ) -> bool:
        return (
            trusted_cancellation
            and observation.lifecycle is ReservationLifecycle.CANCELLED
            and observation.confirmation_id is not None
            and observation.confirmation_id == existing["confirmation_id"]
            and observation.product_type.value == existing["product_type"]
            and (
                observation.product_type is not ProductType.CAR
                or (observation.property_ref is not None
                    and observation.property_ref == existing["property_ref"])
            )
        )

    @classmethod
    def _agentic_observation_conflicts(
        cls,
        existing: sqlite3.Row,
        observation: ReservationObservation,
        *,
        observed_at: datetime,
        trusted_cancellation: bool = False,
    ) -> tuple[str, ...]:
        """Name the explicit model facts that disagree with persisted last-safe authority.

        Identity, stay, room, occupancy, money, and refundability facts are authoritative once
        saved. The property name and reference also drive price checks. A reference may differ
        only as another rendering of the same recognized Booking hotel URL (locale suffix or
        host); the stored reference is kept. A new name is accepted only when that URL proof
        holds and a code-owned reader took the name and URL from one verified page anchor, so
        provider output cannot rename a saved hotel. A booked total may differ only when a
        code-owned reader reconciled it on the confirmation page, which is the amount the guest
        actually owes; a provider-submitted total cannot replace a saved one. Any other
        difference fails closed.
        """

        def _different(column: str, observed: object | None) -> bool:
            stored = existing[column]
            return observed is not None and stored is not None and str(observed) != str(stored)

        # A car and a hotel are never the same reservation (ADR-068); a car's property_ref is its
        # reservation URL, so the equality rules below already treat it as an exact identity.
        conflicts: list[str] = (
            ["product_type"] if existing["product_type"] != observation.product_type.value else []
        )
        checks: tuple[tuple[str, object | None], ...] = (
            ("confirmation_id", observation.confirmation_id),
        )
        if not cls._stay_facts_trusted(existing, observation):
            checks += (
                ("check_in", observation.check_in.isoformat() if observation.check_in else None),
                ("check_out", observation.check_out.isoformat() if observation.check_out else None),
                ("room_type", observation.room_type),
                (
                    "refund_deadline",
                    observation.refund_deadline.isoformat()
                    if observation.refund_deadline
                    else None,
                ),
                ("occ_adults", observation.occupancy.adults if observation.occupancy else None),
                ("occ_children", observation.occupancy.children if observation.occupancy else None),
                ("occ_rooms", observation.occupancy.rooms if observation.occupancy else None),
            )
        conflicts.extend(column for column, observed in checks if _different(column, observed))
        same_hotel = cls._same_recognized_hotel(existing["property_ref"], observation.property_ref)
        if _different("property_ref", observation.property_ref) and not same_hotel:
            conflicts.append("property_ref")
        if _different("property_name", observation.property_name) and not (
            same_hotel and observation.property_anchor_verified
        ):
            conflicts.append("property_name")
        if (
            observation.lifecycle is not ReservationLifecycle.UNKNOWN
            and existing["remote_lifecycle"] != ReservationLifecycle.UNKNOWN.value
            and existing["remote_lifecycle"] != observation.lifecycle.value
            and not cls._agentic_lifecycle_progresses(
                existing, observation, observed_at=observed_at,
            )
            and not cls._trusted_cancellation_matches(
                existing, observation, trusted_cancellation,
            )
        ):
            conflicts.append("remote_lifecycle")
        if (
            observation.booked_total is not None
            and not observation.booked_total_verified
        ):
            stored_amount = existing["baseline_amount"]
            stored_currency = existing["baseline_currency"]
            if stored_amount is not None and Decimal(str(stored_amount)) != (
                observation.booked_total.amount
            ):
                conflicts.append("baseline_amount")
            if stored_currency is not None and str(stored_currency) != (
                observation.booked_total.currency
            ):
                conflicts.append("baseline_currency")
        if (
            observation.refundable is not None
            and existing["refundable"] is not None
            and not cls._stay_facts_trusted(existing, observation)
        ):
            if bool(existing["refundable"]) is not observation.refundable:
                conflicts.append("refundable")
        return tuple(conflicts)

    @classmethod
    def _stay_facts_trusted(
        cls, existing: sqlite3.Row, observation: ReservationObservation,
    ) -> bool:
        """Code-read facts of a complete upcoming stay at the same hotel replace saved ones."""
        stored_ref = existing["property_ref"]
        return (
            observation.stay_facts_verified
            and observation.lifecycle is ReservationLifecycle.UPCOMING
            and observation.check_in is not None
            and observation.check_out is not None
            and observation.property_ref is not None
            and (
                stored_ref is None
                or stored_ref == observation.property_ref
                or cls._same_recognized_hotel(stored_ref, observation.property_ref)
            )
        )

    @staticmethod
    def _same_recognized_hotel(stored: object | None, observed: str | None) -> bool:
        """Prove one hotel from two recognized Booking URLs, ignoring host and locale suffix."""
        if stored is None or observed is None:
            return False
        stored_identity = english_booking_property_identity(str(stored))
        observed_identity = english_booking_property_identity(observed)
        return (
            stored_identity is not None
            and observed_identity is not None
            and stored_identity[1:] == observed_identity[1:]
        )

    @classmethod
    def _merge_agentic_existing_observation(
        cls,
        existing: sqlite3.Row,
        observation: ReservationObservation,
        *,
        observed_at: datetime,
        trusted_cancellation: bool = False,
    ) -> ReservationObservation:
        """Preserve established facts except for separately proven forward lifecycle progress."""
        same_hotel = cls._same_recognized_hotel(existing["property_ref"], observation.property_ref)
        stored_total = (
            Money(
                Decimal(str(existing["baseline_amount"])),
                str(existing["baseline_currency"]),
            )
            if existing["baseline_amount"] is not None
            and existing["baseline_currency"] is not None
            else None
        )
        stored_occupancy = (
            Occupancy(
                int(existing["occ_adults"]),
                int(existing["occ_children"]),
                int(existing["occ_rooms"]),
            )
            if existing["occ_adults"] is not None
            and existing["occ_children"] is not None
            and existing["occ_rooms"] is not None
            else None
        )
        stored_lifecycle = ReservationLifecycle(existing["remote_lifecycle"])
        stored_source = str(existing["booked_total_source"]) if stored_total else "code"
        lifecycle = (
            observation.lifecycle
            if stored_lifecycle is ReservationLifecycle.UNKNOWN
            or cls._agentic_lifecycle_progresses(existing, observation, observed_at=observed_at)
            or cls._trusted_cancellation_matches(existing, observation, trusted_cancellation)
            else stored_lifecycle
        )
        if cls._stay_facts_trusted(existing, observation):
            # A changed stay can change the total and refund terms, so facts this reading did not
            # state are cleared instead of carried over (ADR-059).
            dates_changed = (
                existing["check_in"] not in (None, str(observation.check_in))
                or existing["check_out"] not in (None, str(observation.check_out))
            )
            stay_changed = (
                dates_changed
                or (observation.room_type or existing["room_type"]) != existing["room_type"]
                or (observation.occupancy or stored_occupancy) != stored_occupancy
                # Changed car terms (times, depot, extras) can change the total and deadline.
                or (
                    observation.car_facts is not None and existing["car_facts"] is not None
                    and observation.car_facts.to_json() != existing["car_facts"]
                )
            )
            booked_total: Money | None
            if observation.booked_total_verified and observation.booked_total is not None:
                booked_total = observation.booked_total
                total_source = observation.booked_total_source
            elif stay_changed:
                booked_total, total_source = None, "code"
            else:
                booked_total, total_source = stored_total, stored_source
            stored_refundable = None if existing["refundable"] is None else bool(
                existing["refundable"]
            )
            stored_deadline = (
                date.fromisoformat(existing["refund_deadline"])
                if existing["refund_deadline"]
                else None
            )
            return replace(
                observation,
                lifecycle=lifecycle,
                confirmation_id=existing["confirmation_id"] or observation.confirmation_id,
                property_name=(
                    observation.property_name
                    if same_hotel and observation.property_anchor_verified
                    and observation.property_name
                    else existing["property_name"] or observation.property_name
                ),
                property_ref=existing["property_ref"] or observation.property_ref,
                room_type=observation.room_type or (
                    None if dates_changed else existing["room_type"]
                ),
                booked_total=booked_total,
                booked_total_source=total_source,
                refundable=(
                    observation.refundable
                    if observation.refundable is not None
                    else None if stay_changed else stored_refundable
                ),
                refund_note=observation.refund_note or (
                    "" if stay_changed else existing["refund_note"] or ""
                ),
                refund_deadline=observation.refund_deadline or (
                    None if stay_changed else stored_deadline
                ),
                occupancy=observation.occupancy or (None if dates_changed else stored_occupancy),
                # Car facts are code-read on every sync; an unreadable page suspends monitoring.
                car_facts=observation.car_facts,
            )
        # A reservation that was monitored had every fact, so a missing one was cleared by a change
        # and is held; provider output cannot release that hold. Others may fill first-time gaps.
        fill = (
            replace(
                observation,
                room_type=None, booked_total=None, refundable=None,
                refund_note="", refund_deadline=None, occupancy=None,
            )
            if existing["monitoring_booking_id"]
            else observation
        )
        fill_total: Money | None
        if observation.booked_total_verified and observation.booked_total is not None:
            fill_total, fill_source = observation.booked_total, observation.booked_total_source
        elif stored_total is not None:
            fill_total, fill_source = stored_total, stored_source
        else:
            fill_total = fill.booked_total
            fill_source = observation.booked_total_source if fill_total else "code"
        return replace(
            observation,
            lifecycle=lifecycle,
            confirmation_id=existing["confirmation_id"] or observation.confirmation_id,
            # A renamed hotel follows the live page only under URL proof and a code-owned anchor;
            # the conflict check has already rejected every other name difference. The stored
            # reference is kept so price validation keeps comparing against the same host.
            property_name=(
                observation.property_name
                if same_hotel and observation.property_anchor_verified
                and observation.property_name
                else existing["property_name"] or observation.property_name
            ),
            property_ref=existing["property_ref"] or observation.property_ref,
            check_in=(
                date.fromisoformat(existing["check_in"])
                if existing["check_in"]
                else observation.check_in
            ),
            check_out=(
                date.fromisoformat(existing["check_out"])
                if existing["check_out"]
                else observation.check_out
            ),
            room_type=existing["room_type"] or fill.room_type,
            # A total reconciled on the confirmation page replaces the saved one; the conflict
            # check has already rejected every other difference.
            booked_total=fill_total,
            booked_total_source=fill_source,
            refundable=(
                bool(existing["refundable"])
                if existing["refundable"] is not None
                else fill.refundable
            ),
            refund_note=existing["refund_note"] or fill.refund_note,
            refund_deadline=(
                date.fromisoformat(existing["refund_deadline"])
                if existing["refund_deadline"]
                else fill.refund_deadline
            ),
            occupancy=stored_occupancy or fill.occupancy,
            car_facts=(
                CarFacts.from_json(existing["car_facts"])
                if existing["car_facts"] and cls._trusted_cancellation_matches(
                    existing, observation, trusted_cancellation,
                )
                else observation.car_facts
            ),
        )

    @staticmethod
    def _merge_assisted_existing_observation(
        conn: sqlite3.Connection,
        *,
        existing: sqlite3.Row,
        run_id: str,
        observation: ReservationObservation,
        observed_at: datetime,
    ) -> None:
        """Retain grounded positive metadata without weakening stored authority."""
        additions = (
            observation.confirmation_id if existing["confirmation_id"] is None else None,
            observation.property_name if existing["property_name"] is None else None,
            observation.property_ref if existing["property_ref"] is None else None,
        )
        changed = any(value is not None for value in additions)
        conn.execute(
            """
            UPDATE account_reservations SET
                confirmation_id = COALESCE(confirmation_id, ?),
                property_name = COALESCE(property_name, ?),
                property_ref = COALESCE(property_ref, ?),
                snapshot_revision = snapshot_revision + ?,
                last_observed_at = ?, last_sync_run_id = ?
            WHERE account_reservation_id = ?
            """,
            (
                *additions,
                1 if changed else 0,
                observed_at.isoformat(),
                run_id,
                existing["account_reservation_id"],
            ),
        )

    @staticmethod
    def _meal_plan_to_store(
        existing: sqlite3.Row | None, observation: ReservationObservation
    ) -> tuple[str | None, str]:
        """Choose the meal plan to keep: a stated reading, else what is saved, else a silent one.

        An unknown reading never replaces a saved value, and a reading taken from a page that
        stated nothing never replaces one that a line on the page stated.
        """
        observed = (
            None if observation.meal_plan is MealPlan.UNKNOWN else observation.meal_plan.value
        )
        observed_text = observation.meal_plan_text
        if existing is None:
            return observed, observed_text
        stored_text = str(existing["meal_plan_text"] or "")
        if MealPlan.parse(existing["meal_plan"]) is MealPlan.UNKNOWN:
            # Keep unrecognized wording even while unknown; it explains why it is unknown.
            return observed, observed_text or ("" if observed is not None else stored_text)
        if observed is None or (stored_text and not observed_text):
            return str(existing["meal_plan"]), stored_text
        return observed, observed_text

    @staticmethod
    def _observation_values(
        observation: ReservationObservation, decision: EligibilityDecision
    ) -> tuple[Any, ...]:
        total = observation.booked_total
        occupancy = observation.occupancy
        return (
            observation.confirmation_id,
            observation.property_name,
            observation.property_ref,
            observation.check_in.isoformat() if observation.check_in else None,
            observation.check_out.isoformat() if observation.check_out else None,
            observation.room_type,
            str(total.amount) if total else None,
            total.currency if total else None,
            (
                1
                if observation.refundable is True
                else 0
                if observation.refundable is False
                else None
            ),
            observation.refund_note,
            (observation.refund_deadline.isoformat() if observation.refund_deadline else None),
            occupancy.adults if occupancy else None,
            occupancy.children if occupancy else None,
            occupancy.rooms if occupancy else None,
            observation.lifecycle.value,
            decision.status.value,
            json.dumps([reason.value for reason in decision.reasons]),
            observation.product_type.value,
            observation.car_facts.to_json() if observation.car_facts else None,
        )

    def _upsert_projection(
        self,
        conn: sqlite3.Connection,
        *,
        user_id: int,
        existing_booking_id: str | None,
        observation: ReservationObservation,
        observed_at: datetime,
    ) -> str:
        assert observation.confirmation_id is not None
        assert observation.property_name is not None
        assert observation.property_ref is not None
        assert observation.check_in is not None
        assert observation.check_out is not None
        assert observation.room_type is not None
        assert observation.booked_total is not None
        assert observation.refundable is True
        is_car = observation.product_type is ProductType.CAR
        assert is_car or observation.occupancy is not None
        assert not is_car or observation.car_facts is not None
        occupancy = observation.occupancy
        booking_id = existing_booking_id or str(uuid.uuid4())
        values = (
            observation.confirmation_id,
            observation.property_name,
            observation.property_ref,
            observation.check_in.isoformat(),
            observation.check_out.isoformat(),
            observation.room_type,
            str(observation.booked_total.amount),
            observation.booked_total.currency,
            observation.refund_note,
            (observation.refund_deadline.isoformat() if observation.refund_deadline else None),
            occupancy.adults if occupancy else None,
            occupancy.children if occupancy else None,
            occupancy.rooms if occupancy else None,
            observation.car_facts.to_json() if observation.car_facts else None,
        )
        existing = conn.execute(
            "SELECT confirmation_id, property_name, property_ref, check_in, check_out, "
            "room_type, baseline_amount, baseline_currency, refund_note, refund_deadline, "
            "occ_adults, occ_children, occ_rooms, car_facts, status "
            "FROM bookings WHERE booking_id = ?",
            (booking_id,),
        ).fetchone()
        if existing is None:
            conn.execute(
                """
                INSERT INTO bookings (
                    booking_id, platform, product_type, confirmation_id,
                    property_name, property_ref, check_in, check_out, room_type,
                    baseline_amount, baseline_currency, refundable, refund_note,
                    refund_deadline, registered_at, status,
                    occ_adults, occ_children, occ_rooms, car_facts, user_id
                ) VALUES (
                    ?, 'booking_com', ?, ?, ?, ?, ?, ?, ?, ?, ?, 1,
                    ?, ?, ?, 'active', ?, ?, ?, ?, ?
                )
                """,
                (
                    booking_id,
                    observation.product_type.value,
                    *values[:10],
                    observed_at.isoformat(),
                    *values[10:],
                    user_id,
                ),
            )
            return booking_id
        changed = tuple(existing[:14]) != values or existing["status"] != "active"
        conn.execute(
            """
            UPDATE bookings SET
                confirmation_id = ?, property_name = ?, property_ref = ?,
                check_in = ?, check_out = ?, room_type = ?,
                baseline_amount = ?, baseline_currency = ?, refundable = 1,
                refund_note = ?, refund_deadline = ?,
                occ_adults = ?, occ_children = ?, occ_rooms = ?, car_facts = ?,
                status = 'active'
            WHERE booking_id = ? AND user_id = ?
            """,
            (*values, booking_id, user_id),
        )
        if changed:
            conn.execute("DELETE FROM savings_opportunities WHERE booking_id = ?", (booking_id,))
        return booking_id

    @staticmethod
    def _archive_projection(conn: sqlite3.Connection, booking_id: str) -> None:
        cursor = conn.execute(
            "UPDATE bookings SET status = 'archived' WHERE booking_id = ? AND status != 'archived'",
            (booking_id,),
        )
        if cursor.rowcount:
            conn.execute("DELETE FROM savings_opportunities WHERE booking_id = ?", (booking_id,))

    def _mark_unseen_absent(
        self,
        conn: sqlite3.Connection,
        user_id: int,
        run_id: str,
        observed_at: datetime,
        *,
        lifecycles: frozenset[ReservationLifecycle] | None = None,
    ) -> None:
        lifecycle_filter = ""
        parameters: tuple[object, ...] = (user_id, run_id)
        if lifecycles is not None:
            lifecycle_values = tuple(sorted(lifecycle.value for lifecycle in lifecycles))
            placeholders = ",".join("?" for _ in lifecycle_values)
            lifecycle_filter = f" AND remote_lifecycle IN ({placeholders})"
            parameters += lifecycle_values
        rows = conn.execute(
            "SELECT account_reservation_id, monitoring_booking_id "
            "FROM account_reservations "
            "WHERE user_id = ? AND last_sync_run_id != ? "
            "AND remote_lifecycle != 'absent'" + lifecycle_filter,
            parameters,
        ).fetchall()
        for row in rows:
            if row["monitoring_booking_id"]:
                self._archive_projection(conn, row["monitoring_booking_id"])
            conn.execute(
                "UPDATE account_reservations SET remote_lifecycle = 'absent', "
                "eligibility_status = 'ineligible', eligibility_reasons = ?, "
                "snapshot_revision = snapshot_revision + 1, last_sync_run_id = ? "
                "WHERE account_reservation_id = ?",
                (
                    json.dumps([EligibilityReason.NOT_OBSERVED.value]),
                    run_id,
                    row["account_reservation_id"],
                ),
            )

    @staticmethod
    def _row_to_account_reservation(row: sqlite3.Row) -> AccountReservation:
        occupancy = (
            Occupancy(row["occ_adults"], row["occ_children"], row["occ_rooms"])
            if row["occ_adults"] is not None
            else None
        )
        total = (
            Money(Decimal(row["baseline_amount"]), row["baseline_currency"])
            if row["baseline_amount"] is not None and row["baseline_currency"]
            else None
        )
        observation = ReservationObservation(
            remote_id=row["remote_key_hash"],
            confirmation_id=row["confirmation_id"],
            lifecycle=ReservationLifecycle(row["remote_lifecycle"]),
            property_name=row["property_name"],
            property_ref=row["property_ref"],
            check_in=date.fromisoformat(row["check_in"]) if row["check_in"] else None,
            check_out=date.fromisoformat(row["check_out"]) if row["check_out"] else None,
            room_type=row["room_type"],
            booked_total=total,
            refundable=(bool(row["refundable"]) if row["refundable"] is not None else None),
            refund_note=row["refund_note"],
            refund_deadline=(
                date.fromisoformat(row["refund_deadline"]) if row["refund_deadline"] else None
            ),
            occupancy=occupancy,
            observed_at=datetime.fromisoformat(row["last_observed_at"]),
            extraction_method="persisted",
            meal_plan=MealPlan.parse(row["meal_plan"]),
            meal_plan_text=row["meal_plan_text"],
            booked_total_source=row["booked_total_source"],
            product_type=ProductType(row["product_type"]),
            car_facts=CarFacts.from_json(row["car_facts"]) if row["car_facts"] else None,
        )
        reasons = tuple(
            EligibilityReason(value) for value in json.loads(row["eligibility_reasons"])
        )
        return AccountReservation(
            account_reservation_id=row["account_reservation_id"],
            user_id=row["user_id"],
            remote_key_hash=row["remote_key_hash"],
            observation=observation,
            eligibility=EligibilityDecision(EligibilityStatus(row["eligibility_status"]), reasons),
            monitoring_booking_id=row["monitoring_booking_id"],
            first_observed_at=datetime.fromisoformat(row["first_observed_at"]),
            last_observed_at=datetime.fromisoformat(row["last_observed_at"]),
            snapshot_revision=row["snapshot_revision"],
            last_sync_run_id=row["last_sync_run_id"],
        )


class SqliteInventoryExecutionMetricsRepository:
    """Caller-scoped, content-free metrics for agentic inventory execution."""

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def record(self, metrics: InventoryExecutionMetrics) -> None:
        run = self._store.conn.execute(
            "SELECT 1 FROM booking_sync_runs WHERE run_id = ? AND user_id = ?",
            (metrics.run_id, metrics.user_id),
        ).fetchone()
        if run is None:
            raise LookupError("Caller-scoped synchronization run was not found")
        cursor = self._store.conn.execute(
            """
            INSERT INTO agentic_inventory_executions (
                run_id, user_id, source, terminal_status, accepted_count,
                rejected_count, scope_count, page_count, detail_count,
                semantic_action_count, computer_action_count, input_tokens,
                output_tokens, model_cost_micro_usd, latency_ms, fallback_used,
                safety_codes_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id, user_id) DO NOTHING
            """,
            (
                metrics.run_id,
                metrics.user_id,
                metrics.source,
                metrics.terminal_status,
                metrics.accepted_count,
                metrics.rejected_count,
                metrics.scope_count,
                metrics.page_count,
                metrics.detail_count,
                metrics.semantic_action_count,
                metrics.computer_action_count,
                metrics.input_tokens,
                metrics.output_tokens,
                metrics.model_cost_micro_usd,
                metrics.latency_ms,
                int(metrics.fallback_used),
                json.dumps(metrics.safety_codes, separators=(",", ":")),
            ),
        )
        if cursor.rowcount == 0:
            existing = self.get_for_run(user_id=metrics.user_id, run_id=metrics.run_id)
            self._store.conn.rollback()
            if existing == metrics:
                return
            raise ValueError("Inventory execution metrics are already recorded for this run")
        self._store.conn.commit()

    def get_for_run(
        self,
        *,
        user_id: int,
        run_id: str,
    ) -> InventoryExecutionMetrics | None:
        if type(user_id) is not int or user_id <= 0:
            raise ValueError("user_id must be a positive integer")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("Synchronization run id must be non-empty")
        row = self._store.conn.execute(
            "SELECT * FROM agentic_inventory_executions WHERE run_id = ? AND user_id = ?",
            (run_id, user_id),
        ).fetchone()
        if row is None:
            return None
        raw_safety_codes = json.loads(row["safety_codes_json"])
        if not isinstance(raw_safety_codes, list) or any(
            not isinstance(code, str) for code in raw_safety_codes
        ):
            raise ValueError("Stored inventory safety codes are invalid")
        return InventoryExecutionMetrics(
            run_id=str(row["run_id"]),
            user_id=int(row["user_id"]),
            source=str(row["source"]),
            terminal_status=str(row["terminal_status"]),
            accepted_count=int(row["accepted_count"]),
            rejected_count=int(row["rejected_count"]),
            scope_count=int(row["scope_count"]),
            page_count=int(row["page_count"]),
            detail_count=int(row["detail_count"]),
            semantic_action_count=int(row["semantic_action_count"]),
            computer_action_count=int(row["computer_action_count"]),
            input_tokens=int(row["input_tokens"]),
            output_tokens=int(row["output_tokens"]),
            model_cost_micro_usd=int(row["model_cost_micro_usd"]),
            latency_ms=int(row["latency_ms"]),
            fallback_used=bool(row["fallback_used"]),
            safety_codes=tuple(raw_safety_codes),
        )


class SqliteCheckHistoryRepository:
    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def add(self, result: CheckResult) -> None:
        ri = result.refund_indicators
        ef = result.extracted_fields
        self._store.conn.execute(
            """
            INSERT INTO check_history (
                check_id, booking_id, checked_at, outcome, extraction_method,
                live_amount, live_currency, refundable, cancellation_deadline,
                refund_raw_text, extracted_property, extracted_room,
                extracted_check_in, extracted_check_out, failure_code, failure_detail,
                source_channel, source_device_profile, source_session_revision,
                source_authentication, source_genius_evidence, source_observed_at,
                reservation_revision
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                (SELECT snapshot_revision FROM account_reservations WHERE monitoring_booking_id = ?)
            )
            """,
            (
                result.check_id,
                result.booking_id,
                result.checked_at.isoformat(),
                result.outcome.value,
                result.extraction_method.value,
                str(result.live_price.amount) if result.live_price else None,
                result.live_price.currency if result.live_price else None,
                (None if ri is None or ri.is_refundable is None else int(ri.is_refundable)),
                (ri.cancellation_deadline.isoformat() if ri and ri.cancellation_deadline else None),
                ri.raw_text if ri else None,
                ef.property_name if ef else None,
                ef.room_label if ef else None,
                ef.check_in.isoformat() if ef and ef.check_in else None,
                ef.check_out.isoformat() if ef and ef.check_out else None,
                result.failure_reason.code.value if result.failure_reason else None,
                result.failure_reason.detail if result.failure_reason else None,
                result.price_source.channel.value if result.price_source else None,
                result.price_source.profile_id.value if result.price_source else None,
                result.price_source.session_revision_id if result.price_source else None,
                result.price_source.authentication.value if result.price_source else None,
                result.price_source.genius_evidence.value if result.price_source else None,
                result.price_source.observed_at.isoformat() if result.price_source else None,
                result.booking_id,
            ),
        )
        self._store.conn.commit()

    def after_id(self, booking_id: str, watermark: int) -> CheckResult | None:
        row = self._store.conn.execute(
            "SELECT * FROM check_history WHERE booking_id=? AND id>? ORDER BY id DESC LIMIT 1",
            (booking_id, watermark),
        ).fetchone()
        return self._row_to_result(row) if row is not None else None

    def get_recent(self, booking_id: str, limit: int = 10) -> list[CheckResult]:
        rows = self._store.conn.execute(
            "SELECT * FROM check_history WHERE booking_id = ? "
            "ORDER BY checked_at DESC, id DESC LIMIT ?",
            (booking_id, limit),
        ).fetchall()
        return [self._row_to_result(r) for r in rows]

    def count_consecutive_failures(self, booking_id: str) -> int:
        rows = self._store.conn.execute(
            "SELECT outcome, failure_code FROM check_history WHERE booking_id = ? "
            "ORDER BY checked_at DESC, id DESC",
            (booking_id,),
        ).fetchall()
        count = 0
        for row in rows:
            if row["outcome"] != "failure" or row["failure_code"] in (
                FailureCode.NO_EQUIVALENT_OFFER.value, FailureCode.NO_AVAILABILITY.value,
            ):
                break
            count += 1
        return count

    def _row_to_result(self, row: sqlite3.Row) -> CheckResult:
        live_price = (
            Money(amount=Decimal(row["live_amount"]), currency=row["live_currency"])
            if row["live_amount"] and row["live_currency"]
            else None
        )
        refund_indicators = None
        if row["refundable"] is not None or row["refund_raw_text"] or row["cancellation_deadline"]:
            refund_indicators = RefundIndicators(
                is_refundable=(None if row["refundable"] is None else bool(row["refundable"])),
                cancellation_deadline=(
                    date.fromisoformat(row["cancellation_deadline"])
                    if row["cancellation_deadline"]
                    else None
                ),
                raw_text=row["refund_raw_text"],
            )
        extracted_fields = None
        if any(
            row[k]
            for k in (
                "extracted_property",
                "extracted_room",
                "extracted_check_in",
                "extracted_check_out",
            )
        ):
            extracted_fields = ExtractedBookingFields(
                property_name=row["extracted_property"],
                room_label=row["extracted_room"],
                check_in=(
                    date.fromisoformat(row["extracted_check_in"])
                    if row["extracted_check_in"]
                    else None
                ),
                check_out=(
                    date.fromisoformat(row["extracted_check_out"])
                    if row["extracted_check_out"]
                    else None
                ),
            )
        failure_reason = (
            FailureReason(code=FailureCode(row["failure_code"]), detail=row["failure_detail"])
            if row["failure_code"]
            else None
        )
        price_source = None
        if row["source_channel"]:
            price_source = PriceSourceProvenance(
                channel=PriceSourceChannel(row["source_channel"]),
                profile_id=MobileProfileId(row["source_device_profile"]),
                session_revision_id=row["source_session_revision"],
                authentication=AuthenticationEvidence(row["source_authentication"]),
                genius_evidence=GeniusEvidence(row["source_genius_evidence"]),
                observed_at=datetime.fromisoformat(row["source_observed_at"]),
            )
        return CheckResult(
            check_id=row["check_id"],
            booking_id=row["booking_id"],
            checked_at=datetime.fromisoformat(row["checked_at"]),
            outcome=CheckOutcome(row["outcome"]),
            extraction_method=ExtractionMethod(row["extraction_method"]),
            live_price=live_price,
            refund_indicators=refund_indicators,
            extracted_fields=extracted_fields,
            failure_reason=failure_reason,
            price_source=price_source,
        )


class SqliteSavingsRepository:
    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def add(self, opportunity: SavingsOpportunity) -> None:
        self._store.conn.execute(
            """
            INSERT INTO savings_opportunities (
                opportunity_id, booking_id, check_id, baseline_amount,
                live_amount, currency, amount_saved, percent_saved,
                validated_at, notified_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                opportunity.opportunity_id,
                opportunity.booking_id,
                opportunity.check_id,
                str(opportunity.baseline_price.amount),
                str(opportunity.live_price.amount),
                opportunity.baseline_price.currency,
                str(opportunity.amount_saved.amount),
                str(opportunity.percent_saved),
                opportunity.validated_at.isoformat(),
                opportunity.notified_at.isoformat() if opportunity.notified_at else None,
            ),
        )
        self._store.conn.commit()

    def get(self, opportunity_id: str) -> SavingsOpportunity | None:
        row = self._store.conn.execute(
            "SELECT * FROM savings_opportunities WHERE opportunity_id = ?",
            (opportunity_id,),
        ).fetchone()
        return self._row_to_opportunity(row) if row else None

    def get_current_for_booking(self, booking_id: str) -> SavingsOpportunity | None:
        """Return the opportunity produced by the latest conclusive check.

        Later technical failures do not erase the last verified saving.  A
        later successful non-saving check or explicit no-equivalent result
        leaves no matching row and therefore returns ``None``.
        """
        row = self._store.conn.execute(
            _CURRENT_OPPORTUNITIES_CTE
            + """
            SELECT *
            FROM current_opportunities
            WHERE booking_id = :booking_id
            ORDER BY source_checked_at DESC, source_check_order DESC,
                     opportunity_order DESC
            LIMIT 1
            """,
            _current_opportunity_params(booking_id=booking_id),
        ).fetchone()
        return self._row_to_opportunity(row) if row else None

    def list_for_booking(self, booking_id: str) -> list[SavingsOpportunity]:
        rows = self._store.conn.execute(
            "SELECT * FROM savings_opportunities WHERE booking_id = ? "
            "ORDER BY validated_at DESC, id DESC",
            (booking_id,),
        ).fetchall()
        return [self._row_to_opportunity(r) for r in rows]

    def list_all(self) -> list[SavingsOpportunity]:
        rows = self._store.conn.execute(
            "SELECT * FROM savings_opportunities ORDER BY validated_at DESC"
        ).fetchall()
        return [self._row_to_opportunity(r) for r in rows]

    def list_all_for_user(self, user_id: int) -> list[SavingsOpportunity]:
        """US-029 scoping: savings inherit scope through their booking's
        owner — joined here so a stranger's/another user's opportunities can
        never surface in this user's listing.
        """
        rows = self._store.conn.execute(
            "SELECT s.* FROM savings_opportunities s "
            "JOIN bookings b ON b.booking_id = s.booking_id "
            "WHERE b.user_id = ? "
            "ORDER BY s.validated_at DESC",
            (user_id,),
        ).fetchall()
        return [self._row_to_opportunity(r) for r in rows]

    def list_current_for_user(self, user_id: int) -> list[SavingsOpportunity]:
        """Return current conclusive opportunities for active owned bookings.

        Historical rows remain untouched.  Technical failures are ignored for
        supersession, while later successful or explicit no-equivalent checks
        replace the market state.
        """
        rows = self._store.conn.execute(
            _CURRENT_OPPORTUNITIES_CTE
            + """
            SELECT *
            FROM current_opportunities
            WHERE owner_user_id = :user_id
            ORDER BY source_checked_at DESC, source_check_order DESC,
                     opportunity_order DESC
            """,
            _current_opportunity_params(user_id=user_id),
        ).fetchall()
        return [self._row_to_opportunity(r) for r in rows]

    def mark_notified(self, opportunity_id: str, at: datetime) -> None:
        self._store.conn.execute(
            "UPDATE savings_opportunities SET notified_at = ? WHERE opportunity_id = ?",
            (at.isoformat(), opportunity_id),
        )
        self._store.conn.commit()

    def _row_to_opportunity(self, row: sqlite3.Row) -> SavingsOpportunity:
        currency = row["currency"]
        return SavingsOpportunity(
            opportunity_id=row["opportunity_id"],
            booking_id=row["booking_id"],
            check_id=row["check_id"],
            baseline_price=Money(amount=Decimal(row["baseline_amount"]), currency=currency),
            live_price=Money(amount=Decimal(row["live_amount"]), currency=currency),
            amount_saved=Money(amount=Decimal(row["amount_saved"]), currency=currency),
            percent_saved=Decimal(row["percent_saved"]),
            validated_at=datetime.fromisoformat(row["validated_at"]),
            notified_at=(
                datetime.fromisoformat(row["notified_at"]) if row["notified_at"] else None
            ),
        )


class SqliteCheckTraceRepository:
    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def add(self, trace: CheckTrace) -> None:
        import json as _json

        payload = _json.dumps(
            [
                {
                    "seq": e.seq,
                    "at": e.at.isoformat(),
                    "kind": e.kind.value,
                    "detail": e.detail,
                }
                for e in trace.events
            ]
        )
        self._store.conn.execute(
            "INSERT INTO check_traces (check_id, booking_id, created_at, trace_json) "
            "VALUES (?, ?, ?, ?)",
            (trace.check_id, trace.booking_id, trace.created_at.isoformat(), payload),
        )
        self._store.conn.commit()

    def get(self, check_id: str) -> CheckTrace | None:
        import json as _json

        row = self._store.conn.execute(
            "SELECT * FROM check_traces WHERE check_id = ?", (check_id,)
        ).fetchone()
        if row is None:
            return None
        events = tuple(
            TraceEvent(
                seq=item["seq"],
                at=datetime.fromisoformat(item["at"]),
                kind=TraceKind(item["kind"]),
                detail=item["detail"],
            )
            for item in _json.loads(row["trace_json"])
        )
        return CheckTrace(
            check_id=row["check_id"],
            booking_id=row["booking_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            events=events,
        )


class SqliteAgenticQualificationRepository:
    """Durable content-free owner canary and explicit promotion state."""

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def record_check(self, check: AgenticCanaryCheck) -> None:
        self._require_owner(check.owner_user_id)
        self._store.conn.execute(
            """
            INSERT INTO agentic_canary_checks (
                check_id, owner_user_id, observed_at, eligible_unblocked,
                valid_observation, manual_price_correct, model_cost_micro_usd,
                duration_ms, fallback_used, policy_version, violations_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                check.check_id,
                check.owner_user_id,
                check.observed_at.astimezone(UTC).isoformat(),
                int(check.eligible_unblocked),
                int(check.valid_observation),
                (None if check.manual_price_correct is None else int(check.manual_price_correct)),
                check.model_cost.micro_usd,
                check.duration_ms,
                int(check.fallback_used),
                check.policy_version,
                json.dumps(
                    sorted(item.value for item in check.violations),
                    separators=(",", ":"),
                ),
            ),
        )
        self._auto_regress_if_needed(
            check.owner_user_id,
            observed_at=check.observed_at,
            policy_version=check.policy_version,
            immediate_code=("critical_violation" if check.violations else None),
        )
        self._store.conn.commit()

    def record_manual_comparison(
        self,
        *,
        owner_user_id: int,
        check_id: str,
        correct: bool,
    ) -> None:
        self._require_owner(owner_user_id)
        cursor = self._store.conn.execute(
            """
            UPDATE agentic_canary_checks
            SET manual_price_correct = ?
            WHERE check_id = ? AND owner_user_id = ? AND valid_observation = 1
            """,
            (int(correct), check_id, owner_user_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("manual comparison requires one valid owner canary check")
        if not correct:
            row = self._store.conn.execute(
                "SELECT observed_at, policy_version, violations_json "
                "FROM agentic_canary_checks "
                "WHERE check_id = ? AND owner_user_id = ?",
                (check_id, owner_user_id),
            ).fetchone()
            assert row is not None
            raw_violations = json.loads(row["violations_json"])
            if not isinstance(raw_violations, list):
                raise ValueError("stored agentic violations must be a list")
            violations = {
                str(item) for item in raw_violations
            } | {CriticalAgenticViolation.FALSE_ACCEPTED_OFFER.value}
            self._store.conn.execute(
                "UPDATE agentic_canary_checks SET violations_json = ? WHERE check_id = ?",
                (json.dumps(sorted(violations), separators=(",", ":")), check_id),
            )
            self._auto_regress_if_needed(
                owner_user_id,
                observed_at=datetime.now(UTC),
                policy_version=row["policy_version"],
                immediate_code="false_accepted_offer",
            )
        self._store.conn.commit()

    def list_checks(self, owner_user_id: int) -> tuple[AgenticCanaryCheck, ...]:
        rows = self._store.conn.execute(
            """
            SELECT * FROM agentic_canary_checks
            WHERE owner_user_id = ? ORDER BY observed_at, check_id
            """,
            (owner_user_id,),
        ).fetchall()
        checks: list[AgenticCanaryCheck] = []
        for row in rows:
            raw_violations = json.loads(row["violations_json"])
            if not isinstance(raw_violations, list):
                raise ValueError("stored agentic violations must be a list")
            checks.append(
                AgenticCanaryCheck(
                    check_id=row["check_id"],
                    owner_user_id=int(row["owner_user_id"]),
                    observed_at=datetime.fromisoformat(row["observed_at"]),
                    eligible_unblocked=bool(row["eligible_unblocked"]),
                    valid_observation=bool(row["valid_observation"]),
                    manual_price_correct=(
                        None
                        if row["manual_price_correct"] is None
                        else bool(row["manual_price_correct"])
                    ),
                    model_cost=UsdAmount(int(row["model_cost_micro_usd"])),
                    duration_ms=int(row["duration_ms"]),
                    fallback_used=bool(row["fallback_used"]),
                    policy_version=row["policy_version"],
                    violations=frozenset(
                        CriticalAgenticViolation(str(item)) for item in raw_violations
                    ),
                )
            )
        return tuple(checks)

    def qualification_state(self) -> QualificationState:
        row = self._store.conn.execute(
            "SELECT * FROM agentic_promotion_state WHERE singleton_id = 1"
        ).fetchone()
        if row is None:
            return QualificationState()
        status = QualificationStatus(row["status"])
        qualified_at = (
            datetime.fromisoformat(row["qualified_at"]) if row["qualified_at"] is not None else None
        )
        return QualificationState(
            status=status,
            policy_version=row["policy_version"],
            qualified_at=qualified_at,
        )

    def promote(
        self,
        *,
        owner_user_id: int,
        approved_at: datetime,
        policy_version: str = BROWSER_USE_PRICE_POLICY_VERSION,
    ) -> QualificationState:
        self._require_owner(owner_user_id)
        verdict = evaluate_agentic_canary(
            self.list_checks(owner_user_id),
            deployment_owner_user_id=owner_user_id,
            owner_approved=True,
            policy_version=policy_version,
            now=approved_at,
        )
        if not verdict.promotable:
            raise ValueError("agentic promotion gates have not passed")
        if approved_at.tzinfo is None or approved_at.utcoffset() is None:
            raise ValueError("promotion approval time must be timezone-aware")
        approved = approved_at.astimezone(UTC)
        self._store.conn.execute(
            """
            INSERT INTO agentic_promotion_state (
                singleton_id, status, policy_version, qualified_at,
                approved_by_owner_user_id, owner_approved_at, rollback_until,
                regression_code, updated_at
            ) VALUES (1, 'qualified', ?, ?, ?, ?, ?, NULL, ?)
            ON CONFLICT(singleton_id) DO UPDATE SET
                status = 'qualified', policy_version = excluded.policy_version,
                qualified_at = excluded.qualified_at,
                approved_by_owner_user_id = excluded.approved_by_owner_user_id,
                owner_approved_at = excluded.owner_approved_at,
                rollback_until = excluded.rollback_until,
                regression_code = NULL, updated_at = excluded.updated_at
            """,
            (
                policy_version,
                approved.isoformat(),
                owner_user_id,
                approved.isoformat(),
                (approved + timedelta(days=30)).isoformat(),
                approved.isoformat(),
            ),
        )
        self._store.conn.commit()
        return QualificationState(
            QualificationStatus.QUALIFIED,
            policy_version,
            approved,
        )

    def regress(
        self,
        *,
        owner_user_id: int,
        regression_code: str,
        observed_at: datetime,
        policy_version: str = BROWSER_USE_PRICE_POLICY_VERSION,
    ) -> QualificationState:
        self._require_owner(owner_user_id)
        if (
            not regression_code.strip()
            or len(regression_code) > 128
            or not regression_code.replace("_", "").replace("-", "").isalnum()
        ):
            raise ValueError("regression code must be a bounded machine code")
        if observed_at.tzinfo is None or observed_at.utcoffset() is None:
            raise ValueError("regression time must be timezone-aware")
        observed = observed_at.astimezone(UTC)
        self._store.conn.execute(
            """
            INSERT INTO agentic_promotion_state (
                singleton_id, status, policy_version, qualified_at,
                regression_code, updated_at
            ) VALUES (1, 'regressed', ?, NULL, ?, ?)
            ON CONFLICT(singleton_id) DO UPDATE SET
                status = 'regressed', policy_version = excluded.policy_version,
                qualified_at = NULL,
                regression_code = excluded.regression_code,
                updated_at = excluded.updated_at
            """,
            (policy_version, regression_code, observed.isoformat()),
        )
        self._store.conn.commit()
        return QualificationState(QualificationStatus.REGRESSED, policy_version)

    def _require_owner(self, user_id: int) -> None:
        row = self._store.conn.execute(
            "SELECT role, access_state FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if row is None or row["role"] != "owner" or row["access_state"] != "active":
            raise PermissionError("agentic canary and promotion require the active owner")

    def _auto_regress_if_needed(
        self,
        owner_user_id: int,
        *,
        observed_at: datetime,
        policy_version: str,
        immediate_code: str | None,
    ) -> None:
        """Fail closed only while the qualified release still has a legacy rollback path."""
        state = self._store.conn.execute(
            "SELECT status, policy_version, qualified_at, rollback_until "
            "FROM agentic_promotion_state "
            "WHERE singleton_id = 1"
        ).fetchone()
        if state is None or state["status"] != QualificationStatus.QUALIFIED.value:
            return
        if state["policy_version"] != policy_version:
            return
        if observed_at.tzinfo is None or observed_at.utcoffset() is None:
            raise ValueError("automatic regression time must be timezone-aware")
        observed = observed_at.astimezone(UTC)
        rollback_until = datetime.fromisoformat(state["rollback_until"])
        if observed > rollback_until:
            return
        code = immediate_code
        if code is None:
            recent = self._store.conn.execute(
                """
                SELECT valid_observation FROM agentic_canary_checks
                WHERE owner_user_id = ? AND policy_version = ?
                  AND observed_at >= ? AND eligible_unblocked = 1
                ORDER BY observed_at DESC, check_id DESC LIMIT 3
                """,
                (owner_user_id, policy_version, state["qualified_at"]),
            ).fetchall()
            if len(recent) == 3 and all(not bool(row["valid_observation"]) for row in recent):
                code = "repeated_reliability"
        if code is None:
            return
        self._store.conn.execute(
            """
            UPDATE agentic_promotion_state
            SET status = 'regressed', qualified_at = NULL,
                regression_code = ?, updated_at = ?
            WHERE singleton_id = 1
            """,
            (code, observed.isoformat()),
        )


class SqliteAgenticDisclosureConsentRepository:
    """Store only the current invitee disclosure version and acknowledgement time."""

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def get(self, user_id: int) -> AgenticDisclosureConsent | None:
        row = self._store.conn.execute(
            "SELECT * FROM agentic_disclosure_consents WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return None
        return AgenticDisclosureConsent(
            user_id=int(row["user_id"]),
            disclosure_version=row["disclosure_version"],
            acknowledged_at=datetime.fromisoformat(row["acknowledged_at"]),
        )

    def acknowledge(
        self,
        *,
        user_id: int,
        disclosure_version: str,
        acknowledged_at: datetime,
    ) -> AgenticDisclosureConsent:
        user = self._store.conn.execute(
            "SELECT access_state FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if user is None or user["access_state"] != "active":
            raise PermissionError("disclosure consent requires an active user")
        consent = AgenticDisclosureConsent(
            user_id,
            disclosure_version,
            acknowledged_at.astimezone(UTC),
        )
        self._store.conn.execute(
            """
            INSERT INTO agentic_disclosure_consents (
                user_id, disclosure_version, acknowledged_at
            ) VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                disclosure_version = excluded.disclosure_version,
                acknowledged_at = excluded.acknowledged_at
            """,
            (
                consent.user_id,
                consent.disclosure_version,
                consent.acknowledged_at.isoformat(),
            ),
        )
        self._store.conn.commit()
        return consent


class SqliteUserRepository:
    """Schema v9 (US-029/US-063). Exactly one owner row is guaranteed by
    `_ensure_owner_user` (called on every connect) and the DB-level partial
    unique index on `users(role) WHERE role = 'owner'`.
    """

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def get_owner(self) -> User:
        row = self._store.conn.execute("SELECT * FROM users WHERE role = 'owner'").fetchone()
        if row is None:
            # Belt and braces: connect() always ensures an owner row exists.
            owner_id = _ensure_owner_user(self._store.conn)
            self._store.conn.commit()
            return self.get_by_id(owner_id)  # type: ignore[return-value]
        return self._row_to_user(row)

    def get_by_id(self, user_id: int) -> User | None:
        row = self._store.conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        return self._row_to_user(row) if row else None

    def get_by_telegram_id(self, telegram_user_id: int) -> User | None:
        row = self._store.conn.execute(
            "SELECT * FROM users WHERE telegram_user_id = ?", (telegram_user_id,)
        ).fetchone()
        return self._row_to_user(row) if row else None

    def get_or_create_by_telegram_id(
        self, telegram_user_id: int, role: UserRole = UserRole.USER
    ) -> User:
        existing = self.get_by_telegram_id(telegram_user_id)
        if existing is not None:
            return existing
        cursor = self._store.conn.execute(
            "INSERT INTO users (telegram_user_id, role, access_state, encrypted_key, created_at) "
            "VALUES (?, ?, 'active', NULL, ?)",
            (telegram_user_id, role.value, datetime.now(UTC).isoformat()),
        )
        self._store.conn.commit()
        assert cursor.lastrowid is not None
        created = self.get_by_id(int(cursor.lastrowid))
        assert created is not None
        return created

    def list_all(self) -> list[User]:
        rows = self._store.conn.execute("SELECT * FROM users ORDER BY created_at").fetchall()
        return [self._row_to_user(r) for r in rows]

    def list_active(self) -> list[User]:
        rows = self._store.conn.execute(
            "SELECT * FROM users WHERE access_state = 'active' ORDER BY created_at"
        ).fetchall()
        return [self._row_to_user(r) for r in rows]

    def list_admin_aggregates(self) -> list[AdminUserAggregate]:
        """Return only the fields allowlisted for aggregate admin usage.

        Active booking totals are calculated in SQL. No ``Booking`` domain
        objects or exact booking/check/savings/rebook records are loaded.
        """
        rows = self._store.conn.execute(
            """
            SELECT
                u.user_id,
                u.telegram_username,
                u.role,
                u.access_state,
                COUNT(CASE WHEN b.status = 'active' THEN 1 END) AS active_booking_count
            FROM users AS u
            LEFT JOIN bookings AS b ON b.user_id = u.user_id
            GROUP BY
                u.user_id,
                u.telegram_username,
                u.role,
                u.access_state,
                u.created_at
            ORDER BY u.created_at
            """
        ).fetchall()
        return [
            AdminUserAggregate(
                user_id=int(row["user_id"]),
                telegram_username=row["telegram_username"],
                role=UserRole(row["role"]),
                access_state=UserAccessState(row["access_state"]),
                active_booking_count=int(row["active_booking_count"]),
            )
            for row in rows
        ]

    def set_access_state(self, user_id: int, access_state: UserAccessState) -> None:
        cursor = self._store.conn.execute(
            "UPDATE users SET access_state = ? WHERE user_id = ?",
            (access_state.value, user_id),
        )
        self._store.conn.commit()
        if cursor.rowcount == 0:
            raise KeyError(f"No user with id '{user_id}'")

    def link_telegram_id(self, user_id: int, telegram_user_id: int) -> None:
        """Attach a Telegram identity to an existing user row (used to link
        the config-designated owner chat to the owner row on first contact).
        Only fills a NULL telegram_user_id — never rebinds an existing one."""
        self._store.conn.execute(
            "UPDATE users SET telegram_user_id = ? WHERE user_id = ? AND telegram_user_id IS NULL",
            (telegram_user_id, user_id),
        )
        self._store.conn.commit()

    def set_telegram_username(self, user_id: int, telegram_username: str | None) -> bool:
        """Store current optional Telegram username display metadata.

        Usernames are normalized without leading ``@`` characters. Whitespace
        and an empty username normalize to ``None``. The current value is read
        first so an unchanged username issues no UPDATE. Returns whether the
        stored value changed.
        """
        normalized = None
        if telegram_username is not None:
            normalized = telegram_username.strip().lstrip("@") or None

        user = self.get_by_id(user_id)
        if user is None:
            raise KeyError(f"No user with id '{user_id}'")
        if user.telegram_username == normalized:
            return False

        self._store.conn.execute(
            "UPDATE users SET telegram_username = ? WHERE user_id = ?",
            (normalized, user_id),
        )
        self._store.conn.commit()
        return True

    def get_owner_of_booking(self, booking_id: str) -> User | None:
        """Resolve a booking's owning user through `bookings.user_id` rather
        than adding a `User` field to `Booking` (see ddd-02 rationale)."""
        row = self._store.conn.execute(
            "SELECT u.* FROM users u JOIN bookings b ON b.user_id = u.user_id "
            "WHERE b.booking_id = ?",
            (booking_id,),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def purge(self, user_id: int) -> None:
        """US-028 `/admin purge`: irreversibly deletes a non-owner user and
        everything scoped through their bookings. The owner row can never be
        purged (guards the exactly-one-owner invariant)."""
        user = self.get_by_id(user_id)
        if user is None:
            raise KeyError(f"No user with id '{user_id}'")
        if user.is_owner:
            raise ValueError("The owner user cannot be purged")

        conn = self._store.conn
        booking_ids = [
            r[0]
            for r in conn.execute("SELECT booking_id FROM bookings WHERE user_id = ?", (user_id,))
        ]
        # Account rows own the optional monitoring projection FK, so remove
        # them before the ordinary booking-scoped deletion cascade.
        conn.execute("DELETE FROM account_reservations WHERE user_id = ?", (user_id,))
        for booking_id in booking_ids:
            _delete_booking_rows(conn, booking_id)
        # Keep this explicit for legacy connections with foreign keys disabled.
        conn.execute("DELETE FROM agentic_inventory_executions WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM monitoring_stall_notices WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM monitoring_outcomes WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM monitoring_batches WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM daily_check_counts WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM booking_sync_runs WHERE user_id = ?", (user_id,))
        # Keep this explicit even though schema v12 also declares ON DELETE
        # CASCADE: purge must remain safe if a legacy connection disabled
        # foreign-key enforcement.
        conn.execute("DELETE FROM scheduled_check_slots WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM jev_price_runs WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM invite_codes WHERE used_by = ?", (user_id,))
        conn.execute("UPDATE invite_codes SET issued_by = NULL WHERE issued_by = ?", (user_id,))
        conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        conn.commit()

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            user_id=row["user_id"],
            telegram_user_id=row["telegram_user_id"],
            role=UserRole(row["role"]),
            access_state=UserAccessState(row["access_state"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            telegram_username=row["telegram_username"],
        )


class SqliteInviteCodeRepository:
    """Schema v8 (US-026/US-064) single-use owner-issued invite codes.

    These are the fixed non-owner admission path; there is no runtime access
    mode switch.
    """

    def __init__(self, store: SqliteStore) -> None:
        self._store = store

    def issue(self, issued_by: int, expires_at: datetime | None = None) -> InviteCode:
        code = secrets.token_urlsafe(9)  # short enough to type/paste, unguessable
        issued_at = datetime.now(UTC)
        expires_at_str = expires_at.isoformat() if expires_at else None
        self._store.conn.execute(
            "INSERT INTO invite_codes (code, issued_by, issued_at, expires_at) VALUES (?, ?, ?, ?)",
            (code, issued_by, issued_at.isoformat(), expires_at_str),
        )
        self._store.conn.commit()
        return InviteCode(
            code=code, issued_by=issued_by, issued_at=issued_at, expires_at=expires_at
        )

    def get(self, code: str) -> InviteCode | None:
        row = self._store.conn.execute(
            "SELECT * FROM invite_codes WHERE code = ?", (code,)
        ).fetchone()
        return self._row_to_invite(row) if row else None

    def redeem(self, code: str, used_by: int, now: datetime) -> InviteCode | None:
        """Atomically redeem `code` for `used_by`. Returns None (no state
        change) when the code doesn't exist, is already used, or is expired —
        callers treat every None the same as "invalid code", never leaking
        which case applied (US-026)."""
        invite = self.get(code)
        if invite is None or invite.is_used or invite.is_expired(now):
            return None
        cursor = self._store.conn.execute(
            "UPDATE invite_codes SET used_by = ?, used_at = ? WHERE code = ? AND used_by IS NULL",
            (used_by, now.isoformat(), code),
        )
        self._store.conn.commit()
        if cursor.rowcount == 0:
            return None  # lost a race with a concurrent redemption
        return self.get(code)

    def _row_to_invite(self, row: sqlite3.Row) -> InviteCode:
        return InviteCode(
            code=row["code"],
            issued_by=row["issued_by"],
            issued_at=datetime.fromisoformat(row["issued_at"]),
            expires_at=(datetime.fromisoformat(row["expires_at"]) if row["expires_at"] else None),
            used_by=row["used_by"],
            used_at=datetime.fromisoformat(row["used_at"]) if row["used_at"] else None,
        )
