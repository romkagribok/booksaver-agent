from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

from booksaver.daemon.check_coordinator import (
    CheckCoordinator,
    ImmediateAdmission,
    InventoryCompletion,
)
from booksaver.daemon.scheduler import Scheduler
from booksaver.domain.account_sync import (
    AccountReservation,
    EligibilityReason,
    InventoryCompleteness,
    ReservationLifecycle,
)
from booksaver.domain.user import User
from booksaver.domain.user_session import UserSessionHealth, UserSessionStatusView
from booksaver.domain.value_objects import DataDirectory
from booksaver.infrastructure.persistence.encrypted_session_store import (
    EncryptedUserSessionRepository,
)
from booksaver.infrastructure.persistence.scheduled_check_slots import (
    SqliteScheduledCheckSlotRepository,
)
from booksaver.infrastructure.persistence.sqlite_store import (
    SqliteAccountReservationRepository,
    SqliteBookingRepository,
    SqliteCheckHistoryRepository,
    SqliteSavingsRepository,
    SqliteStore,
    SqliteUserRepository,
)

from .client import TelegramBotClient
from .command_catalog import help_text
from .inventory_messages import empty_upcoming_message, refresh_failure_guidance
from .plain_text import car_rental, day, failure_text, moment, money, stay, versus_paid
from .router import CallbackRouter, CommandRouter, IncomingCallback, IncomingCommand

Reply = Callable[[int, str], None]
Send = Callable[[int, str, dict[str, Any] | None], None]


class IncidentStatusProjection(Protocol):
    """Content-free deployment status exposed only to the configured owner."""

    @property
    def open_incidents(self) -> int: ...

    @property
    def pending_alerts(self) -> int: ...

    @property
    def failed_alerts(self) -> int: ...

    @property
    def unavailable_evidence(self) -> int: ...


IncidentStatusProvider = Callable[[], IncidentStatusProjection]

logger = logging.getLogger(__name__)

_ELIGIBILITY_LABELS = {
    EligibilityReason.PAST_OR_COMPLETED: "stay is past or completed",
    EligibilityReason.CANCELLED: "cancelled",
    EligibilityReason.NOT_UPCOMING: "not an upcoming stay",
    EligibilityReason.NON_REFUNDABLE: "no free cancellation",
    EligibilityReason.REFUNDABILITY_UNKNOWN: "cancellation terms unknown",
    EligibilityReason.MISSING_CONFIRMATION: "confirmation unavailable",
    EligibilityReason.MISSING_PROPERTY: "property identity unavailable",
    EligibilityReason.MISSING_STAY_DATES: "stay dates unavailable",
    EligibilityReason.MISSING_ROOM_TYPE: "room type unavailable",
    EligibilityReason.MISSING_OCCUPANCY: "occupancy unavailable",
    EligibilityReason.MISSING_BOOKED_TOTAL: "booked total unavailable",
    EligibilityReason.NOT_OBSERVED: "not present in the latest complete account refresh",
    EligibilityReason.MISSING_CAR_FACTS: "car rental details unavailable",
    EligibilityReason.REFUND_DEADLINE_PASSED: "free cancellation has ended",
}


def _format_timedelta(delta: timedelta) -> str:
    total_seconds = int(delta.total_seconds())
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return " ".join(parts)


_NOT_RECOGNIZED = "You're not recognized by this bot."


def _format_status_time(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


def _format_session_status(status: UserSessionStatusView) -> list[str]:
    if status.health is UserSessionHealth.READY:
        lines = ["Booking.com login: saved"]
        if status.validated_at is not None:
            lines.append(
                f"Last successful session check: {_format_status_time(status.validated_at)}"
            )
        if status.expires_at is not None:
            lines.append(f"Saved login expires: {_format_status_time(status.expires_at)}")
        return lines
    health = {
        UserSessionHealth.MISSING: "not connected",
        UserSessionHealth.EXPIRED: "expired",
        UserSessionHealth.REAUTH_REQUIRED: "sign-in needed",
        UserSessionHealth.INVALID: "needs reconnecting",
    }[status.health]
    return [f"Booking.com login: {health}", "Send /connect to sign in to Booking.com."]


def _format_incident_status(status: IncidentStatusProjection) -> list[str]:
    counts = (
        status.open_incidents,
        status.pending_alerts,
        status.failed_alerts,
        status.unavailable_evidence,
    )
    if any(
        not isinstance(count, int) or isinstance(count, bool) or count < 0
        for count in counts
    ):
        raise ValueError("incident status counts must be non-negative integers")
    return [
        f"DOM maintenance incidents: {status.open_incidents} open",
        (
            "DOM maintenance alerts: "
            f"{status.pending_alerts} pending, {status.failed_alerts} failed"
        ),
        f"DOM diagnostic evidence unavailable: {status.unavailable_evidence}",
    ]


def register_readonly_commands(
    router: CommandRouter,
    reply: Reply,
    db_path: Path,
    scheduler: Scheduler,
    *,
    callback_router: CallbackRouter | None = None,
    client: TelegramBotClient | None = None,
    send: Send | None = None,
    is_owner: Callable[[int], bool] | None = None,
    check_coordinator: CheckCoordinator | None = None,
    incident_status_provider: IncidentStatusProvider | None = None,
) -> None:
    """Registers /start, /help, /status, /bookings, /savings, /checks (US-036).

    Every handler here is a read-only inbound-adapter concern: it only reads
    through the existing SQLite repositories (the same ones the CLI uses) and
    formats a chat-sized reply — no domain logic lives in this module.

    `/bookings`, `/savings`, and `/checks` are sender-scoped (US-025/US-029):
    the sender is resolved via `UserRepository.get_by_telegram_id` and only
    that user's rows are shown — no query path here can surface another
    user's data. An unresolved or revoked sender gets a polite refusal;
    admission (who is even allowed to reach a command handler) is the
    parallel bolt-009 worker's access-control layer, not this module.
    `/status` combines daemon health with only the caller's active-booking
    count. It never enumerates exact records or includes another user's count.
    The configured owner may additionally receive content-free deployment-wide
    DOM incident counts through an explicitly injected projection; invited
    users never invoke or observe that provider.
    """

    def _resolve_active_user(store: SqliteStore, telegram_user_id: int) -> User | None:
        user = SqliteUserRepository(store).get_by_telegram_id(telegram_user_id)
        return user if user is not None and user.is_active else None

    def _start(cmd: IncomingCommand) -> None:
        include_admin = is_owner(cmd.chat_id) if is_owner is not None else True
        reply(
            cmd.chat_id,
            f"Welcome to BookSaver.\n\n{help_text(include_owner_only=include_admin)}",
        )

    def _help(cmd: IncomingCommand) -> None:
        include_admin = is_owner(cmd.chat_id) if is_owner is not None else True
        reply(cmd.chat_id, help_text(include_owner_only=include_admin))

    def _status(cmd: IncomingCommand) -> None:
        if not db_path.exists():
            reply(cmd.chat_id, _NOT_RECOGNIZED)
            return
        with SqliteStore(db_path) as store:
            user = _resolve_active_user(store, cmd.user_id)
            if user is None:
                reply(cmd.chat_id, _NOT_RECOGNIZED)
                return
            active_booking_count = len(
                SqliteBookingRepository(store).list_active_for_user(user.user_id)
            )
            session_status = EncryptedUserSessionRepository(
                DataDirectory(path=db_path.parent)
            ).status(user.user_id)
            next_slot = SqliteScheduledCheckSlotRepository(
                store
            ).next_planned_for_user(user.user_id, datetime.now(UTC))

        lines = ["BookSaver status"]
        started = scheduler.started_at
        if started is not None:
            uptime = datetime.now(UTC) - started
            lines.append(f"Uptime: {_format_timedelta(uptime)}")
        else:
            lines.append("Uptime: scheduler not started yet")

        lines.append(
            "Your next scheduled check: "
            f"{_format_status_time(next_slot.planned_at) if next_slot else 'not scheduled yet'}"
        )

        lines.extend(_format_session_status(session_status))

        lines.append(f"Your active bookings: {active_booking_count}")
        if (
            incident_status_provider is not None
            and is_owner is not None
            and is_owner(cmd.chat_id)
        ):
            try:
                lines.extend(_format_incident_status(incident_status_provider()))
            except Exception:
                # The status path must not expose a persistence exception or any
                # incident evidence through Telegram or ordinary logs.
                logger.warning("Could not read owner DOM-incident status")
                lines.append("DOM maintenance status: unavailable")
        reply(cmd.chat_id, "\n".join(lines))

    def _render_inventory(
        reservations: tuple[AccountReservation, ...],
        completion: InventoryCompletion | None = None,
    ) -> list[str]:
        today = datetime.now(UTC).date()
        has_saved = bool(reservations)
        reservations = tuple(
            reservation
            for reservation in reservations
            if reservation.observation.lifecycle is ReservationLifecycle.UPCOMING
            and EligibilityReason.NOT_OBSERVED not in reservation.eligibility.reasons
            and reservation.observation.check_in is not None
            and reservation.observation.check_in > today
        )
        report = completion.report if completion is not None else None

        def is_unverified(reservation: AccountReservation) -> bool:
            if completion is None or (report is not None and report.succeeded):
                return False
            return (
                report is None
                or report.completeness is InventoryCompleteness.FAILED
                or reservation.last_sync_run_id != report.run_id
            )

        if not reservations:
            if report is not None and report.upcoming_empty_observed:
                return [empty_upcoming_message(has_saved=has_saved)]
            if report is not None and report.accepted_positive_observations:
                return [
                    "We updated the reservations we could find on Booking.com. "
                    "There are no saved upcoming reservations with confirmed "
                    "future check-in dates to show."
                ]
            if completion is not None and report is None:
                return [
                    "We couldn't load your reservations from Booking.com. "
                    "We don't have a saved list to show yet. "
                    + refresh_failure_guidance(None)
                ]
            if report is not None and not report.succeeded:
                return [
                    "We couldn't confirm your reservations with Booking.com. "
                    "We don't have any saved upcoming reservations to show. "
                    + refresh_failure_guidance(report.failure_code)
                ]
            return ["No future reservations found in your Booking.com account."]

        if completion is not None and report is None:
            header = (
                "We couldn't update your reservations from Booking.com. "
                + refresh_failure_guidance(None)
                + "\nHere are your previously saved upcoming reservations:"
            )
        elif report is not None and report.upcoming_empty_observed:
            header = empty_upcoming_message(has_saved=True) + "\nPreviously saved reservations:"
        elif report is None:
            header = "Your future Booking.com reservations:"
        elif report.succeeded:
            eligible = sum(
                reservation.eligibility.is_eligible for reservation in reservations
            )
            header = (
                "Your reservations are up to date. "
                f"We can check prices for {eligible} of {len(reservations)} reservations:"
            )
        elif report.accepted_positive_observations:
            eligible = sum(
                reservation.eligibility.is_eligible and not is_unverified(reservation)
                for reservation in reservations
            )
            reservation_label = "reservation" if eligible == 1 else "reservations"
            header = (
                "We updated the reservations we could find on Booking.com. "
                "Saved reservations marked 'not verified' may have changed. "
                f"We can check prices for {eligible} verified upcoming {reservation_label}:"
            )
        elif report.completeness is InventoryCompleteness.INCOMPLETE:
            header = (
                "We couldn't finish updating your reservations from Booking.com. "
                "Saved reservations marked 'not verified' may have changed. "
                + refresh_failure_guidance(report.failure_code)
                + "\nHere are the upcoming reservations we have saved:"
            )
        else:
            header = (
                "We couldn't update your reservations from Booking.com. "
                + refresh_failure_guidance(report.failure_code)
                + "\nHere are your previously saved upcoming reservations:"
            )

        entries: list[str] = []
        saved_entries: list[str] = []
        for reservation in reservations:
            item = reservation.observation
            name = item.property_name or item.confirmation_id or "Reservation"
            dates = (
                stay(item.check_in, item.check_out)
                if item.check_in is not None and item.check_out is not None
                else "dates unavailable"
            )
            total = (
                f"{item.booked_total.amount} {item.booked_total.currency}"
                if item.booked_total is not None
                else "total unavailable"
            )
            unverified = is_unverified(reservation)
            destination = saved_entries if unverified else entries
            lifecycle = "" if unverified else f" · {item.lifecycle.value}"
            if unverified:
                eligibility = "Saved — not verified in this refresh."
                if reservation.eligibility.is_eligible:
                    eligibility += " Price checks need a fresh confirmation."
            elif reservation.eligibility.is_eligible:
                eligibility = "Price checks available"
            else:
                reasons = ", ".join(
                    _ELIGIBILITY_LABELS[reason]
                    for reason in reservation.eligibility.reasons
                )
                eligibility = f"Can't check prices: {reasons}"
            cancellation = (
                f"  Free cancellation until {day(item.refund_deadline)}\n"
                if item.refundable is True and item.refund_deadline is not None
                else ""
            )
            if item.car_facts is not None:
                # A car rental: supplier and car instead of a property, times instead of meals.
                details = "".join(f"  {line}\n" for line in car_rental(item.car_facts))
                destination.append(
                    f"{item.car_facts.label}\n"
                    f"  Confirmation: {item.confirmation_id or 'unavailable'}\n"
                    f"{details}"
                    f"  {total}{lifecycle}\n"
                    f"{cancellation}"
                    f"  {eligibility}"
                )
                continue
            destination.append(
                f"{name}\n"
                f"  Confirmation: {item.confirmation_id or 'unavailable'}\n"
                f"  {dates} · {total}{lifecycle}\n"
                f"  Meals: {item.meal_plan.label}\n"
                f"{cancellation}"
                f"  {eligibility}"
            )

        messages: list[str] = []
        current = header
        saved_header = "Saved reservations not verified in this refresh"
        for index, entry in enumerate(entries + saved_entries):
            heading = ""
            if index == len(entries) and report and report.accepted_positive_observations:
                heading = f"{saved_header}\n\n"
            candidate = f"{current}\n\n{heading}{entry}"
            if len(candidate) > 3800 and current != header:
                messages.append(current)
                continuation = (
                    saved_header if index >= len(entries)
                    else "More future Booking.com reservations:"
                )
                current = f"{continuation}\n\n{entry}"
            else:
                current = candidate
        messages.append(current)
        return messages

    def _send_inventory(
        chat_id: int,
        completion: InventoryCompletion,
    ) -> None:
        for message in _render_inventory(completion.reservations, completion):
            reply(chat_id, message)

    def _bookings(cmd: IncomingCommand) -> None:
        if not db_path.exists():
            reply(cmd.chat_id, "No saved reservations yet. Send /connect first.")
            return
        if check_coordinator is not None:
            admission = check_coordinator.request_inventory(
                cmd.user_id,
                lambda completion: _send_inventory(cmd.chat_id, completion),
            )
            if admission is ImmediateAdmission.ACCEPTED:
                reply(cmd.chat_id, "Loading your reservations from Booking.com…")
            elif admission is ImmediateAdmission.BUSY:
                reply(
                    cmd.chat_id,
                    "BookSaver is busy. Try /bookings again in a few minutes.",
                )
            else:
                reply(cmd.chat_id, "BookSaver is shutting down.")
            return
        with SqliteStore(db_path) as store:
            user = _resolve_active_user(store, cmd.user_id)
            if user is None:
                reply(cmd.chat_id, _NOT_RECOGNIZED)
                return
            reservations = tuple(
                SqliteAccountReservationRepository(store).list_for_user(user.user_id)
            )
        for message in _render_inventory(reservations):
            reply(cmd.chat_id, message)

    def _savings(cmd: IncomingCommand) -> None:
        if not db_path.exists():
            reply(cmd.chat_id, "No savings opportunities detected yet.")
            return
        with SqliteStore(db_path) as store:
            user = _resolve_active_user(store, cmd.user_id)
            if user is None:
                reply(cmd.chat_id, _NOT_RECOGNIZED)
                return
            opportunities = SqliteSavingsRepository(store).list_all_for_user(user.user_id)
            bookings = {
                booking.booking_id: booking
                for booking in SqliteBookingRepository(store).list_all_for_user(user.user_id)
            }
        if not opportunities:
            reply(cmd.chat_id, "No savings opportunities detected yet.")
            return
        entries = ["Savings found:"]
        for opp in opportunities[:10]:
            booking = bookings.get(opp.booking_id)
            title = (
                f"{booking.display_name} · "
                f"{stay(booking.stay_dates.check_in, booking.stay_dates.check_out)}"
                if booking is not None else "A booking you no longer have"
            )
            entries.append(
                f"{title}\n"
                f"  You paid {money(opp.baseline_price)}; found {money(opp.live_price)}\n"
                f"  Save {money(opp.amount_saved)} ({opp.percent_saved}%) · "
                f"found {moment(opp.validated_at)}"
            )
        reply(cmd.chat_id, "\n\n".join(entries))

    def _checks_text(telegram_user_id: int, booking_id: str) -> str:
        if not db_path.exists():
            return "No checks recorded yet."
        with SqliteStore(db_path) as store:
            user = _resolve_active_user(store, telegram_user_id)
            if user is None:
                return _NOT_RECOGNIZED
            # Telegram displays the first eight characters of booking UUIDs.
            # Resolve that prefix only within the caller's own booking scope;
            # ambiguous/short/cross-user prefixes use the same not-found reply.
            owned = {
                booking.booking_id: booking
                for booking in SqliteBookingRepository(store).list_all_for_user(user.user_id)
            }
            owned_ids = list(owned)
            resolved_booking_id: str | None
            if booking_id in owned_ids:
                resolved_booking_id = booking_id
            elif len(booking_id) >= 8:
                prefix_matches = [value for value in owned_ids if value.startswith(booking_id)]
                resolved_booking_id = (
                    prefix_matches[0] if len(prefix_matches) == 1 else None
                )
            else:
                resolved_booking_id = None
            if resolved_booking_id is None:
                # Same message for "doesn't exist" and "not yours" — don't
                # leak which booking ids exist to a different user.
                return "None of your bookings matches that. Send /checks to choose one."
            results = SqliteCheckHistoryRepository(store).get_recent(
                resolved_booking_id, limit=5
            )
        booking = owned[resolved_booking_id]
        title = (
            f"{booking.display_name} · "
            f"{stay(booking.stay_dates.check_in, booking.stay_dates.check_out)}"
        )
        if not results:
            return f"No checks yet for {title}."
        lines = [f"Recent price checks for {title}", f"You paid {money(booking.baseline_price)}"]
        for result in results:
            if result.live_price is not None:
                detail = (
                    f"{money(result.live_price)}, "
                    f"{versus_paid(result.live_price, booking.baseline_price)}"
                )
            elif result.failure_reason is not None:
                detail = failure_text(result.failure_reason, car=booking.car_facts is not None)
            else:
                detail = "no price found"
            lines.append(f"{moment(result.checked_at)}: {detail}")
        return "\n".join(lines)

    def _checks(cmd: IncomingCommand) -> None:
        booking_id = cmd.args.strip()
        if not booking_id:
            if callback_router is None or client is None or send is None:
                reply(cmd.chat_id, "Usage: /checks <booking_id>")
                return
            if not db_path.exists():
                reply(cmd.chat_id, "No bookings registered yet.")
                return
            with SqliteStore(db_path) as store:
                user = _resolve_active_user(store, cmd.user_id)
                if user is None:
                    reply(cmd.chat_id, _NOT_RECOGNIZED)
                    return
                bookings = SqliteBookingRepository(store).list_all_for_user(user.user_id)
            if not bookings:
                reply(cmd.chat_id, "No bookings registered yet.")
                return
            keyboard = {
                "inline_keyboard": [
                    [
                        {
                            "text": (
                                f"{booking.display_name[:35]} · "
                                f"{booking.stay_dates.check_in:%b %d}–"
                                f"{booking.stay_dates.check_out:%b %d}"
                            ),
                            "callback_data": f"checks:{booking.booking_id}",
                        }
                    ]
                    for booking in bookings[:10]
                ]
            }
            send(cmd.chat_id, "Choose a booking to view recent checks:", keyboard)
            return
        reply(cmd.chat_id, _checks_text(cmd.user_id, booking_id))

    if callback_router is not None and client is not None:

        def _checks_callback(callback: IncomingCallback) -> None:
            booking_id = callback.data.removeprefix("checks:")
            text = _checks_text(callback.user_id, booking_id)
            try:
                client.answer_callback_query(callback.callback_query_id)
            except Exception:
                logger.warning(
                    "Could not answer checks callback %s",
                    callback.callback_query_id,
                )
            try:
                client.edit_message_text(callback.chat_id, callback.message_id, text)
            except Exception:
                # The read is complete even if the original Telegram message
                # was deleted before it could be edited.
                logger.warning(
                    "Could not edit checks result message %s", callback.message_id
                )

        callback_router.register("checks:", _checks_callback)

    router.register("/start", _start)
    router.register("/help", _help)
    router.register("/status", _status)
    router.register("/bookings", _bookings)
    router.register("/savings", _savings)
    router.register("/checks", _checks)
