from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from booksaver.domain.account_sync import EligibilityReason, EligibilityStatus
from booksaver.domain.monitoring_stall import (
    MonitoredReservation,
    StallReason,
    owner_recovery_message,
    owner_stall_message,
    stall_message,
    stall_reason,
)

NOW = datetime(2026, 11, 3, 12, tzinfo=UTC)


def _reservation(**facts: object) -> MonitoredReservation:
    values: dict[str, object] = {
        "reservation_key": "booking-1",
        "property_name": "Synthetic Hotel",
        "eligibility": EligibilityStatus.ELIGIBLE,
        "eligibility_reasons": frozenset(),
        "first_observed_at": NOW - timedelta(days=30),
        "last_conclusive_at": NOW - timedelta(hours=25),
        "latest_sync_failed": False,
        "failed_attempts": 3,
    }
    return MonitoredReservation(**{**values, **facts})  # type: ignore[arg-type]


def test_stalls_only_after_24_hours_without_a_conclusive_result() -> None:
    assert stall_reason(_reservation(last_conclusive_at=NOW - timedelta(hours=23)), NOW) is None
    assert stall_reason(
        _reservation(last_conclusive_at=NOW - timedelta(hours=24)), NOW,
    ) is StallReason.CHECKS_FAILING


@pytest.mark.parametrize("sync_failed", [False, True])
def test_one_off_failures_never_alert_however_old_the_last_result(sync_failed: bool) -> None:
    for attempts in (0, 1, 2):
        assert stall_reason(_reservation(
            last_conclusive_at=NOW - timedelta(days=9), failed_attempts=attempts,
            latest_sync_failed=sync_failed,
        ), NOW) is None


def test_only_unchecked_reservations_are_called_unchecked() -> None:
    checked = {StallReason.UNVERIFIABLE, StallReason.CHECKS_FAILING}
    for reason in StallReason:
        for subject in (stall_message(_reservation(), reason)[0],
                        owner_stall_message("@dad", reason)[0]):
            assert ("isn't being checked" in subject) is (reason not in checked)


def test_a_new_reservation_gets_a_day_before_it_can_stall() -> None:
    assert stall_reason(
        _reservation(first_observed_at=NOW - timedelta(hours=2), last_conclusive_at=None), NOW,
    ) is None


def test_sync_failure_takes_precedence_then_a_hold() -> None:
    hold = {
        "eligibility": EligibilityStatus.INELIGIBLE,
        "eligibility_reasons": frozenset({EligibilityReason.MISSING_BOOKED_TOTAL}),
    }
    assert stall_reason(_reservation(**hold), NOW) is StallReason.TOTAL_UNCONFIRMED
    assert stall_reason(
        _reservation(**hold, latest_sync_failed=True), NOW,
    ) is StallReason.SYNC_FAILING


def test_a_never_monitored_reservation_stalls_a_day_after_it_was_first_seen() -> None:
    never = {
        "eligibility": EligibilityStatus.INELIGIBLE,
        "eligibility_reasons": frozenset({
            EligibilityReason.REFUNDABILITY_UNKNOWN, EligibilityReason.MISSING_BOOKED_TOTAL,
        }),
        "last_conclusive_at": None,
    }
    assert stall_reason(
        _reservation(**never, first_observed_at=NOW - timedelta(hours=23)), NOW,
    ) is None
    assert stall_reason(
        _reservation(**never, first_observed_at=NOW - timedelta(hours=24)), NOW,
    ) is StallReason.TOTAL_UNCONFIRMED


@pytest.mark.parametrize(
    "reasons",
    [
        {EligibilityReason.NON_REFUNDABLE},
        {EligibilityReason.NON_REFUNDABLE, EligibilityReason.MISSING_BOOKED_TOTAL},
        {EligibilityReason.CANCELLED},
        set(),
    ],
)
def test_a_reservation_ineligible_by_design_never_stalls(
    reasons: set[EligibilityReason],
) -> None:
    assert stall_reason(_reservation(
        eligibility=EligibilityStatus.INELIGIBLE, eligibility_reasons=frozenset(reasons),
    ), NOW) is None


@pytest.mark.parametrize("reason", list(StallReason))
def test_each_message_names_the_hotel_and_a_plain_cause(reason: StallReason) -> None:
    subject, body = stall_message(_reservation(), reason)
    assert "Synthetic Hotel" in subject
    assert "24 hours" in body


def test_an_unconfirmed_reservation_names_the_facts_it_is_missing() -> None:
    held = _reservation(
        eligibility=EligibilityStatus.INELIGIBLE,
        eligibility_reasons=frozenset({
            EligibilityReason.MISSING_ROOM_TYPE, EligibilityReason.MISSING_BOOKED_TOTAL,
        }),
    )
    _subject, body = stall_message(held, StallReason.TOTAL_UNCONFIRMED)
    assert "can't confirm this reservation's booked total or room type from" in body


def test_a_car_held_for_unreadable_details_stalls_and_says_so() -> None:
    held = _reservation(
        eligibility=EligibilityStatus.INELIGIBLE,
        eligibility_reasons=frozenset({EligibilityReason.MISSING_CAR_FACTS}),
    )
    reason = stall_reason(held, NOW)
    assert reason is StallReason.TOTAL_UNCONFIRMED
    assert "car details" in stall_message(held, reason)[1]


@pytest.mark.parametrize("reason", list(StallReason))
def test_owner_stall_message_names_the_user_and_cause_only(reason: StallReason) -> None:
    subject, body = owner_stall_message("@dad", reason)
    assert subject.startswith("BookSaver: @dad has a reservation ")
    assert body.startswith("One of @dad's reservations has had no verified price for over 24 hours")


def test_owner_recovery_message_names_the_user() -> None:
    assert owner_recovery_message("User #4 (no @username)") == (
        "BookSaver: checks work again for User #4 (no @username)'s reservation",
        "A stalled reservation for User #4 (no @username) has a verified price again. "
        "They were told.",
    )
