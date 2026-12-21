"""Content-minimized explanations of the decisions BookSaver actually made."""

import re
from collections import Counter
from collections.abc import Callable, Sequence

from booksaver.application.browser_executor import PriceExecutionOutcome
from booksaver.domain.browser_executor import observed_offer_rejection_reasons
from booksaver.domain.car_rental import CarDecision, is_terminal_alternative
from booksaver.domain.car_terminal import terminal_code
from booksaver.domain.models import Booking
from booksaver.domain.offer import OfferCandidate, OfferSelection
from booksaver.domain.savings import MINIMUM_SAVING
from booksaver.domain.value_objects import Money

MAX_DIAGNOSTIC_OFFERS = 20
# Lexical hints only. Never infer absence, synonyms, or room equivalence from these words.
_ROOM_WORDS = frozenset(
    "standard deluxe superior executive premium economy classic king queen twin double single "
    "suite studio apartment room bedroom bed beds accessible accessibility hearing mobility "
    "balcony terrace ocean sea garden city mountain view sofa smoking nonsmoking breakfast "
    "refundable flexible cancellation one two three four".split()
)


def _room_hints(label: str) -> dict[str, object]:
    words = re.findall(r"[a-z]+", label.casefold())
    return {
        "recognized_words": sorted(set(words) & _ROOM_WORDS),
        "other_word_count": sum(word not in _ROOM_WORDS for word in words),
    }


_CAR_CODES = frozenset("""
    exact terminal different same better low_confidence disagree neither class_limit
    currency free_cancellation mileage transmission supplier pick_up_depot drop_off_depot
    desk_type pick_up_time drop_off_time inclusions payment car card_depot price terms
    blocked signed_out bot_wall unparsed filtered plausible deal_limit class_rejected
    unread rejected alternative equivalent
    deal_changed no_snapshot truncated row_unread row_conflict missing_total foreign_total
    footer_conflict reward_conflict charge_conflict terms_unread unstable
""".split())


def _car_decision(item: CarDecision) -> dict[str, object]:
    """Project only bounded amounts, terminal numbers and code-owned categories."""
    def code(value: str | None) -> str | None:
        return value if value in _CAR_CODES else None

    def terminal(value: str | None) -> str | None:
        return value if value and re.fullmatch(r"T[1-9][0-9]?", value) else None

    def amount(value: Money | None) -> str | None:
        if value is None or not re.fullmatch(r"[0-9]{1,7}(?:[.][0-9]{1,2})?", str(value.amount)):
            return None
        return f"{value.amount} {value.currency}"

    return {
        "card": amount(item.price), "depot": code(item.depot),
        "pickup_terminal": terminal(item.pickup_terminal),
        "return_terminal": terminal(item.return_terminal),
        "class": code(item.class_verdict), "outcome": code(item.outcome),
        "reasons": [code(reason) for reason in item.reasons[:12]],
        "total": amount(item.total), "reward_applied": item.reward_applied,
    }


def price_validation_diagnostics(
    booking: Booking,
    outcome: PriceExecutionOutcome,
    candidates: Sequence[OfferCandidate],
    selection: OfferSelection | None,
    normalize_room: Callable[[str], str],
) -> dict[str, object]:
    """Project closed codes, bounded car amounts, booleans, counts, and allowlisted vocabulary."""
    booked = " ".join(booking.room_type.label.casefold().split())
    offers = outcome.result.offers
    records: list[dict[str, object]] = []
    candidate_index = 0
    for index, offer in enumerate(offers[:MAX_DIAGNOSTIC_OFFERS]):
        reasons = observed_offer_rejection_reasons(offer, booking.baseline_price.currency)
        observed = " ".join(offer.room_label.casefold().split())
        record: dict[str, object] = {
            "offer_index": index,
            "evidence_rejections": list(reasons),
            "completeness": offer.completeness.value,
            "all_in": offer.all_in.value,
            "refundability": offer.refundability.value,
            "refundability_text_present": offer.refundability_text is not None,
            "currency_matches": offer.total.currency == booking.baseline_price.currency,
            "observed_room_hints": _room_hints(offer.room_label),
            "normalized_label_equal": observed == booked,
            "same_word_multiset": Counter(re.findall(r"\w+", observed))
            == Counter(re.findall(r"\w+", booked)),
            "same_identity_after_both_suffixes": normalize_room(offer.room_label)
            == normalize_room(booking.room_type.label),
            "observed_suffix_removed": normalize_room(offer.room_label) != observed,
            "booked_suffix_present": normalize_room(booking.room_type.label) != booked,
            "room_comparison": "not_evaluated",
            "selection": "not_evaluated",
        }
        if booking.car_facts is not None and offer.car_quote is not None and not reasons:
            terms = offer.car_quote.terms
            if is_terminal_alternative(booking.car_facts, terms):
                if outcome.validation.accepted and any(
                    alt.quote == offer.car_quote and alt.total == offer.total
                    for alt in outcome.validation.alternatives
                ):
                    difference = booking.baseline_price.amount - offer.total.amount
                    record["selection"] = ("terminal_alternative" if difference >= MINIMUM_SAVING
                                           else "below_minimum")
                records.append(record)
                continue
        if not reasons and outcome.validation.accepted and candidate_index < len(candidates):
            candidate = candidates[candidate_index]
            candidate_index += 1
            record["room_comparison"] = "matched" if candidate.matches_room else "mismatched"
            record["meal_plan"] = candidate.meal_plan.value
            if selection is not None:
                excluded = next(
                    (reason.value for item, reason in selection.excluded if item is candidate), None
                )
                record["selection"] = (
                    excluded
                    or ("selected" if selection.chosen is candidate else "eligible_not_selected")
                )
        records.append(record)
    payload: dict[str, object] = {
        "version": "price-validation-v1",
        "executor_status": outcome.result.status.value,
        "query_or_evidence_rejection": (
            outcome.validation.rejection.value if outcome.validation.rejection else None
        ),
        "observed_offer_count": len(offers),
        "evidence_accepted_count": len(outcome.validation.accepted_offers),
        "evidence_rejected_count": outcome.validation.rejected_offer_count,
        "observed_evidence_reason_counts": dict(Counter(
            reason for offer in offers
            for reason in observed_offer_rejection_reasons(offer, booking.baseline_price.currency)
        )),
        "room_evaluated_count": len(candidates),
        "room_matched_count": sum(item.matches_room for item in candidates),
        "selected": selection is not None and selection.chosen is not None,
        "booked_room_hints": _room_hints(booking.room_type.label),
        "offers": records,
        "omitted_offer_count": max(0, len(offers) - MAX_DIAGNOSTIC_OFFERS),
    }
    if booking.car_facts is not None:
        payload["booked_pickup_terminal"] = terminal_code(booking.car_facts.pick_up.name)
        payload["booked_return_terminal"] = terminal_code(booking.car_facts.drop_off.name)
        payload["car_cards"] = [_car_decision(d) for d in outcome.result.car_decisions[:60]]
        payload["terminal_alternative_count"] = len(outcome.validation.alternatives)
    return payload
