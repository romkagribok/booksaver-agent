"""When a monitored reservation has stopped getting conclusive price results."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from booksaver.domain.account_sync import EligibilityReason, EligibilityStatus
from booksaver.domain.check_result import FailureCode

STALL_AFTER = timedelta(hours=24)
STALL_MIN_ATTEMPTS = 3  # One-off failures never alert, even after a pause in checking.

# Reasons a change or an unreadable page can cause; every other reason is ineligible by design.
_HOLD_REASONS = frozenset(
    {
        EligibilityReason.MISSING_BOOKED_TOTAL,
        EligibilityReason.MISSING_ROOM_TYPE,
        EligibilityReason.MISSING_OCCUPANCY,
        EligibilityReason.REFUNDABILITY_UNKNOWN,
        EligibilityReason.MISSING_CAR_FACTS,
    }
)


class StallReason(Enum):
    SYNC_FAILING = "sync_failing"
    TOTAL_UNCONFIRMED = "total_unconfirmed"
    CHECKS_FAILING = "checks_failing"
    UNVERIFIABLE = "unverifiable"
    LIMITED = "limited"


@dataclass(frozen=True, slots=True)
class MonitoredReservation:
    reservation_key: str  # the account reservation id; stable before and after monitoring starts
    property_name: str
    eligibility: EligibilityStatus
    eligibility_reasons: frozenset[EligibilityReason]
    first_observed_at: datetime
    last_conclusive_at: datetime | None
    latest_sync_failed: bool
    failed_attempts: int  # scheduled batches since the last conclusive result
    negative: FailureCode | None = None
    latest_failure: FailureCode | None = None
    legacy_at: datetime | None = None


def is_monitored(reservation: MonitoredReservation) -> bool:
    """Eligible, or held on a fact that a later sync can still establish."""
    return reservation.eligibility is EligibilityStatus.ELIGIBLE or (
        reservation.eligibility_reasons <= _HOLD_REASONS and bool(reservation.eligibility_reasons)
    )


def stall_reason(reservation: MonitoredReservation, now: datetime) -> StallReason | None:
    """Why this reservation has stalled at ``now``, or None when it has not."""
    if not is_monitored(reservation):
        return None
    since = max(
        reservation.first_observed_at,
        reservation.last_conclusive_at or reservation.first_observed_at,
        reservation.legacy_at or reservation.first_observed_at,
    )
    if now - since < STALL_AFTER or reservation.failed_attempts < STALL_MIN_ATTEMPTS:
        return None
    if reservation.latest_sync_failed:
        return StallReason.SYNC_FAILING
    if reservation.eligibility is not EligibilityStatus.ELIGIBLE:
        return StallReason.TOTAL_UNCONFIRMED
    if reservation.latest_failure in (FailureCode.OFFER_UNVERIFIED, FailureCode.EXTRACTION_FAILED):
        return StallReason.UNVERIFIABLE
    if reservation.latest_failure in (
        FailureCode.BUDGET_EXCEEDED,
        FailureCode.USER_CHECK_LIMIT_REACHED,
        FailureCode.DAILY_COST_LIMIT,
    ):
        return StallReason.LIMITED
    return StallReason.CHECKS_FAILING


_MISSING_LABELS = {
    EligibilityReason.MISSING_BOOKED_TOTAL: "booked total",
    EligibilityReason.MISSING_ROOM_TYPE: "room type",
    EligibilityReason.MISSING_OCCUPANCY: "number of guests",
    EligibilityReason.REFUNDABILITY_UNKNOWN: "refund terms",
    EligibilityReason.MISSING_CAR_FACTS: "car details",
}


def _missing(reservation: MonitoredReservation) -> str:
    labels = [
        label
        for reason, label in _MISSING_LABELS.items()
        if reason in reservation.eligibility_reasons
    ] or ["booked total", "refund terms"]
    return labels[0] if len(labels) == 1 else ", ".join(labels[:-1]) + " or " + labels[-1]


# Checks ran but gave no verified price; every other reason means no check ran.
_CHECKED = frozenset({StallReason.CHECKS_FAILING, StallReason.UNVERIFIABLE})


def stall_message(reservation: MonitoredReservation, reason: StallReason) -> tuple[str, str]:
    name = reservation.property_name
    cause = {
        StallReason.SYNC_FAILING: "BookSaver can't read this reservation from your account.",
        StallReason.TOTAL_UNCONFIRMED: (
            f"BookSaver can't confirm this reservation's {_missing(reservation)} from "
            "Booking.com, so it can't check it for savings."
        ),
        StallReason.CHECKS_FAILING: "Its price checks keep failing.",
        StallReason.UNVERIFIABLE: "BookSaver could not verify the offer price or terms.",
        StallReason.LIMITED: "The latest check reached a limit.",
    }[reason]
    return (
        f"BookSaver: can't confirm a price for {name}"
        if reason in _CHECKED else f"BookSaver: {name} isn't being checked",
        f"{name} has had no verified price for over 24 hours. {cause} You may want to check "
        "Booking.com yourself. BookSaver keeps trying and will tell you when this recovers.",
    )


def recovery_message(reservation: MonitoredReservation) -> tuple[str, str]:
    name = reservation.property_name
    if reservation.negative is not None:
        finding = (
            "No availability was found for your dates."
            if reservation.negative is FailureCode.NO_AVAILABILITY
            else "No matching offer was found."
        )
        return f"BookSaver: checks work again for {name}", f"Checks resumed. {finding}"
    return (
        f"BookSaver: checks work again for {name}",
        f"Price checks for {name} are working again.",
    )


_OWNER_CAUSES = {
    StallReason.SYNC_FAILING: "their reservations can't be read from their account",
    StallReason.TOTAL_UNCONFIRMED: "a reservation's booking facts can't be confirmed",
    StallReason.CHECKS_FAILING: "price checks keep failing",
    StallReason.UNVERIFIABLE: "offer evidence could not be verified",
    StallReason.LIMITED: "a check limit was reached",
}


def owner_stall_message(user_label: str, reason: StallReason) -> tuple[str, str]:
    """The owner's line about another user's stall; never names the property or booking."""
    return (
        f"BookSaver: {user_label} has a reservation "
        + ("without a confirmed price" if reason in _CHECKED else "that isn't being checked"),
        f"One of {user_label}'s reservations has had no verified price for over 24 hours: "
        f"{_OWNER_CAUSES[reason]}. They were told. Check the daemon logs.",
    )


def owner_recovery_message(
    user_label: str,
    *,
    verified: bool = True,
) -> tuple[str, str]:
    if not verified:
        return (
            f"BookSaver: checks work again for {user_label}'s reservation",
            f"Checks resumed for {user_label} with no matching offer. They were told.",
        )
    return (
        f"BookSaver: checks work again for {user_label}'s reservation",
        f"A stalled reservation for {user_label} has a verified price again. They were told.",
    )
