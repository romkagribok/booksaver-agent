from __future__ import annotations

import pytest

from booksaver.domain.value_objects import Money
from booksaver.infrastructure.browser.car_deal_price import DealPrice, parse_deal_price


def test_booking_reward_and_provider_equivalent() -> None:
    lines = [
        "Car price breakdown",
        "Car rental charge",
        "US$202.29",
        "Booking reward",
        "-US$10.11",
        "Total rental price",
        "US$192.18 (€179.87)",
        "Continue",
    ]

    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("179.87", "EUR"), "USD", True, True,
    )
    assert parse_deal_price(lines, "USD") == DealPrice(
        Money.of("192.18", "USD"), None, True, False,
    )


def test_equivalent_can_follow_the_primary_total_on_its_own_line() -> None:
    lines = ["Price breakdown", "Total rental price: US$192.18", "€179.87", "Continue"]

    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("179.87", "EUR"), "USD", None, True,
    )


def test_explicit_approximation_and_charge_currency() -> None:
    lines = [
        "Car price breakdown",
        "Car rental charge",
        "€ 300.10",
        "Total",
        "approx.",
        "€ 259.95",
        "EUR prices are approx. You'll pay in USD, because that's your local currency.",
        "Continue",
    ]

    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("259.95", "EUR"), "USD", None, True,
    )


def test_explicit_total_without_price_breakdown() -> None:
    lines = ["View drop-off instructions", "Total", "approx.", "€ 321.49"]

    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("321.49", "EUR"), None, None, True,
    )


def test_same_currency_charge_notice_is_omitted() -> None:
    lines = ["Total: US$192.18", "You'll pay in USD."]

    assert parse_deal_price(lines, "USD") == DealPrice(
        Money.of("192.18", "USD"), None, None, False,
    )


def test_reward_without_complete_breakdown_remains_unproven() -> None:
    lines = ["Car price breakdown", "Booking reward: -€10.11", "Total: €192.18"]

    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("192.18", "EUR"), None, None, False,
    )


def test_same_explicit_total_can_appear_more_than_once() -> None:
    lines = ["Car price breakdown", "Total: US$192.18", "Total rental price: US$192.18 (€179.87)"]

    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("179.87", "EUR"), "USD", None, True,
    )


@pytest.mark.parametrize(
    "lines",
    [
        ["Car price breakdown", "Car rental charge", "€200.00"],
        ["Car price breakdown", "Subtotal", "€200.00", "Total savings: €10.00"],
        ["Car price breakdown", "Continue", "Total: €200.00"],
        ["Total: €200.00", "Car price breakdown", "Subtotal: €190.00"],
        ["Total"],
        ["Total: €180.00", "Continue", "Total: €220.00"],
        ["Total: €180.00", "Car price breakdown", "Total: €220.00"],
        ["Total: US$192.18 (€179.87)", "You'll pay in GBP."],
        ["Total", "€180.00", "€220.00"],
        ["Total", "-€200.00"],
        ["Total", "€200.00 – €210.00"],
        ["Total", "€200.00", "€210.00"],
        ["Total", "€200.00 (€210.00)"],
        ["Total", "US$192.18", "Continue", "€179.87"],
        ["Total: US$192.18", "You'll pay in EUR."],
        ["Total: $192.18"],
        ["Total: €200.00", "Total rental price: €210.00"],
        ["Total: €200.00", "You'll pay in USD.", "You'll pay in GBP."],
        [
            "Car price breakdown",
            "Car rental charge: US$202.29",
            "Booking reward: -US$10.11",
            "Total: US$192.19 (€179.87)",
        ],
    ],
)
def test_unproven_totals_fail_closed(lines: list[str]) -> None:
    assert parse_deal_price(lines, "EUR") is None
