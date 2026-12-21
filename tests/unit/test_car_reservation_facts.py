from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, date, datetime

import pytest

from booksaver.domain.account_sync import (
    EligibilityReason,
    EligibilityStatus,
    ReservationLifecycle,
    ReservationObservation,
    evaluate_eligibility,
)
from booksaver.domain.car_rental import CarFacts
from booksaver.domain.inventory_executor import (
    EvidenceCompleteness,
    InventoryScope,
    ObservedReservation,
)
from booksaver.domain.value_objects import Money, ProductType
from booksaver.infrastructure.browser.browser_use_inventory_executor import _with_car_facts
from booksaver.infrastructure.browser.car_reservation_facts import (
    apollo_cars_by_id,
    parse_car_reservation,
)
from booksaver.infrastructure.browser.inventory_traversal import inventory_page_kind
from booksaver.infrastructure.browser.session_bootstrap import CodeOwnedSessionBootstrap
from tests.unit.car_fixtures import CAR_APOLLO, CAR_TEXT, CAR_URL

NOW = datetime(2026, 12, 2, 12, tzinfo=UTC)


def parse(text=CAR_TEXT, apollo=CAR_APOLLO, url=CAR_URL, now=NOW):
    return parse_car_reservation(text, dict(apollo), url=url, observed_at=now)


def test_reservation_page_and_apollo_give_every_car_fact():
    payload = parse()
    assert payload is not None
    assert payload["confirmation_id"] == payload["remote_id"] == "1234567890"
    assert payload["product_type"] == "car"
    assert payload["property_name"] == "Budget"
    assert payload["property_reference"] == "https://cars.booking.com/my-booking/987654321"
    assert payload["room_type"] == "Premium"
    assert (payload["check_in"], payload["check_out"]) == ("2027-01-27", "2027-02-01")
    assert (payload["lifecycle"], payload["scope"]) == ("upcoming", "upcoming")
    assert (payload["booked_total"], payload["currency"], payload["all_in"]) == (
        "281.95", "EUR", "explicit")
    assert payload["refundability"] == "explicit_refundable"
    assert payload["refund_deadline"] == "2027-01-25"
    facts = CarFacts.from_json(payload["car_facts"])
    assert facts.pick_up.name == "Test Airport"
    assert facts.pick_up.desk == "On Airport - Desk in Terminal"
    assert facts.drop_off.name == "Test Airport" and facts.drop_off.desk == ""
    assert (facts.transmission, facts.payment) == ("automatic", "pay_now")
    assert facts.inclusions == ("Snow Chains",)
    assert facts.model == "Alfa Romeo Stelvio"
    assert facts.pick_up_at.isoformat() == "2027-01-27T22:00:00+01:00"


def test_driver_details_never_leave_the_page():
    payload = parse()
    assert payload is not None
    flat = json.dumps(payload)
    for private in ("Test Driver", "driver@example.invalid", "XX1234"):
        assert private not in flat


@pytest.mark.parametrize("change", [
    ("Your car rental booking\n", ""),
    ("Booking number\n1234567890", "Booking number\nabc"),
])
def test_unrecognised_page_gives_no_payload(change):
    assert parse(CAR_TEXT.replace(*change)) is None


@pytest.mark.parametrize("change", [
    ("Pay now\n", "Pay later maybe\n"),
    ("Supplied by Budget", "Supplied by Other"),
    ("Automatic\n", ""),
])
def test_unreadable_fact_leaves_car_facts_unknown(change):
    payload = parse(CAR_TEXT.replace(*change))
    assert payload is not None and payload["car_facts"] == "unknown"


def test_unparsed_deadline_keeps_refundability_unknown():
    payload = parse(CAR_TEXT.replace("Monday, January 25, 2027 · 3:59 PM", "soon"))
    assert payload is not None and "refundability" not in payload


def test_same_day_rental_keeps_lifecycle_but_not_dates():
    apollo = dict(CAR_APOLLO, endDateTime="2027-01-27T23:30:00.000+01:00")
    payload = parse(apollo=apollo)
    assert payload is not None
    assert payload["lifecycle"] == "upcoming" and "check_in" not in payload


def test_apollo_nodes_are_indexed_by_reservation_id():
    assert set(apollo_cars_by_id([CAR_APOLLO, {"bookingUrl": "x"}, None])) == {"987654321"}
    assert apollo_cars_by_id("bad") == {}


@pytest.mark.parametrize("status", ["CANCELLED", "CANCELED", "PENDING", None])
def test_confirmed_page_without_confirmed_apollo_cannot_be_monitored(status):
    assert parse(apollo=dict(CAR_APOLLO, reservationStatus=status)) is None


def test_conflicting_car_statuses_fail_closed():
    assert parse(CAR_TEXT + "\nCancelled") is None
    cancelled = dict(CAR_APOLLO, reservationStatus="CANCELLED")
    assert apollo_cars_by_id([CAR_APOLLO, cancelled, CAR_APOLLO]) == {}


def test_car_facts_round_trip_and_validation():
    facts = CarFacts.from_json(parse()["car_facts"])  # type: ignore[index]
    assert CarFacts.from_json(facts.to_json()) == facts
    with pytest.raises(ValueError):
        CarFacts.from_json("{}")
    with pytest.raises(ValueError):
        replace(facts, transmission="cvt")
    with pytest.raises(ValueError):
        replace(facts, drop_off_at=facts.pick_up_at)


def test_car_page_kind_is_recognised_only_for_the_exact_route():
    assert inventory_page_kind(CAR_URL) == "car_detail"
    assert inventory_page_kind("https://cars.booking.com/my-booking/1") == "car_detail"
    for url in ("https://cars.booking.com/my-booking/1/cancel",
                "https://cars.booking.com/my-booking/1?action=cancel",
                "https://cars.booking.com/search-results"):
        assert inventory_page_kind(url) is None


def test_replayed_waf_token_is_not_restored():
    cookies = [{"name": "aws-waf-token", "value": "x", "domain": ".booking.com", "path": "/"},
               {"name": "bkng", "value": "y", "domain": ".booking.com", "path": "/"}]
    decoded = CodeOwnedSessionBootstrap._decode_cookies(json.dumps(cookies).encode())  # noqa: SLF001
    assert [c["name"] for c in decoded] == ["bkng"]
    with pytest.raises(ValueError):
        CodeOwnedSessionBootstrap._decode_cookies(json.dumps(cookies[:1]).encode())  # noqa: SLF001


def car_observation(**changes):
    facts = CarFacts.from_json(parse()["car_facts"])  # type: ignore[index]
    base = dict(
        remote_id="1234567890", lifecycle=ReservationLifecycle.UPCOMING, observed_at=NOW,
        confirmation_id="1234567890", property_name="Budget",
        property_ref="https://cars.booking.com/my-booking/987654321",
        check_in=date(2027, 1, 27), check_out=date(2027, 2, 1), room_type="Premium",
        booked_total=Money.of("281.95", "EUR"), refundable=True,
        refund_deadline=date(2027, 1, 25), product_type=ProductType.CAR, car_facts=facts,
    )
    base.update(changes)
    return ReservationObservation(**base)


def test_car_is_eligible_without_occupancy():
    decision = evaluate_eligibility(car_observation(), today=NOW.date())
    assert decision.status is EligibilityStatus.ELIGIBLE


@pytest.mark.parametrize("changes,reason", [
    ({"car_facts": None}, EligibilityReason.MISSING_CAR_FACTS),
    ({"refund_deadline": None}, EligibilityReason.REFUNDABILITY_UNKNOWN),
    ({"refund_deadline": date(2026, 12, 1)}, EligibilityReason.REFUND_DEADLINE_PASSED),
])
def test_car_without_facts_or_deadline_is_not_monitored(changes, reason):
    decision = evaluate_eligibility(car_observation(**changes), today=NOW.date())
    assert decision.status is EligibilityStatus.INELIGIBLE and reason in decision.reasons


def test_hotel_cannot_carry_car_facts():
    with pytest.raises(ValueError):
        car_observation(product_type=ProductType.HOTEL)


def test_grouped_car_pages_are_marked_and_get_their_facts():
    payload = parse()
    assert payload is not None
    observed = ObservedReservation(
        remote_id="1234567890", identity_evidence=EvidenceCompleteness.COMPLETE,
        scope=InventoryScope.UPCOMING,
    )
    hotel = replace(observed, remote_id="555555")
    marked = _with_car_facts((observed, hotel), [payload, {"remote_id": "555555"}])
    assert marked[0].product_type is ProductType.CAR and marked[0].car_facts is not None
    assert marked[1].product_type is ProductType.HOTEL and marked[1].car_facts is None
    unread = _with_car_facts((observed,), [dict(payload, car_facts="unknown")])
    assert unread[0].product_type is ProductType.CAR and unread[0].car_facts is None


def booked_facts():
    return CarFacts.from_json(parse()["car_facts"])  # type: ignore[index]


def matching_offer(**changes):
    from booksaver.domain.car_rental import CarOffer

    base = dict(
        supplier="Budget", pick_up_name="Test Airport", drop_off_name="Test Airport",
        pick_up_local=(1, 27, 22, 0), drop_off_local=(2, 1, 18, 30), transmission="automatic",
        desk="terminal", unlimited_mileage=True, free_cancellation=True, payment="pay_now",
        inclusions=("snow chains", "Extra"),
    )
    base.update(changes)
    return CarOffer(**base)


def test_matching_offer_passes_every_car_rule():
    from booksaver.domain.car_rental import car_offer_rejections

    assert car_offer_rejections(booked_facts(), matching_offer()) == ()


@pytest.mark.parametrize("changes,reason", [
    ({"supplier": "Sixt"}, "supplier"),
    ({"pick_up_name": "Test Airport T2"}, "pick_up_depot"),
    ({"drop_off_name": "Other City"}, "drop_off_depot"),
    ({"desk": "shuttle"}, "desk_type"),
    ({"desk": "unknown"}, "desk_type"),
    ({"pick_up_local": (1, 27, 10, 0)}, "pick_up_time"),
    ({"drop_off_local": (2, 2, 18, 30)}, "drop_off_time"),
    ({"transmission": "manual"}, "transmission"),
    ({"unlimited_mileage": False}, "mileage"),
    ({"inclusions": ()}, "inclusions"),
    ({"free_cancellation": False}, "free_cancellation"),
    ({"payment": "pay_at_pickup"}, "payment"),
])
def test_each_car_rule_rejects_an_otherwise_matching_offer(changes, reason):
    from booksaver.domain.car_rental import car_offer_rejections

    assert car_offer_rejections(booked_facts(), matching_offer(**changes)) == (reason,)


def test_car_node_must_match_the_qualified_detail_route():
    for url in [
        CAR_URL.replace("cars.booking.com", "example.invalid"),
        CAR_URL.replace("987654321", "987654322"),
        CAR_URL + "&action=cancel",
    ]:
        node = dict(CAR_APOLLO, bookingUrl=url)
        assert parse(apollo=node) is None
        assert parse(url=url) is None
        assert parse(text="Your booking is cancelled\nBooking number\n1234567890",
                     apollo=dict(node, reservationStatus="CANCELLED")) is None


def test_conflicting_duplicate_price_rejected_even_when_status_agrees():
    conflicting = dict(CAR_APOLLO, price=dict(CAR_APOLLO["price"], amount=99))
    assert apollo_cars_by_id([CAR_APOLLO, conflicting, CAR_APOLLO]) == {}
    assert apollo_cars_by_id([CAR_APOLLO, CAR_APOLLO]) == {"987654321": CAR_APOLLO}


def test_bad_dates_do_not_abort_the_remaining_car_reads():
    payload = parse(apollo=dict(CAR_APOLLO, endDateTime="2027-02-01T18:30:00"))
    assert payload and payload["car_facts"] == payload["lifecycle"] == "unknown"
    payload = parse(text=CAR_TEXT.replace("January 25", "January 32"))
    assert payload and "refundability" not in payload and "refund_deadline" not in payload
