"""Car-rental price check: signed-in phone search, Jev picks the class, deal pages prove prices.

Jev selects, code proves (ADR-060, ADR-070): cards and deal pages are parsed by code, Jev only
compares each same-supplier car class with the booked one, and every emitted offer has passed
the car rules on its own deal page. Nothing is clicked: the runtime only opens the search URL it
built and deal links read from that page, in the same tab.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import date
from typing import Any
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

from ...domain.browser_executor import (
    AllInEvidence,
    EvidenceCompleteness,
    ObservedOffer,
    ObservedQueryFacts,
    PriceExecutionRequest,
    PriceExecutionStatus,
    RefundabilityEvidence,
)
from ...domain.car_rental import (
    CarDecision,
    CarFacts,
    CarOffer,
    CarQuote,
    car_offer_rejections,
    desk_kind,
    is_terminal_alternative,
)
from ...domain.car_terminal import depot_relation, terminal_code
from ...domain.value_objects import Money
from ..llm.typesafe_client import choice_question
from .car_deal_price import DealPrice, PriceEvidence, read_deal_price
from .jev_price_executor import (
    _MIN_TERM_CONFIDENCE,
    _UNTRUSTED,
    JevDecisionPort,
    JevPriceRuntimeResult,
    _all_or_fail,
    parse_money,
)
from .price_entry import TypedObservation

MAX_DEAL_PAGES = 3
MAX_JEV_CARDS = 12
_WAIT_SECONDS = 25  # one read per second
_MONTHS = {name: index for index, name in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
_WHEN = re.compile(
    r"[A-Z][a-z]{2}, ([A-Z][a-z]{2}) ([0-9]{1,2}) · ([0-9]{1,2}):([0-9]{2}) ([AP]M)")
_SUPPLIER = re.compile(r"\bfor (.+?) at (.+)$")

CAR_PAGE_JS = r"""(() => {
 const vis = e => e.isConnected && e.getClientRects().length > 0;
 const cards = [], seen = new Set();
 for (const a of document.querySelectorAll('a[href*="/package/deal/"]')) {
  if (!vis(a) || seen.has(a.href)) continue;
  seen.add(a.href);
  cards.push({href: a.href, text: (a.innerText || '').slice(0, 2000)});
  if (cards.length >= 60) break;
 }
 const body = document.body ? document.body.innerText : '';
 return JSON.stringify({url: location.href, title: document.title,
   text: body.slice(0, 20000), truncated: body.length > 20000, cards,
   signIn: !!document.querySelector('[data-testid*="sign-in-button"]')});
})()"""


def car_search_url(facts: CarFacts, currency: str) -> str:
    """The signed-in phone search for the booked rental, filtered to the booked supplier."""
    pick, drop = facts.pick_up_at, facts.drop_off_at
    params = {
        "coordinates": f"{facts.pick_up.latitude},{facts.pick_up.longitude}",
        "dropCoordinates": f"{facts.drop_off.latitude},{facts.drop_off.longitude}",
        "locationName": facts.pick_up.name, "dropLocationName": facts.drop_off.name,
        "puDay": pick.day, "puMonth": pick.month, "puYear": pick.year,
        "puHour": pick.hour, "puMinute": pick.minute,
        "doDay": drop.day, "doMonth": drop.month, "doYear": drop.year,
        "doHour": drop.hour, "doMinute": drop.minute,
        # shortcut: driver age is not on the reservation page; 30 is Booking's standard band.
        "driversAge": 30,
        "filterCriteria_supplier": facts.supplier,
        "prefcurrency": currency, "preflang": "en-us",
    }
    return f"https://cars.booking.com/search-results?{urlencode(params)}"


def search_facts(url: str) -> dict[str, Any] | None:
    """Dates, supplier and currency from the search page's own URL (never from page text)."""
    query = {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}
    try:
        return {
            "check_in": date(int(query["puYear"]), int(query["puMonth"]), int(query["puDay"])),
            "check_out": date(int(query["doYear"]), int(query["doMonth"]), int(query["doDay"])),
            "supplier": query.get("filterCriteria_supplier"),
            "currency": query.get("prefcurrency"),
        }
    except (KeyError, ValueError):
        return None


def _lines(text: str) -> list[str]:
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


@dataclass(frozen=True, slots=True)
class CarCard:
    href: str
    car_class: str
    model: str
    supplier: str
    depot: str
    transmission: str
    shuttle: bool
    unlimited_mileage: bool
    free_cancellation: bool
    price: Money
    lines: tuple[str, ...]

    @property
    def label(self) -> str:
        return f"{self.car_class} ({self.model} or similar)"


def parse_car_card(href: str, text: str, currency: str) -> CarCard | None:
    """One result card; anything unreadable drops the card (fail closed)."""
    lines = _lines(text)
    model_index = next((i for i, line in enumerate(lines) if line.endswith(" or similar")), None)
    supplier = next((_SUPPLIER.search(line) for line in lines if _SUPPLIER.search(line)), None)
    transmissions = {line.casefold() for line in lines if line in {"Automatic", "Manual"}}
    if not model_index or supplier is None or len(transmissions) != 1:
        return None
    prices = []
    start = next((i for i, line in enumerate(lines) if line.startswith("Price for")), None)
    if start is not None:
        for line in lines[start + 1:start + 4]:
            parsed = parse_money(line, currency)
            if parsed is None:
                break
            prices.append(parsed)
    if not prices:
        return None
    price = prices[-1]  # the last amount is the discounted price shown to this user
    return CarCard(
        href=href, car_class=lines[model_index - 1],
        model=lines[model_index].removesuffix(" or similar"),
        supplier=supplier[1].strip(), depot=supplier[2].strip(),
        transmission=transmissions.pop(),
        shuttle="Shuttle Bus" in lines, unlimited_mileage="Unlimited mileage" in lines,
        free_cancellation="Free cancellation" in lines,
        price=Money(amount=price.amount, currency=price.currency), lines=tuple(lines[:40]),
    )


def _when(line: str) -> tuple[int, int, int, int] | None:
    match = _WHEN.fullmatch(line)
    if match is None or match[1] not in _MONTHS:
        return None
    hour = int(match[3]) % 12 + (12 if match[5] == "PM" else 0)
    return (_MONTHS[match[1]], int(match[2]), hour, int(match[4]))


@dataclass(frozen=True, slots=True)
class DealPage:
    offer: CarOffer
    total: Money
    cancellation_line: str
    charge_currency: str | None
    # False when the deal page names a different car than its card, so Jev's class verdict for
    # the card does not apply to it.
    matches_card: bool = True
    reward_applied: bool | None = None
    approximate: bool = False


def parse_deal_page(text: str, card: CarCard, currency: str) -> DealPage | None:
    """The deal page's exact total and terms; None when any required part is missing."""
    lines = _lines(text)
    price = read_deal_price(lines, currency)
    return None if isinstance(price, str) else _deal_terms(lines, card, price.price)


def _deal_terms(lines: list[str], card: CarCard, price: DealPrice) -> DealPage | None:
    cancellation = next((line for line in lines if re.fullmatch(
        r"Free cancellation(?: up to [1-9][0-9]* (?:hours?|days?) before pick-up)?", line,
    )), None)
    # The deal page's own timing wins, then the card's; Booking labels pay-at-pick-up offers, so
    # an offer with no label anywhere is paid now.
    timings = {"Pay now": "pay_now", "Pay at pick-up": "pay_at_pickup"}
    payments = {timings[line] for line in lines if line in timings} or {
        timings[line] for line in card.lines if line in timings
    }
    transmissions = {line.casefold() for line in lines if line in {"Automatic", "Manual"}}
    if len(payments) > 1 or len(transmissions) > 1:
        return None
    payment = next(iter(payments), "pay_now")
    label = "Pick-up and drop-off"
    section = lines[lines.index(label):] if label in lines else []
    times = [(i, _when(line)) for i, line in enumerate(section) if _when(line) is not None]
    if cancellation is None or len(times) != 2:
        return None
    (pick_index, pick_local), (drop_index, drop_local) = times[0], times[1]
    if pick_index + 1 >= len(section) or drop_index + 1 >= len(section):
        return None
    supplier = next((_SUPPLIER.search(line) for line in lines if _SUPPLIER.search(line)), None)
    offer = CarOffer(
        supplier=supplier[1].strip() if supplier else card.supplier,
        pick_up_name=section[pick_index + 1], drop_off_name=section[drop_index + 1],
        pick_up_local=pick_local, drop_off_local=drop_local,  # type: ignore[arg-type]
        # The deal page's own terms win; the card only fills what the deal page omits.
        transmission=next(iter(transmissions), card.transmission),
        desk=desk_kind(" ".join(line for line in lines if line == "Shuttle Bus"
                                or re.search(r"\b(?:counter|desk)\b.*\bterminal\b", line, re.I))),
        unlimited_mileage="Unlimited mileage" in lines, free_cancellation=True, payment=payment,
        inclusions=_inclusions(lines) or _inclusions(list(card.lines)),
    )
    model_index = next((i for i, line in enumerate(lines) if line.endswith(" or similar")), None)
    matches_card = model_index is None or (
        lines[model_index].removesuffix(" or similar").casefold() == card.model.casefold()
        and (model_index == 0 or lines[model_index - 1].casefold() == card.car_class.casefold())
    )
    return DealPage(offer, price.total, cancellation, price.charge_currency, matches_card,
                    price.reward_applied, price.approximate)


def _inclusions(lines: list[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(
        part.strip() for line in lines if line.startswith("Price includes ")
        for part in re.split(r",| and ", line.removeprefix("Price includes ")) if part.strip()
    ))


Navigate = Callable[[str], Awaitable[bool]]
ReadPage = Callable[[], Awaitable[dict[str, Any] | None]]


async def _read_until(
    read: ReadPage, ready: Callable[[dict[str, Any]], bool],
) -> dict[str, Any] | None:
    page = None
    for _ in range(_WAIT_SECONDS):
        page = await read()
        if page is not None and (ready(page) or page.get("title") == "Human Verification"):
            return page
        await asyncio.sleep(1)
    return page


@dataclass(frozen=True, slots=True)
class _UnreadDeal:
    reason: str
    detail: str


async def _read_deal(
    read: ReadPage, card: CarCard, currency: str, href: str,
) -> DealPage | _UnreadDeal | PriceExecutionStatus:
    """Confirm two consecutive complete readings. Never join evidence across polls."""
    previous: tuple[DealPage, PriceEvidence] | None = None
    failure = _UnreadDeal("price", "no_snapshot")
    for attempt in range(_WAIT_SECONDS):
        if attempt:
            await asyncio.sleep(1)
        page = await read()
        if page is None:
            previous = None
            failure = _UnreadDeal("price", "no_snapshot")
            continue
        if page.get("title") == "Human Verification":
            return PriceExecutionStatus.BOT_WALL
        if page.get("signIn"):
            return PriceExecutionStatus.SIGNED_OUT
        # A navigation can briefly return the preceding deal, even on successive polls.
        if str(page.get("url", "")).partition("#")[0] != href.partition("#")[0]:
            previous = None
            failure = _UnreadDeal("price", "deal_changed")
            continue
        # The cut can end inside a number, or hide a later contradictory footer.
        if page.get("truncated"):
            previous = None
            failure = _UnreadDeal("price", "truncated")
            continue
        lines = _lines(str(page.get("text", "")))
        price = read_deal_price(lines, currency)
        if isinstance(price, str):
            previous = None
            failure = _UnreadDeal("price", price)
            continue
        deal = _deal_terms(lines, card, price.price)
        if deal is None:
            failure = _UnreadDeal("terms", "terms_unread")
        elif (deal, price) == previous:
            return deal
        else:
            failure = _UnreadDeal("price", "unstable")
        previous = (deal, price) if deal else None
    return failure


async def _class_matches(
    booked: CarFacts, cards: list[CarCard], decider: JevDecisionPort,
) -> dict[str, str]:
    """Same or better car class than booked, asked twice and agreed surely (as ADR-065)."""
    labels = list(dict.fromkeys(card.label for card in cards))
    # A cheap terminal variant must not push the booked model out of the class budget.
    booked_label = f"{booked.car_class} ({booked.model} or similar)"
    labels.sort(key=lambda label: label.casefold() != booked_label.casefold())
    labels = labels[:MAX_JEV_CARDS]
    if not labels:
        return {}
    questions = {
        f"c{index}": choice_question(
            {
                "question": "Compared with the booked rental car, is this offered car the same "
                "car class, a better one, or neither? Offered car: " + label,
                "hint": "Classes are named differently across pages, for example 'Premium' and "
                "'SUV'; use the model, seats and size.",
                "rules": _UNTRUSTED,
            },
            {
                "same": "The same class of car, possibly named differently",
                "better": "Clearly better: a larger or higher class with at least the same seats",
                "neither": "Smaller, fewer seats, a different kind of vehicle, or unclear",
            },
        )
        for index, label in enumerate(labels)
    }
    state = {"booked_car": booked_label}
    first, second = await _all_or_fail([decider.ask(state, questions) for _ in range(2)])
    matches: dict[str, str] = {}
    for index, label in enumerate(labels):
        answers = (first.choice(f"c{index}"), second.choice(f"c{index}"))
        if answers[0].choice != answers[1].choice:
            matches[label] = "disagree"
        elif not all(answer.confidence >= _MIN_TERM_CONFIDENCE for answer in answers):
            matches[label] = "low_confidence"
        elif answers[0].choice in {"same", "better"}:
            matches[label] = answers[0].choice
        else:
            matches[label] = "neither"
    return matches


def _screen_card(card: CarCard, booked: CarFacts, currency: str) -> CarDecision:
    relation = depot_relation(booked.pick_up.name, card.depot)
    checks = {
        "currency": card.price.currency == currency,
        "free_cancellation": card.free_cancellation,
        "mileage": card.unlimited_mileage,
        "transmission": card.transmission == booked.transmission,
        "supplier": card.supplier.casefold() == booked.supplier.casefold(),
        "pick_up_depot": relation != "different",
        "desk_type": card.shuttle == ("shuttle" in booked.pick_up.desk.casefold()),
    }
    reasons = tuple(name for name, passed in checks.items() if not passed)
    return CarDecision(price=card.price, depot=relation, reasons=reasons,
                       pickup_terminal=terminal_code(card.depot),
                       outcome="filtered" if reasons else "plausible")


def _prioritize(
    candidates: list[tuple[int, CarCard]], decisions: list[CarDecision],
) -> list[tuple[int, CarCard]]:
    """Reserve a chance for each depot category, then fill remaining slots by price."""
    ordered = sorted(candidates, key=lambda item: item[1].price.amount)
    first: dict[str, tuple[int, CarCard]] = {}
    rest = []
    for item in ordered:
        relation = decisions[item[0]].depot
        assert relation in {"exact", "terminal"}
        if relation in first:
            rest.append(item)
        else:
            first[relation] = item
    return [first[key] for key in ("exact", "terminal") if key in first] + rest


def _deal_rejections(booked: CarFacts, card: CarCard, deal: DealPage) -> tuple[str, ...]:
    if not deal.matches_card:
        return ("car",)
    # A generic card can be made more specific by its deal. Never lose or change a
    # terminal explicitly identified on the card when following its link.
    terminal = terminal_code(card.depot)
    if terminal and terminal != terminal_code(deal.offer.pick_up_name):
        return ("card_depot",)
    if is_terminal_alternative(booked, deal.offer):
        return ()
    return car_offer_rejections(booked, deal.offer)


async def run_car_price_check(
    request: PriceExecutionRequest,
    *,
    navigate: Navigate,
    read_page: ReadPage,
    decider: JevDecisionPort,
    record: Callable[[str], None],
) -> JevPriceRuntimeResult:
    """One car price check inside an already authenticated, guarded browser episode."""
    booked = request.query.car_facts
    assert booked is not None
    currency = request.query.currency
    if not await navigate(car_search_url(booked, currency)):
        return JevPriceRuntimeResult(PriceExecutionStatus.UNSAFE_ACTION)
    page = await _read_until(read_page, lambda value: bool(value.get("cards"))
                             or "something went wrong" in value.get("text", "")
                             or "No results" in value.get("text", ""))
    if page is None:
        record("no_page")
        return JevPriceRuntimeResult(PriceExecutionStatus.NO_VALID_OBSERVATION)
    if page.get("title") == "Human Verification":
        record("bot_wall")
        return JevPriceRuntimeResult(PriceExecutionStatus.BOT_WALL)
    url_facts = search_facts(str(page.get("url", "")))
    if url_facts is None:
        record("search_url_changed")
        return JevPriceRuntimeResult(PriceExecutionStatus.NO_VALID_OBSERVATION)
    decisions: list[CarDecision] = []
    plausible: list[tuple[int, CarCard]] = []
    cards = []
    for index, raw in enumerate(page.get("cards", [])[:60]):
        card = parse_car_card(str(raw.get("href", "")), str(raw.get("text", "")), currency)
        if card is None:
            decisions.append(CarDecision())
            continue
        cards.append(card)
        decision = _screen_card(card, booked, currency)
        decisions.append(decision)
        if not decision.reasons:
            plausible.append((index, card))
    shown = {card.price.currency for card in cards}
    facts = ObservedQueryFacts(
        property_name=url_facts["supplier"], property_reference=request.query.property_reference,
        check_in=url_facts["check_in"], check_out=url_facts["check_out"], occupancy=None,
        currency=(currency if currency in shown else next(iter(sorted(shown)))) if shown
        else url_facts["currency"],
        authenticated=not page.get("signIn", True),
        genius="Genius" in str(page.get("text", "")),
        completeness=EvidenceCompleteness.COMPLETE,
    )
    record(f"cards:{len(cards)}")
    if not facts.authenticated:
        return JevPriceRuntimeResult(PriceExecutionStatus.SIGNED_OUT,
                                     car_decisions=tuple(decisions))
    if cards and currency not in shown:
        # Booking ignored prefcurrency (FR-6): surface the shown currency so validation reports a
        # currency mismatch; these card prices are evidence only and can never become a saving.
        record("currency:" + ",".join(sorted(shown)))
        cheapest = min(cards, key=lambda card: card.price.amount)
        return JevPriceRuntimeResult(
            PriceExecutionStatus.OBSERVED,
            car_decisions=tuple(decisions),
            observation=TypedObservation(facts=facts, offers=(ObservedOffer(
                room_label=cheapest.label, total=cheapest.price, all_in=AllInEvidence.UNKNOWN,
                refundability=RefundabilityEvidence.UNKNOWN, refundability_text=None,
                completeness=EvidenceCompleteness.INCOMPLETE,
            ),), evidence_item_count=9),
        )
    if not cards:
        text = str(page.get("text", ""))
        record("no_cards:" + ("error" if "something went wrong" in text
                              else "no_results" if "No results" in text else "timeout"))
    record(f"plausible:{len(plausible)}")
    ranked = _prioritize(plausible, decisions)
    matches = await _class_matches(booked, [card for _, card in ranked], decider)
    eligible = []
    for index, card in ranked:
        verdict = matches.get(card.label, "class_limit")
        if verdict in {"same", "better"}:
            eligible.append((index, card))
            outcome = "deal_limit"
        else:
            outcome = "class_limit" if verdict == "class_limit" else "class_rejected"
        decisions[index] = replace(decisions[index], class_verdict=verdict, outcome=outcome)
    chosen = _prioritize(eligible, decisions)[:MAX_DEAL_PAGES]
    offers: list[ObservedOffer] = []
    for index, card in chosen:
        href = urljoin(str(page.get("url", "")), card.href)
        if not await navigate(href):
            decisions[index] = replace(decisions[index], outcome="blocked")
            return JevPriceRuntimeResult(PriceExecutionStatus.UNSAFE_ACTION,
                                         car_decisions=tuple(decisions))
        deal = await _read_deal(read_page, card, currency, href)
        if isinstance(deal, PriceExecutionStatus):
            decisions[index] = replace(decisions[index], outcome=deal.value)
            return JevPriceRuntimeResult(deal, car_decisions=tuple(decisions))
        if isinstance(deal, _UnreadDeal):
            record("deal_unread")
            decisions[index] = replace(
                decisions[index], outcome="unread", reasons=(deal.reason, deal.detail),
            )
            continue
        rejected = _deal_rejections(booked, card, deal)
        alternative = is_terminal_alternative(booked, deal.offer)
        decisions[index] = replace(
            decisions[index], total=deal.total, reward_applied=deal.reward_applied,
            pickup_terminal=terminal_code(deal.offer.pick_up_name),
            return_terminal=terminal_code(deal.offer.drop_off_name),
            reasons=rejected,
            outcome="rejected" if rejected else "alternative" if alternative else "equivalent",
        )
        if rejected:
            record("deal_rejected:" + ",".join(rejected))
            continue
        label = card.label + (f" · charged in {deal.charge_currency}"
                              if deal.charge_currency else "")
        offers.append(ObservedOffer(
            room_label=label, total=deal.total, all_in=AllInEvidence.EXPLICIT,
            refundability=RefundabilityEvidence.EXPLICIT_REFUNDABLE,
            refundability_text=deal.cancellation_line, completeness=EvidenceCompleteness.COMPLETE,
            room_match=matches[card.label],
            car_quote=CarQuote(deal.offer, deal.reward_applied, deal.approximate,
                               deal.charge_currency),
        ))
    record(f"offers:{len(offers)}")
    if not offers:
        # "No equivalent rental" only when the page was read and proved it; a page or deal that
        # could not be read is a failed observation, so it never reads as a conclusive check.
        no_results = not cards and "No results" in str(page.get("text", ""))
        unread = (not cards and not no_results) or any(d.inconclusive for d in decisions)
        return JevPriceRuntimeResult(
            PriceExecutionStatus.NO_VALID_OBSERVATION if unread
            else PriceExecutionStatus.UNAVAILABLE, car_decisions=tuple(decisions))
    return JevPriceRuntimeResult(
        PriceExecutionStatus.OBSERVED,
        car_decisions=tuple(decisions),
        observation=TypedObservation(facts=facts, offers=tuple(offers),
                                     evidence_item_count=9 + len(offers) * 6),
    )


def decode_page(value: object) -> dict[str, Any] | None:
    if not isinstance(value, str) or len(value) > 200_000:
        return None
    try:
        page = json.loads(value)
    except json.JSONDecodeError:
        return None
    return page if isinstance(page, dict) else None
