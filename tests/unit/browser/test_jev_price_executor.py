from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest

from booksaver.application.browser_executor import ExecutionMeter
from booksaver.domain.browser_executor import (
    AllInEvidence,
    EvidenceCompleteness,
    ExecutionLimits,
    ObservationSource,
    PriceExecutionRequest,
    PriceExecutionResult,
    PriceExecutionStatus,
    RedactedProvenance,
    RefundabilityEvidence,
    SessionLeaseReference,
    TrustedPriceQuery,
    validate_price_observation,
)
from booksaver.domain.model_policy import UsdAmount
from booksaver.domain.price_comparison import CostCertainty
from booksaver.domain.value_objects import Occupancy, StayDates
from booksaver.infrastructure.browser.jev_page_snapshot import (
    RoomSnapshot,
    parse_offer_snapshot,
)
from booksaver.infrastructure.browser.jev_price_executor import (
    JevArmMeter,
    JevBudgetStop,
    LocalJevPriceRuntime,
    MeteredJevDecider,
    ground_rate,
    parse_money,
    rate_questions,
)
from booksaver.infrastructure.llm.typesafe_client import (
    ChoiceAnswer,
    SystemOneResult,
    TypeSafeError,
)

PROPERTY = "Hotel Test Downtown"
URL = (
    "https://www.booking.com/hotel/us/hotel-test.html?label=x&checkin=2026-11-24"
    "&checkout=2026-11-25&group_adults=2&group_children=0&no_rooms=1"
)
ROOM_LINES = (
    "Standard King Room", "Bed:", "1 king bed", "220 feet²", "Free Wifi",
    "Included:", "All taxes and charges.",
)
FLEXIBLE = (
    "Flexible", "Price for:", "Max. people: 2", "Free cancellation",
    "before November 22, 2026", "No prepayment needed", "$319", "per night", "$319",
    "Price $319", "1 night", "Reserve",
)
SAVER = (
    "Saver", "Price for:", "Max. people: 2", "Non-refundable", "Pay online", "$287",
    "per night", "$287", "Price $287", "Reserve",
)


def _request() -> PriceExecutionRequest:
    deadline = datetime.now(UTC) + timedelta(minutes=2)
    return PriceExecutionRequest(
        execution_id="jev-test-1",
        owner_user_id=1,
        booking_id="booking-1",
        query=TrustedPriceQuery(
            property_name=PROPERTY,
            property_reference="https://www.booking.com/hotel/us/hotel-test.en-us.html",
            stay_dates=StayDates(date(2026, 11, 24), date(2026, 11, 25)),
            occupancy=Occupancy(adults=2),
            currency="USD",
        ),
        session_lease=SessionLeaseReference(
            lease_id="lease-1",
            owner_user_id=1,
            subject_id="booking-1",
            execution_id="jev-test-1",
            expires_at=deadline,
        ),
        limits=ExecutionLimits(deadline=deadline, max_computer_use_actions=0),
    )


def _choice(options: Mapping[str, object], chosen: str) -> ChoiceAnswer:
    probabilities = {key: (1.0 if key == chosen else 0.0) for key in options}
    return ChoiceAnswer(chosen, 1.0, probabilities)


def _option(options: Mapping[str, object], predicate: Any) -> str:
    return next(key for key, value in options.items() if predicate(str(value)))


def _terms(questions: Mapping[str, Mapping[str, object]], **chosen: str) -> dict[str, ChoiceAnswer]:
    """Answers to the tax-line and meal questions; by default nothing is named."""
    picks = {"taxes_line": "none", "meal": "none", "meal_line": "none", **chosen}
    return {key: _choice(questions[key]["criteria"], value)  # type: ignore[arg-type]
            for key, value in picks.items()}


class ScriptedJev:
    """Answer like a sensible Jev would, from the offered options only."""

    def __init__(
        self,
        *,
        taxes: str = "included",
        fail_on: str | None = None,
        room_name: str = "l0",
        availability: tuple[str, float] = ("unavailable", 1.0),
        room_compare: tuple[str, float] = ("neither", 1.0),
    ) -> None:
        self.room_compare = room_compare
        self.taxes = taxes
        self.fail_on = fail_on
        self.room_name = room_name
        self.availability = availability
        self.states: list[object] = []

    async def ask(
        self, state: object, questions: Mapping[str, Mapping[str, object]]
    ) -> SystemOneResult:
        self.states.append(state)
        if self.fail_on in questions:
            raise TypeSafeError("unavailable")
        answers: dict[str, ChoiceAnswer] = {}
        for question_id, question in questions.items():
            options: Mapping[str, object] = question["criteria"]  # type: ignore[assignment]
            if question_id == "property":
                chosen = _option(options, lambda v: v == PROPERTY)
            elif question_id == "room_name":
                chosen = self.room_name
            elif question_id == "availability":
                chosen, confidence = self.availability
                answers[question_id] = ChoiceAnswer(chosen, confidence, {chosen: confidence})
                continue
            elif question_id == "total":
                chosen = _option(options, lambda v: v.startswith("Price $"))
            elif question_id == "refund":
                lines = state["rate_option_lines"]  # type: ignore[index]
                chosen = (
                    "free_cancellation" if "Free cancellation" in lines else "non_refundable"
                )
            elif question_id == "refund_line":
                chosen = _option(
                    options, lambda v: "cancellation" in v.lower() or "refundable" in v.lower()
                )
            elif question_id == "taxes":
                chosen = self.taxes
            elif question_id == "taxes_line":
                chosen = (
                    _option(options, lambda v: "taxes" in v.lower())
                    if self.taxes == "included" else "none"
                )
            elif question_id == "meal":
                lines = state["rate_option_lines"]  # type: ignore[index]
                chosen = (
                    "breakfast" if any("breakfast included" in line.lower() for line in lines)
                    else "none"
                )
            elif question_id == "meal_line":
                chosen = next(
                    (key for key, value in options.items()
                     if "breakfast included" in str(value).lower()),
                    "none",
                )
            elif question_id[:1] == "r" and question_id[1:].isdigit():
                chosen, confidence = self.room_compare
                answers[question_id] = ChoiceAnswer(chosen, confidence, {chosen: confidence})
                continue
            else:  # pragma: no cover - unexpected question
                raise AssertionError(question_id)
            answers[question_id] = _choice(options, chosen)
        return SystemOneResult(model="jev-1.13.0", answers=answers, input_tokens=300,
                               output_tokens=5)


def _snapshot(room_lines: tuple[str, ...] = ROOM_LINES) -> Any:
    return parse_offer_snapshot(
        {
            "url": URL,
            "title": f"{PROPERTY}, West Lafayette – Updated 2026 Prices",
            "headings": ["Booking.com", PROPERTY, "Reviews", "Standard King Room"],
            "viewport_text": "",
            "rooms": [{"lines": list(room_lines), "rates": [list(SAVER), list(FLEXIBLE)]}],
        }
    )


def _extract(jev: ScriptedJev, snapshot: Any = None) -> Any:
    runtime = LocalJevPriceRuntime()
    return asyncio.run(runtime._extract(_request(), snapshot or _snapshot(), jev))


def test_parse_money_is_exact_and_fails_closed_on_ambiguity() -> None:
    assert parse_money("Price $1,319.50", "USD") == parse_money("US$1,319.50", "USD")
    assert parse_money("€ 94", "EUR").amount == Decimal("94")  # type: ignore[union-attr]
    assert parse_money("CA$410", "CAD").currency == "CAD"  # type: ignore[union-attr]
    assert parse_money("$410", "CAD") is None  # bare dollar is USD-only
    assert parse_money("$287 $319", "USD") is None
    assert parse_money("Max. people: 2", "USD") is None


def test_extraction_returns_validated_whole_stay_offers() -> None:
    observation = _extract(ScriptedJev())

    facts = observation.facts
    assert facts.property_name == PROPERTY
    assert facts.property_reference == "https://www.booking.com/hotel/us/hotel-test.html"
    assert (facts.check_in, facts.check_out) == (date(2026, 11, 24), date(2026, 11, 25))
    assert facts.occupancy == Occupancy(adults=2) and facts.currency == "USD"
    assert facts.completeness is EvidenceCompleteness.COMPLETE
    saver, flexible = observation.offers
    assert flexible.total.amount == Decimal("319")
    assert flexible.refundability is RefundabilityEvidence.EXPLICIT_REFUNDABLE
    assert flexible.refundability_text == "Free cancellation before November 22, 2026"
    assert flexible.all_in is AllInEvidence.EXPLICIT
    assert saver.refundability is RefundabilityEvidence.EXPLICIT_NONREFUNDABLE

    request = _request()
    result = PriceExecutionResult(
        PriceExecutionStatus.OBSERVED,
        query_facts=facts,
        offers=observation.offers,
        provenance=RedactedProvenance(
            source=ObservationSource.JEV_PRICE_SUBMISSION,
            action_count=1,
            evidence_item_count=observation.evidence_item_count,
        ),
    )
    validation = validate_price_observation(request, result)
    assert validation.accepted
    assert [offer.total.amount for offer in validation.accepted_offers] == [Decimal("319")]


def test_taxes_excluded_text_keeps_offers_out_of_all_in_comparison() -> None:
    excluded_room = (*ROOM_LINES[:5], "Not included:", "12 % TAX.")
    observation = _extract(ScriptedJev(taxes="included"), _snapshot(excluded_room))
    # Jev claimed "included" but named no line saying so: conflicting, never explicit.
    assert {offer.all_in for offer in observation.offers} == {AllInEvidence.CONFLICTING}
    observation = _extract(ScriptedJev(taxes="excluded"), _snapshot(excluded_room))
    assert {offer.all_in for offer in observation.offers} == {AllInEvidence.UNKNOWN}


def _taxed(
    exclusion: tuple[str, ...], *, nights: int = 1, occupancy: Occupancy | None = None,
    taxes: str = "excluded", confidence: float = 1.0, named: bool = True, currency: str = "EUR",
    before: tuple[str, ...] = (), after: tuple[str, ...] = (),
) -> Any:
    # A live card layout seen on 2026-12-25: the taxes left out are listed on the room card.
    rate = ("Flexible", "Free cancellation", "Price € 100", "Reserve", *after)
    room = RoomSnapshot(("Standard Twin Room", *before, "Free Wifi", *exclusion), (rate,))
    _state, questions, prices = rate_questions("Standard Twin Room", room, rate, nights=nights)
    options = questions["taxes_line"]["criteria"]
    line = _option(options, lambda v: v == "Not included:" or "%" in v) if named else "none"
    answers = {
        "total": _choice(questions["total"]["criteria"],  # type: ignore[arg-type]
                         _option(prices, lambda v: v.startswith("Price"))),
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "l1"),  # type: ignore[arg-type]
        **_terms(questions, taxes_line=line),
        "taxes": replace(_choice(questions["taxes"]["criteria"], taxes),  # type: ignore[arg-type]
                         confidence=confidence),
    }
    return ground_rate(
        SystemOneResult("jev-1.13.0", answers, 10, 0), room, rate, prices,
        expected_currency=currency, nights=nights, occupancy=occupancy or Occupancy(adults=2),
    )


@pytest.mark.parametrize(
    ("exclusion", "nights", "adults", "expected"),
    [
        (("Not included:", "12 % VAT."), 10, 2, "112.00"),
        (("Not included: 12 % VAT.",), 1, 2, "112.00"),
        (("Not included:", "12 % VAT, € 2 City tax per person per night."), 1, 2, "116.00"),
        (("Not included:", "12 % VAT, € 2 City tax per person per night."), 3, 1, "118.00"),
        (("Not included:", "€ 3.50 City tax per night."), 2, 2, "107.00"),
        (("Not included:", "9.5 % TAX, € 30 Resort fee per stay."), 4, 2, "139.50"),
        (("10% Genius discount applied to the price before taxes and charges",
          "Not included:", "12 % VAT."), 1, 2, "112.00"),
    ],
)
def test_stated_excluded_taxes_are_added_exactly(
    exclusion: tuple[str, ...], nights: int, adults: int, expected: str,
) -> None:
    evidence = _taxed(exclusion, nights=nights, occupancy=Occupancy(adults=adults))
    assert evidence.all_in == "explicit"
    assert evidence.total.amount == Decimal(expected)


@pytest.mark.parametrize(
    "exclusion",
    [
        ("Not included:", "12 % VAT"),  # No full stop: the list may be cut off.
        ("Not included:", "12 % VAT, 5 % Service charge."),  # May compound.
        ("Not included:", "12 % VAT, City tax."),
        ("Not included:", "12 % VAT, $ 2 City tax per person per night."),
        ("Not included:", "12 % VAT, US$2 City tax per person per night."),
        ("Not included:", "12 % VAT, € 2 City tax per person."),
        ("Not included:", "12 % VAT, € 2 City tax per person per night, for adults only."),
        ("Not included:", "12 % VAT.", "Not included:", "9 % VAT."),
        ("Not included:", "12 % VAT.", "€ 2 City tax per person per night."),
        ("Not included: 12 % VAT.", "Local", "Extra charges may apply"),
        ("Not included:", "12 % VAT.", "5 % Heritage contribution."),
        ("Not included:", "12 % VAT (may apply)."),
        ("Not included:", "12 % VAT on the service charge."),
        ("Not included:", "12 % Service charge."),
        ("Not included:", "€ 2 City tax (may apply) per night."),
        ("Not included:", "€ 30 Optional parking per stay."),
    ],
)
def test_an_uncertain_tax_statement_stays_unverified(exclusion: tuple[str, ...]) -> None:
    evidence = _taxed(exclusion)
    assert evidence.all_in == "unknown"
    assert evidence.total.amount == Decimal("100")


def test_the_whole_observed_card_must_be_free_of_other_charges() -> None:
    vat, city = ("Not included:", "12 % VAT."), "€ 2 City tax per person per night."
    filler = tuple(f"Amenity {index}" for index in range(24))
    assert _taxed(vat, before=filler, after=filler).all_in == "explicit"
    # Beyond the excerpt Jev is shown, at either end.
    assert _taxed(vat, before=(city, *filler)).all_in == "unknown"
    assert _taxed(vat, before=filler, after=(*filler, city)).all_in == "unknown"
    # At a snapshot limit, more text may have been cut off.
    assert _taxed(vat, after=(*filler, "One", "Two")).all_in == "unknown"
    assert _taxed(vat, before=(*filler, "One", "Two")).all_in == "unknown"
    assert _taxed(vat, after=("x" * 200,)).all_in == "unknown"


def test_taxes_are_added_only_for_one_room_known_guests_and_a_sure_named_answer() -> None:
    city = ("Not included:", "12 % VAT, € 2 City tax per person per night.")
    assert _taxed(city, occupancy=Occupancy(adults=2, children=1)).all_in == "unknown"
    assert _taxed(city, occupancy=Occupancy(adults=2, rooms=2)).all_in == "unknown"
    assert _taxed(city, confidence=0.7).all_in == "unknown"
    assert _taxed(city, named=False).all_in == "unknown"
    assert _taxed(city, taxes="not_stated").all_in == "unknown"


def test_per_night_choice_and_unsupported_refund_claim_are_not_grounded() -> None:
    room = RoomSnapshot(ROOM_LINES, (FLEXIBLE,))
    _state, questions, prices = rate_questions("Standard King Room", room, FLEXIBLE, nights=1)
    per_night = _option(prices, lambda v: v.startswith("$319") and "followed by: per night" in v)
    answers = {
        "total": _choice(questions["total"]["criteria"], per_night),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        # Jev names no line stating a cancellation policy.
        "refund_line": _choice(questions["refund_line"]["criteria"], "none"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "included"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    result = SystemOneResult("jev-1.13.0", answers, 10, 0)
    evidence = ground_rate(result, room, FLEXIBLE, prices, expected_currency="USD", nights=1)
    assert evidence.total is None and not evidence.complete
    assert evidence.refundability == "conflicting"


def test_stated_nights_must_match_the_requested_stay() -> None:
    room = RoomSnapshot(ROOM_LINES, (FLEXIBLE,))
    _state, questions, prices = rate_questions("Standard King Room", room, FLEXIBLE, nights=1)
    total = _option(prices, lambda v: v.startswith("Price $"))
    answers = {
        "total": _choice(questions["total"]["criteria"], total),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], "not_stated"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "none"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "not_stated"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    result = SystemOneResult("jev-1.13.0", answers, 10, 0)
    evidence = ground_rate(result, room, FLEXIBLE, prices, expected_currency="USD", nights=3)
    # The card says "1 night" and its "Price" equals its own nightly amount: for a 3-night
    # stay that is a nightly figure, so nothing is priced.
    assert evidence.total is None and not evidence.complete
    assert evidence.total_reason == "per_night"


def test_missing_url_stay_facts_mark_the_query_incomplete() -> None:
    snapshot = parse_offer_snapshot(
        {
            "url": "https://www.booking.com/hotel/us/hotel-test.html",
            "title": PROPERTY,
            "headings": [PROPERTY],
            "rooms": [{"lines": list(ROOM_LINES), "rates": [list(FLEXIBLE)]}],
        }
    )
    observation = _extract(ScriptedJev(), snapshot)
    assert observation.facts.completeness is EvidenceCompleteness.INCOMPLETE


def test_page_state_is_bounded_and_carries_no_session_material() -> None:
    jev = ScriptedJev()
    _extract(jev)
    serialized = repr(jev.states)
    assert "cookie" not in serialized.casefold() and "lease" not in serialized.casefold()
    assert len(jev.states) == 1 + 1 + 2  # property, room name, one call per rate


def test_provider_failure_propagates() -> None:
    with pytest.raises(TypeSafeError):
        _extract(ScriptedJev(fail_on="room_name"))


def test_meter_charges_exact_usage_and_conservative_unresolved_attempts() -> None:
    meter = JevArmMeter(max_calls=2, max_cost_nano_usd=10**9)
    limits = ExecutionLimits(
        deadline=datetime.now(UTC) + timedelta(minutes=1), max_job_cost=UsdAmount(1_000)
    )
    execution = ExecutionMeter(limits)

    class Client:
        def __init__(self) -> None:
            self.calls = 0

        def system_one(self, *_args: Any, **_kwargs: Any) -> SystemOneResult:
            self.calls += 1
            if self.calls == 1:
                return SystemOneResult("jev-1.13.0", {}, 1_000, 3, unresolved_attempts=1,
                                       estimated_input_tokens=500)
            raise TypeSafeError("unavailable", unresolved_attempts=1, estimated_input_tokens=200)

    decider = MeteredJevDecider(Client(), meter, execution, deadline=10**12)  # type: ignore[arg-type]
    asyncio.run(decider.ask("s", {}))
    with pytest.raises(TypeSafeError):
        asyncio.run(decider.ask("s", {}))
    with pytest.raises(JevBudgetStop):
        asyncio.run(decider.ask("s", {}))

    usage = meter.snapshot()
    assert usage.calls == 2 and usage.input_tokens == 1_000
    assert usage.cost_nano_usd == (1_000 + 500 + 200) * 42
    assert usage.certainty is CostCertainty.CONSERVATIVE
    snapshot = execution.snapshot()
    assert snapshot.model_calls == 2 and snapshot.cost.micro_usd == 63 + 9


def test_requests_cut_off_by_the_deadline_are_charged_conservatively() -> None:
    meter = JevArmMeter(max_calls=5, max_cost_nano_usd=10**9)
    meter.admit()
    meter.record(SystemOneResult("jev-1.13.0", {}, 6_000, 0))
    meter.admit()  # still in flight when the arm times out
    meter.abandon_in_flight()
    usage = meter.snapshot()
    assert usage.cost_nano_usd == (6_000 + 6_000) * 42
    assert usage.certainty is CostCertainty.CONSERVATIVE


@pytest.mark.parametrize(
    "text",
    ["€ 1.234", "1.234 €", "₹1,23,456", "€ 450,50", "$287.5"],
)
def test_non_us_number_grouping_fails_closed(text: str) -> None:
    assert parse_money(text, "EUR" if "€" in text else "INR" if "₹" in text else "USD") is None


def _grounded(rate: tuple[str, ...], *, total_line: str, refund: str, refund_line: str) -> Any:
    room = RoomSnapshot(ROOM_LINES, (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=1)
    total = _option(prices, lambda v: v.startswith(total_line))
    line = _option(
        questions["refund_line"]["criteria"],  # type: ignore[arg-type]
        lambda v: v == refund_line,
    )
    answers = {
        "total": _choice(questions["total"]["criteria"], total),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], refund),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], line),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "included"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    result = SystemOneResult("jev-1.13.0", answers, 10, 0)
    return ground_rate(result, room, rate, prices, expected_currency="USD", nights=1)


@pytest.mark.parametrize("line", ["+$45 taxes and charges", "Deposit: $100", "From $99"])
def test_component_or_teaser_amounts_are_never_a_total(line: str) -> None:
    rate = ("Flexible", "Free cancellation", line, "Price $319")
    evidence = _grounded(rate, total_line=line, refund="free_cancellation",
                         refund_line="Free cancellation")
    assert evidence.total is None and not evidence.complete


@pytest.mark.parametrize("policy", ["Partially refundable", "No free cancellation"])
def test_jev_classes_partial_refund_terms_by_their_named_line(policy: str) -> None:
    rate = ("Flexible", policy, "Price $319")
    evidence = _grounded(rate, total_line="Price $319", refund="non_refundable",
                         refund_line=policy)
    assert evidence.refundability == "explicit_nonrefundable"
    assert evidence.refundability_text == policy


def test_an_unsure_refund_or_tax_answer_never_counts() -> None:
    room = RoomSnapshot(ROOM_LINES, (FLEXIBLE,))
    _state, questions, prices = rate_questions("Standard King Room", room, FLEXIBLE, nights=1)

    def unsure(question: str, chosen: str) -> ChoiceAnswer:
        return ChoiceAnswer(chosen, 0.6, {chosen: 0.6})

    answers = {
        "total": _choice(questions["total"]["criteria"],  # type: ignore[arg-type]
                         _option(prices, lambda v: v.startswith("Price $"))),
        "refund": unsure("refund", "free_cancellation"),
        "refund_line": _choice(questions["refund_line"]["criteria"], "l3"),  # type: ignore[arg-type]
        "taxes": unsure("taxes", "included"),
        **_terms(questions, taxes_line="t6"),
    }
    evidence = ground_rate(SystemOneResult("jev-1.13.0", answers, 10, 0), room, FLEXIBLE,
                           prices, expected_currency="USD", nights=1)
    assert (evidence.refundability, evidence.all_in) == ("conflicting", "conflicting")
    answers["refund"] = _choice(questions["refund"]["criteria"], "free_cancellation")  # type: ignore[arg-type]
    answers["taxes"] = _choice(questions["taxes"]["criteria"], "included")  # type: ignore[arg-type]
    evidence = ground_rate(SystemOneResult("jev-1.13.0", answers, 10, 0), room, FLEXIBLE,
                           prices, expected_currency="USD", nights=1)
    assert (evidence.refundability, evidence.all_in) == ("explicit_refundable", "explicit")


def test_total_question_states_the_stay_length_and_booking_label() -> None:
    room = RoomSnapshot(ROOM_LINES, (FLEXIBLE,))
    state, questions, _prices = rate_questions("Standard King Room", room, FLEXIBLE, nights=1)
    instructions = questions["total"]["instructions"]
    assert state["stay_nights"] == 1
    assert "stay of 1 night." in instructions["question"]  # type: ignore[index]
    assert "Price $X" in instructions["hint"]  # type: ignore[index]
    _state, plural, _prices = rate_questions("Standard King Room", room, FLEXIBLE, nights=3)
    assert "stay of 3 nights." in plural["total"]["instructions"]["question"]  # type: ignore[index]


# --- diagnostics: a failed run must explain itself without storing page content ------------


class _NavJev:
    """Scripted navigation decisions; records the offered operations."""

    def __init__(self, *operations: str) -> None:
        self.operations = list(operations)
        self.asked = 0

    async def ask(
        self, _state: object, questions: Mapping[str, Mapping[str, object]]
    ) -> SystemOneResult:
        self.asked += 1
        options: Mapping[str, object] = questions["operation"]["criteria"]  # type: ignore[assignment]
        chosen = self.operations.pop(0) if self.operations else "WAIT"
        return SystemOneResult(
            "jev-1.13.0", {"operation": _choice(options, chosen)}, 600, 0
        )


class _NavSession:
    agent_focus_target_id = "target-1"

    def __init__(self) -> None:
        self.event_bus = self
        self.scrolls = 0

    def get_page_targets(self) -> list[object]:
        return [object()]

    async def get_current_page_url(self) -> str:
        return URL

    async def get_browser_state_summary(self, **_kwargs: Any) -> Any:
        raise RuntimeError("no interactive state in this fixture")

    def dispatch(self, _event: object) -> Any:
        self.scrolls += 1

        class Done:
            def __await__(self) -> Any:
                return iter(())

            async def event_result(self, **_kwargs: Any) -> None:
                return None

        return Done()


OOPS_TEXT = "Oops! Something went wrong on our side. Reference 8F2K-PRIVATE-TOKEN"


def _oops_snapshot() -> Any:
    return parse_offer_snapshot(
        {
            "url": URL + "&chal_t=1790524727227",
            "title": "Booking.com",
            "headings": ["Oops!"],
            "viewport_text": OOPS_TEXT,
            "rooms": [],
        }
    )


def _navigate(runtime: LocalJevPriceRuntime, jev: _NavJev, snapshot: Any) -> Any:
    async def no_wait(_session: Any, *, seconds: float = 0.0) -> Any:
        return snapshot

    runtime._await_offers = no_wait  # type: ignore[method-assign]
    meter = ExecutionMeter(_request().limits)
    return asyncio.run(
        runtime._navigate_until_offers(
            _request(), _NavSession(), {"width": 412, "height": 915}, jev, meter
        )
    )


def test_page_signature_reports_categories_never_content() -> None:
    from booksaver.infrastructure.browser.jev_price_executor import page_signature

    assert page_signature(None, PROPERTY) == "nosnap"
    assert page_signature(_snapshot(), PROPERTY) == "property r1 h4 t0 name"
    signature = page_signature(_oops_snapshot(), PROPERTY)
    assert signature == f"property r0 h1 t{len(OOPS_TEXT)} oops+chal"
    assert "PRIVATE" not in signature and "wrong" not in signature


def test_exhausted_navigation_explains_what_it_saw_and_chose() -> None:
    runtime = LocalJevPriceRuntime()
    jev = _NavJev("WAIT", "SCROLL_DOWN", "WAIT", "WAIT", "SCROLL_DOWN", "WAIT")
    status = _navigate(runtime, jev, _oops_snapshot())

    assert status is PriceExecutionStatus.NO_VALID_OBSERVATION and jev.asked == 6
    diagnostic = runtime.diagnostic
    page = f"property r0 h1 t{len(OOPS_TEXT)} oops+chal"
    assert f"nav=[{page} c0>WAIT@1.00 | {page} c0>SCROLL@1.00 | " in diagnostic
    assert diagnostic.count(">WAIT@") == 4 and diagnostic.count(">SCROLL@") == 2
    assert f"end=no_rooms_after_6_decisions({page})" in diagnostic
    assert "ready=0s" in diagnostic
    # Categories and counts only: no page text, URL, or property name.
    for private in ("PRIVATE", "Something went wrong", "booking.com", PROPERTY, "chal_t="):
        assert private not in diagnostic
    assert len(diagnostic) <= 400


def test_jev_declaring_itself_blocked_is_recorded_as_such() -> None:
    runtime = LocalJevPriceRuntime()
    status = _navigate(runtime, _NavJev("WAIT", "BLOCKED"), None)
    assert status is PriceExecutionStatus.NO_VALID_OBSERVATION
    assert "nav=[nosnap c0>WAIT@1.00 | nosnap c0>BLOCKED@1.00] end=jev_blocked" in (
        runtime.diagnostic
    )


def test_rooms_already_present_needs_no_navigation_decision() -> None:
    runtime = LocalJevPriceRuntime()
    jev = _NavJev()
    snapshot = _navigate(runtime, jev, _snapshot())
    assert snapshot.rooms and jev.asked == 0
    assert "end=rooms_found" in runtime.diagnostic and "nav=[" not in runtime.diagnostic


def test_extraction_records_how_far_each_offer_got() -> None:
    runtime = LocalJevPriceRuntime()
    asyncio.run(runtime._extract(_request(), _snapshot(), ScriptedJev()))
    assert (
        "rooms=1 rates=2 named=1 asked=2 priced=2 refundable=1 all_in=2 complete=2 "
        "property=y stay_facts=y"
    ) in runtime.diagnostic


class _DiagnosedRuntime:
    diagnostic = "entry=property stage=navigation end=no_rooms_after_6_decisions(other r0 h0 t0)"
    failure_stage = "jev_navigation"

    def __init__(self, *, hang: bool = False) -> None:
        self.hang = hang
        self.closed = False

    def restore_session(self, _data: bytes) -> None:
        return None

    async def execute(self, _request: Any, *, decider: Any, meter: Any) -> Any:
        from booksaver.infrastructure.browser.jev_price_executor import JevPriceRuntimeResult

        if self.hang:
            await asyncio.sleep(30)
        return JevPriceRuntimeResult(PriceExecutionStatus.NO_VALID_OBSERVATION)

    async def close(self) -> None:
        self.closed = True


def _facade_run(runtime: _DiagnosedRuntime, *, timeout_seconds: int) -> Any:
    from booksaver.application.async_runner import AsyncLoopRunner
    from booksaver.application.browser_executor import InMemorySessionLeaseBroker
    from booksaver.infrastructure.browser.jev_price_executor import JevPriceBrowserExecutor

    broker = InMemorySessionLeaseBroker()
    lease = broker.issue(
        owner_user_id=1, execution_id="jev-test-1", session_material=b"[]", subject_id="booking-1"
    )
    base = _request()
    request = PriceExecutionRequest(
        execution_id=base.execution_id,
        owner_user_id=base.owner_user_id,
        booking_id=base.booking_id,
        query=base.query,
        session_lease=lease,
        limits=ExecutionLimits(
            deadline=datetime.now(UTC) + timedelta(seconds=60),
            max_computer_use_actions=0,
            timeout_seconds=timeout_seconds,
        ),
    )
    with AsyncLoopRunner() as runner:
        executor = JevPriceBrowserExecutor(
            client=object(),  # type: ignore[arg-type]
            lease_broker=broker,
            runner=runner,
            max_calls=10,
            max_cost_nano_usd=10**9,
            runtime_factory=lambda: runtime,  # type: ignore[arg-type,return-value]
        )
        return executor, executor.execute(request)


def test_unobserved_run_keeps_and_logs_its_diagnostic(caplog: pytest.LogCaptureFixture) -> None:
    runtime = _DiagnosedRuntime()
    with caplog.at_level("WARNING"):
        executor, result = _facade_run(runtime, timeout_seconds=20)
    assert result.status is PriceExecutionStatus.NO_VALID_OBSERVATION and runtime.closed
    assert executor.last_diagnostic == runtime.diagnostic
    [record] = [r for r in caplog.records if "Jev price not observed" in r.getMessage()]
    assert "status=no_valid_observation" in record.getMessage()
    assert "end=no_rooms_after_6_decisions" in record.getMessage()


def test_timed_out_run_still_reports_where_it_was(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level("WARNING"):
        executor, result = _facade_run(_DiagnosedRuntime(hang=True), timeout_seconds=1)
    assert result.status is PriceExecutionStatus.TIMEOUT
    assert "stage=navigation" in executor.last_diagnostic
    assert any("status=timeout" in r.getMessage() for r in caplog.records)


# --- discounted rate cards (live finding 2026-10-06: a member-discounted room was never priced) --

_DISCOUNT_HEAD = ("Flexible", "Free cancellation", "before October 30, 2026")
_DISCOUNT_LAYOUTS = {
    # layout: (nights, price lines, marker of the option Jev chose, expected total, reason)
    "separate_labelled_amounts": (
        1,
        ("€ 94", "per night", "Original price € 104", "Current price € 94", "1 night"),
        "Current price € 94",
        "94",
        "ok",
    ),
    "labels_then_amount": (
        1,
        ("€ 94", "per night", "Original price", "Current price", "€ 94", "1 night"),
        "preceded by: Current price",
        "94",
        "ok",
    ),
    "one_combined_line": (
        1,
        ("€ 94", "per night", "Original price € 104. Current price € 94.", "1 night"),
        "Original price € 104. Current price € 94.",
        "94",
        "ok",
    ),
    "original_not_struck_out": (
        1,
        ("€ 94", "per night", "Original price", "€ 104", "Current price", "€ 94", "1 night"),
        "preceded by: Current price",
        "94",
        "ok",
    ),
    "jev_picks_the_original": (
        1,
        ("€ 94", "per night", "Original price", "€ 104", "Current price", "€ 94", "1 night"),
        "preceded by: Original price",
        None,
        "original",
    ),
    "two_bare_amounts_no_labels": (
        1,
        ("10% off", "€ 94", "per night", "€ 104", "€ 94", "1 night"),
        "€ 94 (followed by: 1 night",
        None,
        "ambiguous",
    ),
    "two_nights_current_total": (
        2,
        ("€ 94", "per night", "Original price € 208", "Current price € 188", "2 nights"),
        "Current price € 188",
        "188",
        "ok",
    ),
    "single_bare_amount_is_fine": (
        1,
        ("€ 94", "per night", "€ 94", "1 night"),
        "followed by: 1 night",
        "94",
        "ok",
    ),
}


@pytest.mark.parametrize("layout", sorted(_DISCOUNT_LAYOUTS))
def test_discounted_rate_cards_ground_only_the_current_price(layout: str) -> None:
    nights, price_lines, chosen_marker, expected, reason = _DISCOUNT_LAYOUTS[layout]
    rate = (*_DISCOUNT_HEAD, *price_lines, "Reserve")
    room = RoomSnapshot(ROOM_LINES, (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=nights)
    total = _option(prices, lambda v: chosen_marker in v)
    answers = {
        "total": _choice(questions["total"]["criteria"], total),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "l1"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "included"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    evidence = ground_rate(
        SystemOneResult("jev-1.13.0", answers, 10, 0),
        room,
        rate,
        prices,
        expected_currency="EUR",
        nights=nights,
    )
    assert (str(evidence.total.amount) if evidence.total else None) == expected
    assert evidence.total_reason == reason
    assert evidence.complete is (expected is not None)


def test_extraction_diagnostic_counts_why_rates_went_unpriced() -> None:
    ambiguous = (*_DISCOUNT_HEAD, "€ 94", "per night", "€ 104", "€ 94", "Reserve")
    snapshot = parse_offer_snapshot(
        {
            "url": URL,
            "title": PROPERTY,
            "headings": [PROPERTY],
            "rooms": [{"lines": list(ROOM_LINES), "rates": [list(FLEXIBLE), list(ambiguous)]}],
        }
    )

    class PicksBareAmount(ScriptedJev):
        """Like the live model: on a card without a 'Price' line it guesses a bare amount."""

        async def ask(self, state: object, questions: Any) -> SystemOneResult:
            total = questions.get("total")
            if total is None or any(
                str(value).startswith("Price") for value in total["criteria"].values()
            ):
                return await super().ask(state, questions)
            chosen = {
                "total": _option(total["criteria"], lambda v: "followed by: Reserve" in v),
                "refund": "free_cancellation",
                "refund_line": "l1",
                "taxes": "included",
                "taxes_line": "none",
                "meal": "none",
                "meal_line": "none",
            }
            answers = {
                question_id: _choice(question["criteria"], chosen[question_id])
                for question_id, question in questions.items()
            }
            return SystemOneResult("jev-1.13.0", answers, 300, 5)

    runtime = LocalJevPriceRuntime()
    observation = asyncio.run(runtime._extract(_request(), snapshot, PicksBareAmount()))
    assert [str(offer.total.amount) for offer in observation.offers] == ["319"]
    assert "asked=2 priced=1 unpriced=ambiguous:1 " in runtime.diagnostic


# --- session refresh belongs to the authoritative method only (ADR-055, ADR-056) ------------


class _RefreshingRuntime:
    diagnostic = "entry=property stage=done"
    failure_stage = "jev_extraction"

    def __init__(self, refreshed: bytes | None) -> None:
        self.refreshed = refreshed

    def restore_session(self, _data: bytes) -> None:
        return None

    async def execute(self, _request: Any, *, decider: Any, meter: Any) -> Any:
        from booksaver.infrastructure.browser.jev_price_executor import JevPriceRuntimeResult

        observation = await LocalJevPriceRuntime()._extract(_request, _snapshot(), ScriptedJev())
        return JevPriceRuntimeResult(
            PriceExecutionStatus.OBSERVED, observation=observation, refreshed_session=self.refreshed
        )

    async def close(self) -> None:
        return None


@pytest.mark.parametrize("refreshed", [b'[{"name":"bkng"}]', None])
def test_only_a_runtime_that_kept_a_verified_session_marks_it_refreshable(
    refreshed: bytes | None,
) -> None:
    from booksaver.application.async_runner import AsyncLoopRunner
    from booksaver.application.browser_executor import InMemorySessionLeaseBroker
    from booksaver.infrastructure.browser.jev_price_executor import JevPriceBrowserExecutor

    broker = InMemorySessionLeaseBroker()
    lease = broker.issue(
        owner_user_id=1, execution_id="jev-test-1", session_material=b"[]", subject_id="booking-1"
    )
    base = _request()
    request = PriceExecutionRequest(
        execution_id=base.execution_id,
        owner_user_id=base.owner_user_id,
        booking_id=base.booking_id,
        query=base.query,
        session_lease=lease,
        limits=base.limits,
    )
    with AsyncLoopRunner() as runner:
        result = JevPriceBrowserExecutor(
            client=object(),  # type: ignore[arg-type]
            lease_broker=broker,
            runner=runner,
            max_calls=10,
            max_cost_nano_usd=10**9,
            runtime_factory=lambda: _RefreshingRuntime(refreshed),  # type: ignore[arg-type,return-value]
        ).execute(request)
    assert result.status is PriceExecutionStatus.OBSERVED
    assert result.refreshed_session_eligible is (refreshed is not None)
    broker.close(lease)
    assert broker.take_verified_refresh(lease) == refreshed


def test_candidate_runtime_discards_the_verified_session_and_primary_keeps_it() -> None:
    candidate = LocalJevPriceRuntime()
    primary = LocalJevPriceRuntime(allow_session_refresh=True)
    assert candidate._allow_session_refresh is False
    assert primary._allow_session_refresh is True


# --- Booking.com's transient error page (live diagnostics 2026-10-09: six useless WAITs) -----


class _ReloadSession(_NavSession):
    def __init__(self) -> None:
        super().__init__()
        self.navigations: list[str] = []

    async def navigate_to(self, url: str, new_tab: bool = False) -> None:
        self.navigations.append(url)


def _navigate_with_reload(snapshots: list[Any], jev: _NavJev, monkeypatch: Any) -> Any:
    import booksaver.infrastructure.browser.jev_price_executor as module

    monkeypatch.setattr(module, "_ERROR_RELOAD_PAUSE_SECONDS", 0.0)
    runtime = LocalJevPriceRuntime()
    served = iter(snapshots)

    async def next_page(_session: Any, *, seconds: float = 0.0) -> Any:
        return next(served)

    runtime._await_offers = next_page  # type: ignore[method-assign]
    session = _ReloadSession()
    meter = ExecutionMeter(_request().limits)
    outcome = asyncio.run(
        runtime._navigate_until_offers(
            _request(),
            session,
            {"width": 412, "height": 915},
            jev,
            meter,
            entry_url="https://www.booking.com/hotel/us/hotel-test.html?checkin=2026-11-24",
        )
    )
    return runtime, session, meter, outcome


def test_error_page_is_reloaded_before_jev_is_asked_anything(monkeypatch: Any) -> None:
    jev = _NavJev()
    runtime, session, meter, outcome = _navigate_with_reload(
        [_oops_snapshot(), _oops_snapshot(), _snapshot()], jev, monkeypatch
    )
    assert outcome.rooms and jev.asked == 0
    assert len(session.navigations) == 2 and all("hotel-test" in u for u in session.navigations)
    assert meter.snapshot().total_actions == 2
    assert runtime.diagnostic.count(">RELOAD") == 2 and "end=rooms_found" in runtime.diagnostic


def test_reloads_are_bounded_and_then_jev_decides(monkeypatch: Any) -> None:
    jev = _NavJev("BLOCKED")
    runtime, session, _meter, outcome = _navigate_with_reload(
        [_oops_snapshot()] * 4, jev, monkeypatch
    )
    assert outcome is PriceExecutionStatus.NO_VALID_OBSERVATION
    assert len(session.navigations) == 2 and jev.asked == 1
    assert "end=jev_blocked" in runtime.diagnostic


def test_a_page_without_rooms_that_is_not_an_error_page_is_not_reloaded(
    monkeypatch: Any,
) -> None:
    plain = parse_offer_snapshot(
        {"url": URL, "title": PROPERTY, "headings": [PROPERTY], "viewport_text": "", "rooms": []}
    )
    jev = _NavJev("BLOCKED")
    _runtime, session, _meter, _outcome = _navigate_with_reload([plain, plain], jev, monkeypatch)
    assert session.navigations == [] and jev.asked == 1


# --- independent review 2026-10-10: amounts that must never be accepted as the total ----------

_HEAD2 = ("Flexible", "Free cancellation")
_NEVER_A_TOTAL = [
    # (price lines, marker of the option a model might choose, nights, expected reason)
    (
        ("before October 30, 2026", "€ 94", "per night", "Original price € 104",
         "Current price € 94", "3 nights", "Reserve"),
        "Current price € 94", 3, "per_night",
    ),
    (("per night", "Current price € 94", "3 nights"), "Current price € 94", 3, "per_night"),
    (("Current price € 47 per person", "Price € 94", "1 night"), "Current price", 1, "not_total"),
    (("Current price from € 80", "Price € 94", "1 night"), "Current price", 1, "not_total"),
    (("Price per night", "€ 50", "3 nights", "€ 150", "Reserve"), "€ 50", 3, "per_night"),
    (("Price for:", "€ 50", "€ 150", "3 nights", "Reserve"), "€ 50", 3, "ambiguous"),
    (("Total savings € 10", "Price € 94", "1 night", "Reserve"), "Total savings", 1, "not_total"),
    (("€ 94", "Total taxes and charges", "€ 12", "1 night"), "€ 12", 1, "not_total"),
    (("Total due today", "€ 20", "Price € 94", "1 night"), "€ 20", 1, "not_total"),
    (("Total discount", "€ 10", "Price € 94", "1 night"), "€ 10", 1, "not_total"),
    (("Price drop", "€ 10", "€ 94", "1 night"), "€ 10", 1, "ambiguous"),
    (("Member price € 80", "Price € 94", "1 night"), "Member price", 1, "ambiguous"),
    (("Price", "€ 104", "€ 94", "1 night"), "€ 104", 1, "ambiguous"),
    (("Price € 94", "Price € 80", "1 night"), "Price € 80", 1, "ambiguous"),
    (("Original price € 104", "Current price € 94", "Price € 104"), "Price € 104", 1, "original"),
    (("€ 50", "2 nights, 2 adults", "Reserve"), "€ 50", 2, "ambiguous"),
    (("Cancellation fee € 20", "Price € 94", "1 night"), "Cancellation fee", 1, "not_total"),
    (("You save € 10", "Price € 94", "1 night"), "You save", 1, "not_total"),
    (("Price before discount € 104", "€ 94", "1 night"), "Price before discount", 1, "original"),
]


@pytest.mark.parametrize("line", ["€ 1 234", "1 234 €", "€ 1\u00a0234", "€ 1\u202f234"])
def test_space_grouped_amounts_are_not_read_as_a_smaller_number(line: str) -> None:
    from booksaver.infrastructure.browser.jev_price_executor import _price_options

    assert parse_money(line, "EUR") is None
    # Not even offered as a candidate, so the rate is skipped rather than mispriced.
    assert _price_options(("Flexible", line, "1 night")) == {}


@pytest.mark.parametrize("case", range(len(_NEVER_A_TOTAL)))
def test_no_wrong_amount_is_ever_grounded_as_the_total(case: int) -> None:
    price_lines, marker, nights, reason = _NEVER_A_TOTAL[case]
    rate = (*_HEAD2, *price_lines)
    room = RoomSnapshot(ROOM_LINES, (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=nights)
    chosen = next(key for key, value in prices.items() if value.startswith(marker))
    answers = {
        "total": _choice(questions["total"]["criteria"], chosen),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "l1"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "included"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    evidence = ground_rate(
        SystemOneResult("jev-1.13.0", answers, 10, 0),
        room,
        rate,
        prices,
        expected_currency="EUR",
        nights=nights,
    )
    assert evidence.total is None, f"accepted {evidence.total} for {price_lines}"
    assert evidence.total_reason == reason
    assert not evidence.complete


_STILL_A_TOTAL = [
    (("€ 104", "per night", "€ 104", "Price € 104", "1 night"), "Price € 104", 1, "104"),
    (("€ 104", "per night", "€ 208", "Price € 208", "2 nights"), "Price € 208", 2, "208"),
    (("€ 104", "per night", "€ 208", "Price € 208", "2 nights"), "€ 208", 2, "208"),
    (("€ 104", "per night", "Total price", "€ 312", "3 nights"), "€ 312", 3, "312"),
    (("€ 94", "per night", "€ 94", "1 night"), "€ 94 (preceded by: per night", 1, "94"),
    (("€ 94", "per night", "Original price € 208", "Current price € 188", "2 nights"),
     "Current price € 188", 2, "188"),
    (("€ 94", "per night", "€ 104", "Current price € 94", "1 night"), "Current price", 1, "94"),
    (("US$1,319.50", "per night", "Price US$2,639.00", "2 nights"), "Price US$", 2, "2639.00"),
]


@pytest.mark.parametrize("case", range(len(_STILL_A_TOTAL)))
def test_legitimate_totals_are_still_grounded(case: int) -> None:
    price_lines, marker, nights, expected = _STILL_A_TOTAL[case]
    rate = (*_HEAD2, *price_lines)
    room = RoomSnapshot(ROOM_LINES, (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=nights)
    chosen = next(key for key, value in prices.items() if value.startswith(marker))
    answers = {
        "total": _choice(questions["total"]["criteria"], chosen),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "l1"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "included"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    currency = "USD" if "US$" in marker else "EUR"
    evidence = ground_rate(
        SystemOneResult("jev-1.13.0", answers, 10, 0),
        room, rate, prices, expected_currency=currency, nights=nights,
    )
    assert evidence.total is not None, evidence.total_reason
    assert str(evidence.total.amount) == expected and evidence.total_reason == "ok"


def test_an_included_tax_claim_without_its_line_is_never_explicit() -> None:
    rate = ("Flexible", "Free cancellation", "Breakfast included", "€ 94",
            "+ € 12 taxes and fees", "1 night")
    room = RoomSnapshot(("Standard King Room",), (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=1)
    chosen = next(key for key, value in prices.items() if value.startswith("€ 94"))
    answers = {
        "total": _choice(questions["total"]["criteria"], chosen),  # type: ignore[arg-type]
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "l1"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "included"),  # type: ignore[arg-type]
        **_terms(questions),
    }
    evidence = ground_rate(
        SystemOneResult("jev-1.13.0", answers, 10, 0), room, rate, prices,
        expected_currency="EUR", nights=1,
    )
    assert evidence.all_in == "conflicting"


def test_error_page_needs_error_wording_in_the_heading_not_the_page_body(
    monkeypatch: Any,
) -> None:
    from booksaver.infrastructure.browser.jev_price_executor import _is_error_page

    def page(title: str, headings: list[str], text: str) -> Any:
        return parse_offer_snapshot(
            {"url": URL, "title": title, "headings": headings, "viewport_text": text, "rooms": []}
        )

    assert _is_error_page(page("Booking.com", ["Oops!"], "Something went wrong"))
    assert not _is_error_page(page(PROPERTY, [PROPERTY], "Oops, the pool was closed. 2/10"))
    assert not _is_error_page(page(PROPERTY, [PROPERTY], "Something went wrong loading the map"))
    assert not _is_error_page(page("Oops!", ["Oops!"], "Please verify you are human (captcha)"))
    assert not _is_error_page(_snapshot())


def test_reload_never_recovers_a_tab_that_left_the_allowed_site(monkeypatch: Any) -> None:
    import booksaver.infrastructure.browser.jev_price_executor as module

    monkeypatch.setattr(module, "_ERROR_RELOAD_PAUSE_SECONDS", 0.0)
    runtime = LocalJevPriceRuntime()

    async def oops(_session: Any, *, seconds: float = 0.0) -> Any:
        return _oops_snapshot()

    runtime._await_offers = oops  # type: ignore[method-assign]

    class Hijacked(_ReloadSession):
        async def get_current_page_url(self) -> str:
            return "https://evil.example/landing"

    session = Hijacked()
    outcome = asyncio.run(
        runtime._navigate_until_offers(
            _request(), session, {"width": 412, "height": 915}, _NavJev(),
            ExecutionMeter(_request().limits), entry_url=URL,
        )
    )
    assert outcome is PriceExecutionStatus.UNSAFE_ACTION
    assert session.navigations == [] and "end=invariant_before_reload" in runtime.diagnostic


def test_each_offer_carries_jevs_meal_class_for_its_rate() -> None:
    snapshot = parse_offer_snapshot(
        {
            "url": URL,
            "title": f"{PROPERTY}, West Lafayette – Updated 2026 Prices",
            "headings": ["Booking.com", PROPERTY, "Reviews", "Standard King Room"],
            "viewport_text": "",
            "rooms": [{
                "lines": [*ROOM_LINES, "Breakfast room on the ground floor"],
                "rates": [list(SAVER), [*FLEXIBLE, "Very good breakfast included"]],
            }],
        }
    )
    saver, flexible = _extract(ScriptedJev(), snapshot).offers
    assert (saver.meal_text, flexible.meal_text) == ("none", "breakfast")


def test_an_included_meal_needs_its_named_line_and_a_sure_answer() -> None:
    rate = (*FLEXIBLE, "Breakfast included")
    room = RoomSnapshot(ROOM_LINES, (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=1)
    base = {
        "total": _choice(questions["total"]["criteria"],  # type: ignore[arg-type]
                         _option(prices, lambda v: v.startswith("Price $"))),
        "refund": _choice(questions["refund"]["criteria"], "not_stated"),  # type: ignore[arg-type]
        "refund_line": _choice(questions["refund_line"]["criteria"], "none"),  # type: ignore[arg-type]
        "taxes": _choice(questions["taxes"]["criteria"], "not_stated"),  # type: ignore[arg-type]
    }
    line = f"l{len(rate) - 1}"

    def meal(**chosen: str) -> str | None:
        answers = {**base, **_terms(questions, **chosen)}
        return ground_rate(SystemOneResult("jev-1.13.0", answers, 10, 0), room, rate, prices,
                           expected_currency="USD", nights=1).meal_plan

    assert meal(meal="breakfast", meal_line=line) == "breakfast"
    assert meal(meal="breakfast") is None  # no stating line: unknown, which only excludes
    assert meal(meal="unclear", meal_line=line) is None
    assert meal() == "none"


def test_a_sure_class_counts_when_its_line_confidence_is_split() -> None:
    """Live AIRINN: "Flexible + Breakfast" and "Very good breakfast included" split the line."""
    rate = ("Flexible + Breakfast", "Max. people: 2", "Very good breakfast included in the price",
            "Free cancellation", "Price $319", "1 night")
    room = RoomSnapshot(ROOM_LINES, (rate,))
    _state, questions, prices = rate_questions("Standard King Room", room, rate, nights=1)
    split = ChoiceAnswer("l2", 0.69, {"l0": 0.31, "l2": 0.69})
    answers = {
        "total": _choice(questions["total"]["criteria"],  # type: ignore[arg-type]
                         _option(prices, lambda v: v.startswith("Price $"))),
        "refund": _choice(questions["refund"]["criteria"], "free_cancellation"),  # type: ignore[arg-type]
        "refund_line": ChoiceAnswer("l3", 0.6, {"l3": 0.6, "none": 0.4}),
        "taxes": _choice(questions["taxes"]["criteria"], "not_stated"),  # type: ignore[arg-type]
        **_terms(questions, meal="breakfast"),
        "meal_line": split,
    }
    evidence = ground_rate(SystemOneResult("jev-1.13.0", answers, 10, 0), room, rate, prices,
                           expected_currency="USD", nights=1)
    assert (evidence.meal_plan, evidence.refundability) == ("breakfast", "explicit_refundable")


def _room_extract(jev: ScriptedJev, room_type: str) -> tuple[Any, LocalJevPriceRuntime]:
    runtime = LocalJevPriceRuntime()
    request = _request()
    request = replace(request, query=replace(request.query, room_type=room_type))
    return asyncio.run(runtime._extract(request, _snapshot(), jev)), runtime


def _room_asks(jev: ScriptedJev) -> list[object]:
    return [s for s in jev.states if isinstance(s, dict) and "booked_room" in s]


def test_an_exact_room_name_needs_no_room_comparison() -> None:
    jev = ScriptedJev()
    observation, runtime = _room_extract(jev, "standard  king room")
    assert _room_asks(jev) == []
    assert {offer.room_match for offer in observation.offers} == {"same"}
    assert "rooms_same=1 rooms_better=0" in runtime.diagnostic


@pytest.mark.parametrize("verdict", ["same", "better"])
def test_jev_compares_a_differently_named_room_with_the_booked_room(verdict: str) -> None:
    """Live: Park Plaza "Deluxe Queen Bed" = "Deluxe Queen Bed Room"; AIRINN only sells others."""
    jev = ScriptedJev(room_compare=(verdict, 0.95))
    observation, runtime = _room_extract(jev, "King Room")
    asks = _room_asks(jev)
    assert len(asks) == 2 and asks[0] == {"booked_room": "King Room",
                                          "guests": "2 adults, 0 children, 1 room"}
    assert {offer.room_match for offer in observation.offers} == {verdict}
    assert f"rooms_{verdict}=1" in runtime.diagnostic


@pytest.mark.parametrize("answer", [("neither", 1.0), ("better", 0.7)])
def test_neither_or_an_unsure_comparison_matches_nothing(answer: tuple[str, float]) -> None:
    observation, runtime = _room_extract(ScriptedJev(room_compare=answer), "King Room")
    assert {offer.room_match for offer in observation.offers} == {None}
    assert "rooms_same=0 rooms_better=0" in runtime.diagnostic


def test_two_disagreeing_room_comparisons_match_nothing() -> None:
    class Flips(ScriptedJev):
        async def ask(self, state: object, questions: Any) -> SystemOneResult:
            if "r0" in questions:
                self.room_compare = ("same", 1.0) if self.room_compare[0] == "better" else (
                    "better", 1.0)
            return await super().ask(state, questions)

    observation, _runtime = _room_extract(Flips(), "King Room")
    assert {offer.room_match for offer in observation.offers} == {None}


# --- FR-6: Booking.com's signed-in redirect drops selected_currency -----------------------------


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://b.com/h.html?a=1", "https://b.com/h.html?a=1&selected_currency=USD"),
        ("https://b.com/h.html", "https://b.com/h.html?selected_currency=USD"),
        ("https://b.com/h.html?a=1&selected_currency=USD", None),
        (
            "https://b.com/h.html?selected_currency=EUR&a=1&b=&a=2",
            "https://b.com/h.html?selected_currency=USD&a=1&b=&a=2",
        ),
        (
            "https://b.com/h.html?selected_currency=USD&selected_currency=EUR",
            "https://b.com/h.html?selected_currency=USD",
        ),
        (None, None),
        ("", None),
    ],
)
def test_url_with_currency_pins_only_when_needed(url: str | None, expected: str | None) -> None:
    from booksaver.infrastructure.browser.jev_price_executor import _url_with_currency

    assert _url_with_currency(url, "USD") == expected


class _PinHost:
    failure_stage = ""
    dialog_rejected = False
    verified_mobile_session = None

    def __init__(self, session: Any) -> None:
        self.session = session

    async def start(self) -> Any:
        from types import SimpleNamespace

        return SimpleNamespace(browser=self.session, viewport={"width": 412, "height": 915})

    async def verify_authentication(self, _request: Any, _session: Any) -> None:
        return None


class _RedirectSession(_ReloadSession):
    """The entry navigation lands on ``landing`` (the redirect); later ones keep their URL."""

    def __init__(self, landing: str, *, off_site_after_pin: bool = False) -> None:
        super().__init__()
        self.landing = landing
        self.current = landing
        self.off_site_after_pin = off_site_after_pin

    async def get_current_page_url(self) -> str:
        return self.current

    async def navigate_to(self, url: str, new_tab: bool = False) -> None:
        await super().navigate_to(url, new_tab)
        if len(self.navigations) == 1:
            self.current = self.landing
        else:
            self.current = "https://evil.example/x" if self.off_site_after_pin else url


def _execute_pinned(session: _RedirectSession) -> tuple[LocalJevPriceRuntime, list[str], Any, Any]:
    runtime = LocalJevPriceRuntime()
    runtime._host = _PinHost(session)  # type: ignore[assignment]
    entries: list[str | None] = []

    async def stop_here(*_args: Any, entry_url: str | None = None) -> Any:
        entries.append(entry_url)
        return PriceExecutionStatus.NO_VALID_OBSERVATION

    runtime._navigate_until_offers = stop_here  # type: ignore[method-assign]
    meter = ExecutionMeter(_request().limits)
    result = asyncio.run(runtime.execute(_request(), decider=_NavJev(), meter=meter))
    return runtime, entries, meter, result


def test_dropped_currency_is_reopened_once_and_the_pinned_url_is_kept() -> None:
    landing = "https://www.booking.com/hotel/us/hotel-test.html?label=x&checkin=2026-11-24"
    session = _RedirectSession(landing)
    runtime, entries, meter, result = _execute_pinned(session)
    assert len(session.navigations) == 2
    assert session.navigations[1] == landing + "&selected_currency=USD"
    assert entries == [session.navigations[1]]
    assert meter.snapshot().total_actions == 2
    assert "PIN_CURRENCY" in runtime.diagnostic and "booking.com" not in runtime.diagnostic
    assert result.status is PriceExecutionStatus.NO_VALID_OBSERVATION


def test_kept_currency_needs_no_second_navigation() -> None:
    session = _RedirectSession(URL + "&selected_currency=USD")
    runtime, entries, meter, _result = _execute_pinned(session)
    assert len(session.navigations) == 1 and entries == [session.navigations[0]]
    assert meter.snapshot().total_actions == 1 and "PIN_CURRENCY" not in runtime.diagnostic


def test_off_site_page_after_the_pin_is_unsafe() -> None:
    session = _RedirectSession(URL, off_site_after_pin=True)
    runtime, entries, _meter, result = _execute_pinned(session)
    assert result.status is PriceExecutionStatus.UNSAFE_ACTION
    assert len(session.navigations) == 2 and entries == []
    assert "end=currency_invariant" in runtime.diagnostic


ALTERNATIVE_DATES = ("Feb 1 - Feb 3", "2 nights", "From \u20ac 186")


@pytest.mark.parametrize(
    ("availability", "expected"),
    [
        (("unavailable", 1.0), PriceExecutionStatus.UNAVAILABLE),
        (("unavailable", 0.6), None),
        (("unclear", 1.0), None),
        (("available", 1.0), None),
    ],
)
def test_only_a_confident_no_availability_answer_is_conclusive(
    availability: tuple[str, float], expected: PriceExecutionStatus | None
) -> None:
    jev = ScriptedJev(room_name="none", availability=availability)
    runtime = LocalJevPriceRuntime()
    result = asyncio.run(runtime._extract(_request(), _snapshot(ALTERNATIVE_DATES), jev))
    assert result is expected
    asked = jev.states[-1]
    assert asked["requested_stay"] == "Nov 24 – Nov 25, 2026 (1 night)"  # type: ignore[index]
    assert asked["room_cards"] == ["Feb 1 - Feb 3 | 2 nights | From \u20ac 186"]  # type: ignore[index]
    assert ("availability=unavailable" in runtime.diagnostic) is (expected is not None)


def test_named_rooms_never_trigger_the_availability_question() -> None:
    jev = ScriptedJev()
    _extract(jev)
    assert all("room_cards" not in state for state in jev.states)  # type: ignore[operator]


@pytest.mark.parametrize(
    "url",
    [
        URL.replace("hotel-test", "other-hotel"),
        URL.replace("checkout=2026-11-25", "checkout=2026-11-26"),
        URL.replace("group_adults=2", "group_adults=1"),
        URL.split("?")[0],
    ],
)
def test_a_page_for_another_property_stay_or_party_is_never_declared_unavailable(
    url: str,
) -> None:
    snapshot = replace(_snapshot(ALTERNATIVE_DATES), url=url)
    jev = ScriptedJev(room_name="none")
    assert _extract(jev, snapshot) is None
    assert all("room_cards" not in state for state in jev.states)  # type: ignore[operator]

