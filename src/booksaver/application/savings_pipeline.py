from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from booksaver.domain.car_rental import CarDepot, CarFacts
from booksaver.domain.check_result import CheckOutcome, CheckResult
from booksaver.domain.meal_plan import MealPlan
from booksaver.domain.mobile_web import GeniusEvidence, PriceSourceProvenance
from booksaver.domain.models import Booking
from booksaver.domain.savings import RejectionReason, SavingsOpportunity, detect_savings
from booksaver.domain.session import SessionMode

from .ports import BookingRepository, Notifier, SavingsRepository

logger = logging.getLogger(__name__)

# US-030: given a booking, resolve which notifier(s) should receive its alert
# (e.g. the booking's owning user's Telegram chat, not a single fixed list).
NotifierResolver = Callable[[Booking], "list[Notifier]"]


@dataclass(frozen=True)
class ChannelOutcome:
    channel: str
    ok: bool
    error: str | None = None


def render_alert(
    opportunity: SavingsOpportunity,
    booking: Booking,
    session_mode: SessionMode | None = None,
    price_source: PriceSourceProvenance | None = None,
    offer_meal_plan: MealPlan = MealPlan.UNKNOWN,
    offer_room: str | None = None,
    offer_room_better: bool = False,
) -> tuple[str, str]:
    """Subject + body shared by all channels (US-009 core facts).

    US-035: when the live price came from a logged-out (public) check,
    `session_mode` carries that through so the alert never reads as more
    authoritative than it is — a signed-in member/Genius rate could still be
    cheaper. Unknown/absent `session_mode` (every pre-US-035 caller) omits
    the line, matching prior behavior exactly.
    """
    if booking.car_facts is not None:
        return _render_car_alert(
            opportunity, booking, booking.car_facts, session_mode, price_source,
            offer_room, offer_room_better,
        )
    saved = opportunity.amount_saved
    subject = (
        f"BookSaver: save {saved.amount} {saved.currency} "
        f"({opportunity.percent_saved}%) on {booking.property.name}"
    )
    live_price_line = f"Live price   : {opportunity.live_price.amount} {opportunity.live_price.currency}"  # noqa: E501
    if session_mode is SessionMode.LOGGED_OUT:
        live_price_line += "  (public rate — member deals may be cheaper)"
    source_lines = ""
    if price_source is not None:
        source_lines = "\nChecked as   : signed in to your Booking.com account"
        if price_source.genius_evidence is GeniusEvidence.APPLIED_OR_PRESENT:
            source_lines += "\nGenius       : Genius prices were shown"
    if offer_room_better:
        stay = "your stay, in a room judged better than yours"
        stay_meals = "your stay and meal plan, in a room judged better than yours"
    else:
        stay, stay_meals = "your stay and room", "your stay, room and meal plan"
    matches = f"matches {stay_meals}."
    if booking.meal_plan is MealPlan.UNKNOWN:
        matches = (
            f"matches {stay}. We could not confirm which meals your booking "
            "includes, so compare meals before you rebook."
        )
    room_lines = f"Room         : {booking.room_type.label}\n"
    if offer_room:
        kind = "a better room" if offer_room_better else "same room type, named differently"
        room_lines = (
            f"Room (yours) : {booking.room_type.label}\n"
            f"Room (offer) : {offer_room} ({kind})\n"
        )
    body = (
        f"Savings opportunity found for your Booking.com reservation.\n"
        f"\n"
        f"Property     : {booking.property.name}\n"
        f"Confirmation : {booking.confirmation_id.value}\n"
        f"Stay         : {booking.stay_dates.check_in} -> {booking.stay_dates.check_out}\n"
        f"{room_lines}"
        f"Meals (yours): {booking.meal_plan.label}\n"
        f"Meals (offer): {offer_meal_plan.label}\n"
        f"\n"
        f"You paid     : {opportunity.baseline_price.amount} "
        f"{opportunity.baseline_price.currency}\n"
        f""
        f"{live_price_line}{source_lines}\n"
        f"You save     : {saved.amount} {saved.currency} ({opportunity.percent_saved}%)\n"
        f"\n"
        f"The cheaper offer is confirmed refundable and {matches}\n"
        f"\n"
        f"Review and make any reservation changes directly in Booking.com. BookSaver "
        f"will observe the updated account state during the next refresh; it never "
        f"cancels or books reservations.\n"
    )
    return subject, body


def _render_car_alert(
    opportunity: SavingsOpportunity,
    booking: Booking,
    facts: CarFacts,
    session_mode: SessionMode | None,
    price_source: PriceSourceProvenance | None,
    offer_car: str | None,
    offer_car_better: bool,
) -> tuple[str, str]:
    """A car rental's alert: supplier, car, times and terms; no rooms, meals or links."""
    saved = opportunity.amount_saved
    subject = (
        f"BookSaver: save {saved.amount} {saved.currency} "
        f"({opportunity.percent_saved}%) on your {facts.supplier} car rental"
    )
    live = f"Live price   : {opportunity.live_price.amount} {opportunity.live_price.currency}"
    if session_mode is SessionMode.LOGGED_OUT:
        live += "  (public rate — member deals may be cheaper)"
    if price_source is not None:
        live += "\nChecked as   : signed in to your Booking.com account"
        if price_source.genius_evidence is GeniusEvidence.APPLIED_OR_PRESENT:
            live += "\nGenius       : Genius prices were shown"
    kind = "a better car" if offer_car_better else "same class, named differently"
    offer = f"Car (offer)  : {offer_car} ({kind})\n" if offer_car else ""
    def at(moment: datetime, depot: CarDepot) -> str:
        place = f"{depot.name} ({depot.desk})" if depot.desk else depot.name
        return f"{moment.day} {moment:%b %Y}, {moment:%H:%M} · {place}"

    pick_up, drop_off = at(facts.pick_up_at, facts.pick_up), at(facts.drop_off_at, facts.drop_off)
    body = (
        f"Savings opportunity found for your Booking.com car rental.\n"
        f"\n"
        f"Car (yours)  : {facts.label}\n"
        f"{offer}"
        f"Confirmation : {booking.confirmation_id.value}\n"
        f"Pick-up      : {pick_up}\n"
        f"Drop-off     : {drop_off}\n"
        f"\n"
        f"You paid     : {opportunity.baseline_price.amount} "
        f"{opportunity.baseline_price.currency}\n"
        f"{live}\n"
        f"You save     : {saved.amount} {saved.currency} ({opportunity.percent_saved}%)\n"
        f"\n"
        f"The cheaper offer is from {facts.supplier} with free cancellation, the same pick-up "
        f"and drop-off desk and times, transmission and included extras, and unlimited "
        f"mileage.\n"
        f"\n"
        f"Review and make any changes directly in Booking.com. BookSaver will see the updated "
        f"reservation at the next refresh; it never cancels or books.\n"
    )
    return subject, body


class NotificationDispatcher:
    """Attempts every configured channel independently; never raises (US-009).

    `notifiers` is a fixed static list, used as-is for every booking — the
    pre-US-030 behavior (still the default, and what most tests construct).
    `resolver` (US-030) instead picks the channel(s) per-booking, e.g. routing
    a savings alert to the booking's owning user's own Telegram chat. When
    both are given, `resolver` wins.
    """

    def __init__(
        self,
        notifiers: list[Notifier] | None = None,
        resolver: NotifierResolver | None = None,
    ) -> None:
        self._notifiers = notifiers or []
        self._resolver = resolver

    def dispatch(
        self,
        opportunity: SavingsOpportunity,
        booking: Booking,
        session_mode: SessionMode | None = None,
        price_source: PriceSourceProvenance | None = None,
        offer_meal_plan: MealPlan = MealPlan.UNKNOWN,
        offer_room: str | None = None,
        offer_room_better: bool = False,
    ) -> list[ChannelOutcome]:
        notifiers = self._resolver(booking) if self._resolver is not None else self._notifiers
        if not notifiers:
            logger.warning(
                "Savings found for %s but no notification channels are configured/resolved",
                booking.booking_id,
            )
            return []

        subject, body = render_alert(
            opportunity, booking, session_mode, price_source, offer_meal_plan,
            offer_room, offer_room_better,
        )
        outcomes: list[ChannelOutcome] = []
        for notifier in notifiers:
            try:
                notifier.send(subject, body)
                logger.info("Notification sent via %s", notifier.channel_name)
                outcomes.append(ChannelOutcome(channel=notifier.channel_name, ok=True))
            except Exception as exc:
                logger.error("Notification via %s failed: %s", notifier.channel_name, exc)
                outcomes.append(
                    ChannelOutcome(channel=notifier.channel_name, ok=False, error=str(exc))
                )
        return outcomes


class SavingsPipeline:
    def __init__(
        self,
        booking_repo: BookingRepository,
        savings_repo: SavingsRepository,
        dispatcher: NotificationDispatcher,
    ) -> None:
        self._bookings = booking_repo
        self._savings = savings_repo
        self._dispatcher = dispatcher

    def process(self, results: list[CheckResult]) -> list[SavingsOpportunity]:
        """Evaluate successful check results; persist + notify validated opportunities."""
        opportunities: list[SavingsOpportunity] = []
        for result in results:
            if result.outcome is not CheckOutcome.SUCCESS:
                continue
            booking = self._bookings.get_by_id(result.booking_id)
            if booking is None:
                logger.warning("Check %s references unknown booking %s",
                               result.check_id, result.booking_id)
                continue

            detection = detect_savings(booking, result)
            if isinstance(detection, RejectionReason):
                logger.info(
                    "No savings for booking %s: %s", booking.booking_id, detection.value
                )
                continue

            self._savings.add(detection)
            logger.info(
                "Savings opportunity %s: save %s %s (%s%%)",
                detection.opportunity_id,
                detection.amount_saved.amount,
                detection.amount_saved.currency,
                detection.percent_saved,
            )

            outcomes = self._dispatcher.dispatch(
                detection,
                booking,
                result.session_mode,
                result.price_source,
                result.offer_meal_plan,
                result.offer_room,
                result.offer_room_better,
            )
            if any(o.ok for o in outcomes):
                self._savings.mark_notified(detection.opportunity_id, datetime.now(UTC))

            opportunities.append(detection)
        return opportunities
