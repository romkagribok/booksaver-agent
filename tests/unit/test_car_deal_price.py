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


MOBILE_CHARGE = [
    "Car price breakdown", "Car rental charge", "€ 200.00", "$ 220.00",
    "Booking reward", "You get 5% off your rental with Booking.com", "−$ 11.00",
    "EUR prices are approx. You'll pay in USD, because that's your local currency.",
    "Total", "approx.", "€ 190.00", "Continue",
]


def test_signed_in_mobile_charge_uses_the_explicit_display_total_once() -> None:
    lines = MOBILE_CHARGE.copy()
    assert parse_deal_price(lines, "EUR") == DealPrice(
        Money.of("190.00", "EUR"), "USD", None, True,
    )
    assert lines == MOBILE_CHARGE
    assert parse_deal_price(lines, "USD") is None
    assert parse_deal_price(lines, "CAD") is None
    plain = lines[:4] + lines[7:10] + ["€ 200.00", "Continue"]
    assert parse_deal_price(plain, "EUR") == DealPrice(
        Money.of("200.00", "EUR"), "USD", None, True,
    )


@pytest.mark.parametrize("index,replacement", [
    (2, "€ 210.00"), (3, "US$ 222.00"), (3, "$ 221.00"),
    (5, "Booking.com up to 5% off"), (5, "Booking.com 5% off not applied"),
    (5, "You get 5% off"), (5, "Booking.com 10% off"), (5, "Booking.com €1 5% off"),
    (6, "$ 11.00"), (6, "-$ 10.99"), (6, "-€ 11.00"), (6, "−"),
    (7, "EUR prices are approx."), (7, "You'll pay in USD."),
    (7, "EUR prices are approx. You'll pay in CAD."),
    (7, "EUR prices are approx. You'll pay in USD. You'll pay in GBP."),
    (8, "Subtotal"), (9, "Estimate"), (10, "€ 1.00"), (10, "€ 189.98"),
    (10, "€ 200.00"), (10, "€ 190.00 ($ 209.00)"), (10, "US$ 209.00"),
    (11, "US$ 210.00"), (11, "€ 195.00"), (11, "Total Approx. € 185.00"),
])
def test_mobile_charge_requires_consistent_evidence(index: int, replacement: str) -> None:
    lines = MOBILE_CHARGE.copy()
    lines[index] = replacement
    assert parse_deal_price(lines, "EUR") is None


def test_capitalized_approximate_footer_cannot_hide_conflicts() -> None:
    for prefix in ("Approx.", "approximately", "APPROXIMATELY"):
        assert parse_deal_price(["Total: €100", "Continue", f"Total {prefix} €101"], "EUR") is None
