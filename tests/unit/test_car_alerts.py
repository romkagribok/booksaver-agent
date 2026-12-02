from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from booksaver.application.savings_pipeline import render_alert
from booksaver.domain.mobile_web import GeniusEvidence, MobileProfileId, PriceSourceProvenance
from booksaver.domain.models import Booking
from booksaver.domain.savings import SavingsOpportunity
from booksaver.domain.value_objects import (
    ConfirmationId,
    Money,
    Platform,
    ProductType,
    Property,
    RefundabilityPolicy,
    RoomType,
    StayDates,
)
from tests.unit.test_car_reservation_facts import booked_facts


def car_booking() -> Booking:
    facts = booked_facts()
    return Booking(
        booking_id="car-1", platform=Platform.BOOKING_COM, product_type=ProductType.CAR,
        confirmation_id=ConfirmationId.of("1234567890"),
        property=Property("Budget", "https://cars.booking.com/my-booking/987654321"),
        stay_dates=StayDates(facts.pick_up_at.date(), facts.drop_off_at.date()),
        room_type=RoomType("Premium"), baseline_price=Money.of("281.95", "EUR"),
        refundability=RefundabilityPolicy(True, "Full refund", None),
        registered_at=datetime(2026, 12, 2, tzinfo=UTC), car_facts=facts,
    )


def opportunity() -> SavingsOpportunity:
    return SavingsOpportunity(
        opportunity_id="o", booking_id="car-1", check_id="c",
        baseline_price=Money.of("281.95", "EUR"), live_price=Money.of("259.95", "EUR"),
        amount_saved=Money.of("22.00", "EUR"), percent_saved=Decimal("7.80"),
        validated_at=datetime(2026, 12, 2, tzinfo=UTC),
    )


def test_car_alert_names_the_car_terms_and_charge_currency_without_hotel_words():
    source = PriceSourceProvenance(
        profile_id=next(iter(MobileProfileId)), session_revision_id="rev",
        genius_evidence=GeniusEvidence.APPLIED_OR_PRESENT,
        observed_at=datetime(2026, 12, 2, tzinfo=UTC),
    )
    subject, body = render_alert(
        opportunity(), car_booking(), price_source=source,
        offer_room="SUV (Alfa Romeo Stelvio 4x4 or similar) · charged in USD",
        offer_room_better=True,
    )
    assert subject == "BookSaver: save 22.00 EUR (7.80%) on your Budget car rental"
    assert "Car (yours)  : Budget · Premium (Alfa Romeo Stelvio or similar)" in body
    assert ("Car (offer)  : SUV (Alfa Romeo Stelvio 4x4 or similar) · charged in USD "
            "(a better car)") in body
    assert ("Pick-up      : 27 Jan 2027, 22:00 · Test Airport "
            "(On Airport - Desk in Terminal)") in body
    assert "Drop-off     : 1 Feb 2027, 18:30 · Test Airport" in body
    assert "Checked as   : signed in" in body and "Genius" in body
    assert body.rstrip().endswith("it never cancels or books.")
    assert "Review and make any changes directly in Booking.com" in body
    for hotel_word in ("Room", "Meals", "guests", "Property", "http"):
        assert hotel_word not in body


def test_display_name_is_the_car_label_or_the_hotel_name():
    car = car_booking()
    assert car.display_name == "Budget · Premium (Alfa Romeo Stelvio or similar)"
    hotel = Booking(**{**car.__dict__, "car_facts": None, "product_type": ProductType.HOTEL})
    assert hotel.display_name == "Budget"
