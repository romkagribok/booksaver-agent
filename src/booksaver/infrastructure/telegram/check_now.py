from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from booksaver.application.savings_pipeline import qualifying_alternatives
from booksaver.daemon.check_coordinator import (
    CheckCoordinator,
    ImmediateAdmission,
    ImmediateCompletion,
    ImmediateCompletionKind,
)
from booksaver.domain.car_rental import CarQuote
from booksaver.domain.check_result import CheckOutcome
from booksaver.domain.models import Booking
from booksaver.domain.savings import MINIMUM_SAVING
from booksaver.domain.value_objects import Money
from booksaver.infrastructure.persistence.sqlite_store import (
    SqliteBookingRepository,
    SqliteStore,
    SqliteUserRepository,
)

from .client import TelegramBotClient
from .plain_text import checked_as, failure_text, money, versus_paid
from .router import CallbackRouter, CommandRouter, IncomingCallback, IncomingCommand

logger = logging.getLogger(__name__)

Reply = Callable[[int, str], None]
Send = Callable[[int, str, dict[str, Any] | None], None]

_UNAVAILABLE = "That booking is not available. Choose one of your active bookings."


def _quote_text(total: Money, quote: CarQuote | None) -> str:
    if quote is None:
        return money(total)
    text = ("approx. " if quote.approximate else "") + money(total)
    if quote.charge_currency:
        text += f" (charged in {quote.charge_currency})"
    if quote.reward_applied:
        text += " with Booking reward"
    return text


def register_check_now_command(
    *,
    router: CommandRouter,
    callback_router: CallbackRouter,
    reply: Reply,
    send: Send,
    client: TelegramBotClient,
    db_path: Path,
    coordinator: CheckCoordinator | None,
) -> None:
    """Register caller-scoped `/checknow` selection and background reporting."""

    def _owned_active(telegram_user_id: int) -> list[Booking]:
        if not db_path.exists():
            return []
        with SqliteStore(db_path) as store:
            user = SqliteUserRepository(store).get_by_telegram_id(telegram_user_id)
            if user is None or not user.is_active:
                return []
            return SqliteBookingRepository(store).list_active_for_user(user.user_id)

    def _resolve(telegram_user_id: int, selector: str) -> Booking | None:
        bookings = _owned_active(telegram_user_id)
        exact = [booking for booking in bookings if booking.booking_id == selector]
        if len(exact) == 1:
            return exact[0]
        if len(selector) < 8:
            return None
        matches = [booking for booking in bookings if booking.booking_id.startswith(selector)]
        return matches[0] if len(matches) == 1 else None

    def _format_completion(completion: ImmediateCompletion, booking: Booking) -> str:
        if completion.kind is ImmediateCompletionKind.UNAVAILABLE:
            return completion.unavailable_detail or _UNAVAILABLE
        result = completion.result
        if result is None:
            return "The live check could not be completed. Please try again later."
        name = completion.property_name or booking.display_name
        paid = booking.baseline_price
        options = qualifying_alternatives(booking, result)
        summary = ""
        if options:
            lines = [
                f"{item.quote.terms.pick_up_name} → {item.quote.terms.drop_off_name} "
                f"· {_quote_text(item.total, item.quote)}" for item in options
            ]
            summary = "\nTerminal alternatives on mobile web (check the desk):\n" + "\n".join(lines)
        if result.outcome is CheckOutcome.SUCCESS and result.live_price is not None:
            live = result.live_price
            quote = _quote_text(live, result.car_quote)
            text = f"{name}: {quote} now, {versus_paid(live, paid)} ({money(paid)})."
            saved = paid.amount - live.amount
            if live.currency == paid.currency and 0 < saved < MINIMUM_SAVING:
                text += f" That is under the {MINIMUM_SAVING} {paid.currency} alert minimum."
            if result.price_source is not None:
                text += f"\nChecked while {checked_as(result.price_source)}."
            if booking.car_facts is not None:
                text += "\nMobile web deal price. App or checkout prices may differ."
            return text + summary
        if result.car_alternatives:
            if summary:
                summary += "\nApp or checkout prices may differ."
            return f"{name}: no price verified for the booked desk." + summary
        reason = result.failure_reason
        if reason is None:
            return f"{name}: the check could not finish. The next check will try again."
        detail = failure_text(reason, car=booking.car_facts is not None)
        return f"{name}: no price this time; {detail}."

    def _request(telegram_user_id: int, chat_id: int, booking: Booking) -> str:
        if coordinator is None:
            return "Immediate checks are unavailable until the daemon is restarted."

        def _start_after_sync() -> None:
            # The refreshed inventory may have dropped or changed this booking.
            current = _resolve(telegram_user_id, booking.booking_id)
            send(
                chat_id,
                _UNAVAILABLE if current is None
                else _start(telegram_user_id, chat_id, current),
                None,
            )

        if coordinator.after_inventory_sync(telegram_user_id, _start_after_sync):
            return (
                "Your reservations are still loading from Booking.com. "
                f"I'll start checking {booking.display_name} as soon as that finishes."
            )
        return _start(telegram_user_id, chat_id, booking)

    def _start(telegram_user_id: int, chat_id: int, booking: Booking) -> str:
        assert coordinator is not None

        def _complete(completion: ImmediateCompletion) -> None:
            send(chat_id, _format_completion(completion, booking), None)

        admission = coordinator.request_immediate(
            telegram_user_id, booking.booking_id, _complete
        )
        if admission is ImmediateAdmission.BUSY:
            return (
                "BookSaver's browser is busy connecting, refreshing reservations, or "
                "checking prices. Your price check was not started or queued. "
                "Wait for the current operation to finish, then send /checknow again."
            )
        if admission is ImmediateAdmission.STOPPING:
            return "BookSaver is shutting down; no new check was started."
        return f"Checking {booking.display_name} now. I'll send the result here."

    def _send_picker(telegram_user_id: int, chat_id: int) -> None:
        bookings = _owned_active(telegram_user_id)
        if not bookings:
            reply(
                chat_id,
                "No reservations are currently eligible for price-drop checks. "
                "Send /bookings to see every reservation and the reasons.",
            )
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
                        "callback_data": f"checknow:{booking.booking_id}",
                    }
                ]
                for booking in bookings[:10]
            ]
        }
        send(chat_id, "Choose a booking to check now:", keyboard)

    def _command(cmd: IncomingCommand) -> None:
        selector = cmd.args.strip()
        if selector:
            booking = _resolve(cmd.user_id, selector)
            reply(cmd.chat_id, _UNAVAILABLE if booking is None else _request(
                cmd.user_id, cmd.chat_id, booking
            ))
            return
        if coordinator is not None and coordinator.after_inventory_sync(
            cmd.user_id, lambda: _send_picker(cmd.user_id, cmd.chat_id)
        ):
            reply(
                cmd.chat_id,
                "Your reservations are still loading from Booking.com. "
                "I'll show them here to choose from as soon as they're ready.",
            )
            return
        _send_picker(cmd.user_id, cmd.chat_id)

    def _callback(callback: IncomingCallback) -> None:
        selector = callback.data.removeprefix("checknow:")
        booking = _resolve(callback.user_id, selector)
        text = _UNAVAILABLE if booking is None else _request(
            callback.user_id, callback.chat_id, booking
        )
        try:
            client.answer_callback_query(callback.callback_query_id)
        except Exception:
            logger.warning("Could not answer check-now callback")
        try:
            client.edit_message_text(callback.chat_id, callback.message_id, text)
        except Exception:
            logger.warning("Could not edit check-now selection message")

    router.register("/checknow", _command)
    callback_router.register("checknow:", _callback)
