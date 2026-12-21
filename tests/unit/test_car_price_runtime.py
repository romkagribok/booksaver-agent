from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from booksaver.domain.browser_executor import (
    ExecutionLimits,
    PriceExecutionRequest,
    PriceExecutionStatus,
    SessionLeaseReference,
    TrustedPriceQuery,
)
from booksaver.domain.value_objects import StayDates
from booksaver.infrastructure.browser.car_price_runtime import (
    car_search_url,
    parse_car_card,
    parse_deal_page,
    run_car_price_check,
    search_facts,
)
from tests.unit.test_car_reservation_facts import booked_facts

CARD = """Booking reward
SUV
Alfa Romeo Stelvio 4x4 or similar
5 seats
Automatic
4 checked bags
Unlimited mileage
Test Airport
0 miles from center
Price includes Snow Chains
Price for 5 days:
€ 374
€ 260
Free cancellation
Customer rating 8.2 Very good, for Budget at Test Airport"""

DEAL = """Skip to main content
Your deal
Free cancellation up to 48 hours before pick-up
Rental counter in terminal
SUV
Alfa Romeo Stelvio 4x4 or similar
Automatic
Unlimited mileage
Test Airport
Price includes Snow Chains
Pay now
Customer rating 8.2 Very good, for Budget at Test Airport
Pick-up and drop-off
Wed, Jan 27 · 10:00 PM
Test Airport
View pick-up instructions
Mon, Feb 1 · 6:30 PM
Test Airport
View drop-off instructions
Car price breakdown
Car rental charge
€ 300.10
Total
approx.
€ 259.95
EUR prices are approx. You'll pay in USD, because that's your local currency.
Continue"""

DEAL_HREF = "https://cars.booking.com/package/deal/token-a/1"


def request():
    facts = booked_facts()
    now = datetime(2026, 12, 2, tzinfo=UTC)
    return PriceExecutionRequest(
        execution_id="agentic-car", owner_user_id=4, booking_id="booking-car",
        query=TrustedPriceQuery(
            property_name="Budget",
            property_reference="https://cars.booking.com/my-booking/987654321",
            stay_dates=StayDates(date(2027, 1, 27), date(2027, 2, 1)), occupancy=None,
            currency="EUR", room_type="Premium", car_facts=facts,
        ),
        session_lease=SessionLeaseReference("lease", 4, "booking-car", "agentic-car",
                                            now + timedelta(minutes=5)),
        limits=ExecutionLimits(deadline=now + timedelta(minutes=3)),
    )


def test_search_url_carries_the_booked_rental_and_currency():
    query = parse_qs(urlsplit(car_search_url(booked_facts(), "EUR")).query)
    assert query["coordinates"] == ["45.5,8.5"] and query["dropCoordinates"] == ["45.5,8.5"]
    assert (query["puDay"], query["puMonth"], query["puHour"]) == (["27"], ["1"], ["22"])
    assert (query["doDay"], query["doMonth"], query["doMinute"]) == (["1"], ["2"], ["30"])
    assert query["filterCriteria_supplier"] == ["Budget"] and query["prefcurrency"] == ["EUR"]
    assert search_facts(car_search_url(booked_facts(), "EUR")) == {
        "check_in": date(2027, 1, 27), "check_out": date(2027, 2, 1),
        "supplier": "Budget", "currency": "EUR"}


def test_card_and_deal_page_are_read_by_code():
    card = parse_car_card(DEAL_HREF, CARD, "EUR")
    assert card is not None
    assert (card.car_class, card.model, card.supplier, card.depot) == (
        "SUV", "Alfa Romeo Stelvio 4x4", "Budget", "Test Airport")
    assert card.price.amount == Decimal("260") and card.price.currency == "EUR"
    assert card.free_cancellation and card.unlimited_mileage and not card.shuttle
    deal = parse_deal_page(DEAL, card, "EUR")
    assert deal is not None
    assert deal.total.amount == Decimal("259.95")
    assert deal.charge_currency == "USD"
    assert deal.offer.pick_up_local == (1, 27, 22, 0)
    assert deal.offer.drop_off_local == (2, 1, 18, 30)
    assert deal.offer.payment == "pay_now" and deal.offer.inclusions == ("Snow Chains",)


def test_card_without_supplier_or_price_is_dropped():
    assert parse_car_card(DEAL_HREF, CARD.replace("for Budget at Test Airport", ""), "EUR") is None
    assert parse_car_card(DEAL_HREF, CARD.replace("Price for 5 days:", "Price"), "EUR") is None


class Decider:
    def __init__(self, answer="same", confidence=0.95):
        self.answer, self.confidence, self.calls = answer, confidence, 0

    async def ask(self, state, questions):
        self.calls += 1
        answer = SimpleNamespace(choice=self.answer, confidence=self.confidence)
        return SimpleNamespace(choice=lambda _key: answer)


def browse(pages):
    visited = []

    async def navigate(url):
        visited.append(url)
        return True

    async def read():
        url = visited[-1]
        page = pages(url)
        return {"url": url, **page} if page is not None else None

    return visited, navigate, read


def search_page(url, cards):
    return {"url": url, "title": "Search Results", "text": "results", "signIn": False,
            "cards": [{"href": href, "text": text} for href, text in cards]}


def run(pages, decider=None):
    import booksaver.infrastructure.browser.car_price_runtime as runtime

    visited, navigate, read = browse(pages)
    steps = []

    async def no_sleep(_seconds):
        return None

    real_sleep, runtime.asyncio.sleep = runtime.asyncio.sleep, no_sleep  # type: ignore[assignment]
    try:
        result = asyncio.run(run_car_price_check(
            request(), navigate=navigate, read_page=read, decider=decider or Decider(),
            record=steps.append,
        ))
    finally:
        runtime.asyncio.sleep = real_sleep  # type: ignore[assignment]
    return result, visited, steps


def test_cheaper_same_class_deal_becomes_a_proven_offer_without_any_click():
    other = [
        ("https://cars.booking.com/package/deal/token-b/2", CARD.replace("for Budget", "for Sixt")),
        ("https://cars.booking.com/package/deal/token-c/3", CARD.replace("Automatic", "Manual")),
        ("https://cars.booking.com/package/deal/token-d/4",
         CARD.replace("0 miles from center", "Shuttle Bus")),
    ]

    def pages(url):
        if url == DEAL_HREF:
            return {"url": url, "title": "Your deal", "text": DEAL, "signIn": False, "cards": []}
        return search_page(url, [(DEAL_HREF, CARD), *other])

    result, visited, _ = run(pages)
    assert result.status is PriceExecutionStatus.OBSERVED
    assert visited[0].startswith("https://cars.booking.com/search-results?") and visited[1:] == [
        DEAL_HREF]
    observation = result.observation
    assert observation is not None and observation.facts.authenticated is True
    assert observation.facts.property_name == "Budget"
    assert [(o.room_label, o.total.amount, o.room_match) for o in observation.offers] == [
        ("SUV (Alfa Romeo Stelvio 4x4 or similar) · charged in USD", Decimal("259.95"), "same")]


def test_class_jev_rejects_is_never_opened():
    def pages(url):
        return search_page(url, [(DEAL_HREF, CARD)])

    result, visited, _ = run(pages, Decider(answer="neither"))
    assert result.status is PriceExecutionStatus.UNAVAILABLE
    assert len(visited) == 1


def test_deal_failing_a_car_rule_is_not_offered():
    def pages(url):
        if url == DEAL_HREF:
            text = DEAL.replace("Mon, Feb 1 · 6:30 PM", "Mon, Feb 1 · 9:00 AM")
            return {"url": url, "title": "Your deal", "text": text, "signIn": False, "cards": []}
        return search_page(url, [(DEAL_HREF, CARD)])

    result, _, steps = run(pages)
    assert result.status is PriceExecutionStatus.UNAVAILABLE
    assert "deal_rejected:drop_off_time" in steps


def test_no_same_supplier_car_is_no_availability():
    result, visited, steps = run(lambda url: search_page(url, []) | {"text": "No results"})
    assert result.status is PriceExecutionStatus.UNAVAILABLE and len(visited) == 1
    assert "no_cards:no_results" in steps


def test_human_verification_is_a_bot_wall_and_nothing_else_opens():
    def pages(url):
        return {"url": url, "title": "Human Verification", "text": "", "cards": []}

    result, visited, _ = run(pages)
    assert result.status is PriceExecutionStatus.BOT_WALL and len(visited) == 1


def test_car_observation_passes_validation_only_for_the_booked_supplier_and_dates():
    from dataclasses import replace

    from booksaver.domain.browser_executor import (
        ValidationRejection,
        query_identity_rejection,
    )

    def pages(url):
        if url == DEAL_HREF:
            return {"url": url, "title": "Your deal", "text": DEAL, "signIn": False, "cards": []}
        return search_page(url, [(DEAL_HREF, CARD)])

    observation = run(pages)[0].observation
    assert observation is not None
    query = request().query
    assert query_identity_rejection(query, observation.facts) is None
    assert query_identity_rejection(
        query, replace(observation.facts, property_name="Sixt")
    ) is ValidationRejection.PROPERTY_MISMATCH
    assert query_identity_rejection(
        query, replace(observation.facts, check_out=date(2027, 2, 2))
    ) is ValidationRejection.DATE_MISMATCH


def test_deal_page_without_summary_block_uses_the_card():
    lean = """Your deal
Free cancellation up to 48 hours before pick-up
Rental counter in terminal
Included in the price
Unlimited mileage
Budget offers a range of extras (like additional drivers and car seats) on the next page.
Pick-up and drop-off
Wed, Jan 27 · 10:00 PM
Test Airport
View pick-up instructions
Mon, Feb 1 · 6:30 PM
Test Airport
View drop-off instructions
Total
approx.
€ 321.49"""
    card = parse_car_card(DEAL_HREF, CARD, "EUR")
    assert card is not None
    deal = parse_deal_page(lean, card, "EUR")
    assert deal is not None and deal.total.amount == Decimal("321.49")
    assert deal.offer.payment == "pay_now" and deal.offer.supplier == "Budget"
    assert deal.offer.inclusions == ("Snow Chains",) and deal.offer.desk == "terminal"
    pay_later = parse_car_card(DEAL_HREF, CARD + "\nPay at pick-up", "EUR")
    assert pay_later is not None
    assert parse_deal_page(lean, pay_later, "EUR").offer.payment == "pay_at_pickup"  # type: ignore[union-attr]


def test_unreadable_search_or_deals_are_not_reported_as_no_equivalent_rental():
    error = run(lambda url: search_page(url, []) | {"text": "Oops - something went wrong"})[0]
    assert error.status is PriceExecutionStatus.NO_VALID_OBSERVATION

    def pages(url):
        if url == DEAL_HREF:
            return {"url": url, "title": "Your deal", "text": "Total", "signIn": False,
                    "cards": []}
        return search_page(url, [(DEAL_HREF, CARD)])

    unread, _, steps = run(pages)
    assert unread.status is PriceExecutionStatus.NO_VALID_OBSERVATION and "deal_unread" in steps


def test_cards_only_in_another_currency_are_a_currency_mismatch():
    from booksaver.domain.browser_executor import query_identity_rejection

    usd = CARD.replace("€ 374", "US$374").replace("€ 260", "US$260")
    result, visited, steps = run(lambda url: search_page(url, [(DEAL_HREF, usd)]))
    assert result.status is PriceExecutionStatus.OBSERVED and len(visited) == 1
    assert "currency:USD" in steps
    observation = result.observation
    assert observation is not None and observation.facts.currency == "USD"
    # Identity holds, so validation reaches its currency gate: USD facts for an EUR query.
    assert query_identity_rejection(request().query, observation.facts) is None
    assert observation.facts.currency != request().query.currency
    assert all(offer.all_in.value == "unknown" for offer in observation.offers)


def test_deal_page_terms_override_the_card():
    card = parse_car_card(DEAL_HREF, CARD, "EUR")
    assert card is not None
    manual = parse_deal_page(DEAL.replace("Automatic", "Manual"), card, "EUR")
    gps = parse_deal_page(
        DEAL.replace("Price includes Snow Chains", "Price includes GPS"), card, "EUR")
    assert manual is not None and manual.offer.transmission == "manual"
    assert gps is not None and gps.offer.inclusions == ("GPS",)
    from booksaver.domain.car_rental import car_offer_rejections

    assert "transmission" in car_offer_rejections(booked_facts(), manual.offer)
    assert "inclusions" in car_offer_rejections(booked_facts(), gps.offer)


def test_deal_payment_wins_and_a_different_car_is_rejected():
    card = parse_car_card(DEAL_HREF, CARD + "\nPay at pick-up", "EUR")
    assert card is not None
    deal = parse_deal_page(DEAL, card, "EUR")
    assert deal is not None and deal.offer.payment == "pay_now"
    other = parse_deal_page(
        DEAL.replace("SUV\nAlfa Romeo Stelvio 4x4 or similar", "Mini\nFiat 500 or similar"),
        card, "EUR")
    assert other is not None and not other.matches_card

    def pages(url):
        if url == DEAL_HREF:
            text = DEAL.replace(
                "SUV\nAlfa Romeo Stelvio 4x4 or similar", "Mini\nFiat 500 or similar")
            return {"url": url, "title": "Your deal", "text": text, "signIn": False, "cards": []}
        return search_page(url, [(DEAL_HREF, CARD)])

    result, _, steps = run(pages)
    assert result.status is PriceExecutionStatus.UNAVAILABLE and "deal_rejected:car" in steps


def test_deal_without_desk_evidence_is_not_the_same_desk():
    from booksaver.domain.car_rental import car_offer_rejections

    card = parse_car_card(DEAL_HREF, CARD, "EUR")
    assert card is not None
    bare = parse_deal_page(DEAL.replace("Rental counter in terminal\n", ""), card, "EUR")
    assert bare is not None and bare.offer.desk == "unknown"
    assert "desk_type" in car_offer_rejections(booked_facts(), bare.offer)


def test_deal_page_is_read_again_until_its_amount_has_rendered():
    reads = {"deal": 0}

    def pages(url):
        if url == DEAL_HREF:
            reads["deal"] += 1
            text = DEAL if reads["deal"] >= 3 else DEAL.split("Car price breakdown")[0] + "Total"
            return {"url": url, "title": "Your deal", "text": text, "signIn": False, "cards": []}
        return search_page(url, [(DEAL_HREF, CARD)])

    result, _, _ = run(pages)
    assert result.status is PriceExecutionStatus.OBSERVED and reads["deal"] >= 3


def test_deal_limit_reserves_a_slot_for_each_category_and_records_skips():
    # Three cheaper T2 cards cannot displace the only strict deal.
    cards = [
        (DEAL_HREF + str(i), CARD.replace("Test Airport", "Test Airport T2")
         .replace("€ 260", f"€ {170 + i}")) for i in range(3)
    ] + [(DEAL_HREF, CARD)]

    def pages(url):
        if url.startswith(DEAL_HREF):
            text = DEAL if url == DEAL_HREF else DEAL.replace("Test Airport", "Test Airport T2")
            return {"text": text, "signIn": False}
        return search_page(url, cards)

    result, visited, _ = run(pages)
    assert len(visited) == 4 and visited[1] == DEAL_HREF
    assert [d.outcome for d in result.car_decisions] == [
        "alternative", "alternative", "deal_limit", "equivalent",
    ]


def test_class_budget_and_uncertain_choices_are_visible():
    cards = [
        (DEAL_HREF + str(i), CARD.replace("Stelvio", f"Model {i}")) for i in range(14)
    ]
    decider = Decider(confidence=0.6)
    result, visited, _ = run(lambda url: search_page(url, cards), decider)
    assert len(visited) == 1 and decider.calls == 2
    assert result.status is PriceExecutionStatus.NO_VALID_OBSERVATION
    assert [d.class_verdict for d in result.car_decisions] == [
        *(["low_confidence"] * 12), "class_limit", "class_limit",
    ]


def test_deal_cannot_erase_or_change_a_card_terminal():
    for replacement in ("Test Airport", "Test Airport T3", "Other Airport T2"):
        def pages(url):
            if url == DEAL_HREF:
                return {"text": DEAL.replace("Test Airport", replacement), "signIn": False}
            return search_page(url, [(DEAL_HREF, CARD.replace("Test Airport", "Test Airport T2"))])

        result, _, _ = run(pages)
        assert result.status is PriceExecutionStatus.UNAVAILABLE
        assert result.car_decisions[0].outcome == "rejected"


def test_deal_only_terminal_is_an_alternative_and_unread_strict_deal_is_inconclusive():
    def pages(url):
        if url == DEAL_HREF:
            return {"text": DEAL.replace("Test Airport", "Test Airport T2"), "signIn": False}
        if url == DEAL_HREF + "2":
            return {"text": "Total", "signIn": False}
        return search_page(url, [(DEAL_HREF, CARD), (DEAL_HREF + "2", CARD)])

    result, _, _ = run(pages)
    assert result.status is PriceExecutionStatus.OBSERVED
    assert result.car_decisions[0].outcome == "alternative"
    assert result.car_decisions[1].inconclusive
    assert result.car_decisions[1].reasons == ("price", "row_unread")


def test_one_rejected_deal_and_one_unread_deal_do_not_prove_unavailability():
    def pages(url):
        if url == DEAL_HREF:
            return {"text": DEAL.replace("Snow Chains", "GPS"), "signIn": False}
        if url == DEAL_HREF + "2":
            return {"text": "Total", "signIn": False}
        return search_page(url, [(DEAL_HREF, CARD), (DEAL_HREF + "2", CARD)])

    result, _, _ = run(pages)
    assert result.status is PriceExecutionStatus.NO_VALID_OBSERVATION


def test_terminal_deal_with_conflicting_terms_is_never_verified():
    card = parse_car_card(DEAL_HREF, CARD, "EUR")
    assert card is not None
    for extra in ("Pay at pick-up", "Manual"):
        assert parse_deal_page(DEAL + "\n" + extra, card, "EUR") is None


def test_lost_authentication_or_bot_wall_discards_offers_and_preserves_diagnostics():
    for page, status in [
        ({"signIn": True}, PriceExecutionStatus.SIGNED_OUT),
        ({"title": "Human Verification"}, PriceExecutionStatus.BOT_WALL),
    ]:
        def pages(url):
            if url == DEAL_HREF:
                return {"text": DEAL, "signIn": False}
            if url == DEAL_HREF + "2":
                return page
            return search_page(url, [(DEAL_HREF, CARD), (DEAL_HREF + "2", CARD)])

        result, _, _ = run(pages)
        assert result.status is status and result.observation is None
        assert len(result.car_decisions) == 2


def test_booked_class_is_considered_even_after_twelve_cheaper_labels():
    cheap = [(DEAL_HREF + str(i), CARD.replace("Stelvio", f"Other {i}")) for i in range(12)]
    booked = CARD.replace("SUV", "Premium").replace("Stelvio 4x4", "Stelvio")
    cards = cheap + [(DEAL_HREF, booked.replace("€ 260", "€ 270"))]
    result, _, _ = run(lambda url: search_page(url, cards), Decider(answer="neither"))
    assert result.car_decisions[-1].class_verdict == "neither"
    assert result.car_decisions[-2].class_verdict == "class_limit"


def test_negative_cancellation_copy_is_not_positive_evidence():
    card = parse_car_card(DEAL_HREF, CARD, "EUR")
    assert card is not None
    text = DEAL.replace("Free cancellation up to 48 hours before pick-up",
                        "Free cancellation is not available")
    assert parse_deal_page(text, card, "EUR") is None


def replay_frames(frames):
    reads = []

    def pages(url):
        if url != DEAL_HREF:
            return search_page(url, [(DEAL_HREF, CARD)])
        reads.append(url)
        return frames[min(len(reads), len(frames)) - 1]

    result, visited, _ = run(pages)
    assert len(visited) == 2
    return result, len(reads)


def test_stale_or_clipped_deals_cannot_supply_a_quote():
    for frame, detail in [
        (None, "no_snapshot"),
        ({"url": "", "text": DEAL}, "deal_changed"),
        ({"url": DEAL_HREF + "stale", "text": DEAL}, "deal_changed"),
        ({"url": DEAL_HREF + "?variant=2", "text": DEAL}, "deal_changed"),
        ({"text": DEAL, "truncated": True}, "truncated"),
        ({"text": DEAL.replace("259.95", "1"), "truncated": True}, "truncated"),
        ({"text": DEAL.replace("Free cancellation", "Cancellation")}, "terms_unread"),
    ]:
        result, reads = replay_frames([frame])
        assert reads == 25
        assert result.status is PriceExecutionStatus.NO_VALID_OBSERVATION
        assert result.car_decisions[0].reasons[-1] == detail
        assert result.car_decisions[0].inconclusive


def test_confirmation_restarts_after_stale_changed_or_incomplete_sample():
    final = {"text": DEAL}
    for interrupted in [
        None, {"text": DEAL, "truncated": True}, {"text": "Total"},
        {"url": DEAL_HREF + "other", "text": DEAL},
        {"text": DEAL.replace("259.95", "1")},
        {"text": DEAL.replace("300.10", "299.00")},
        {"text": DEAL.replace("Snow Chains", "GPS")},
    ]:
        result, reads = replay_frames([final, interrupted, final, final])
        assert reads == 4 and result.status is PriceExecutionStatus.OBSERVED
        assert result.observation.offers[0].total.amount == Decimal("259.95")


def test_final_poll_requires_confirmation_and_late_auth_failure_wins():
    valid = {"text": DEAL}
    result, reads = replay_frames([None] * 24 + [valid])
    assert reads == 25 and result.status is PriceExecutionStatus.NO_VALID_OBSERVATION
    assert result.car_decisions[0].reasons == ("price", "unstable")
    for stop, status in [
        ({"signIn": True}, PriceExecutionStatus.SIGNED_OUT),
        ({"title": "Human Verification"}, PriceExecutionStatus.BOT_WALL),
    ]:
        result, reads = replay_frames([valid, stop, valid])
        assert reads == 2 and result.status is status and result.observation is None


def test_changing_early_price_must_not_hide_later_conflict():
    result, reads = replay_frames([{"text": DEAL}, {"text": DEAL + "\nTotal Approx. €1"}])
    assert reads == 25 and result.status is PriceExecutionStatus.NO_VALID_OBSERVATION
    assert result.car_decisions[0].reasons == ("price", "footer_conflict")
