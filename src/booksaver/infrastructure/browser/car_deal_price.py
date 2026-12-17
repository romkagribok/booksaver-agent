from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

from booksaver.domain.value_objects import Money
from booksaver.infrastructure.browser.jev_price_executor import (
    _MONEY_ONLY,
    ParsedMoney,
    parse_money,
)

_BREAKDOWN = {"car price breakdown", "price breakdown"}
_ROW = re.compile(
    r"^(total rental price|total|car rental (?:charge|price)|booking reward)(?=$|:| )(.*)$",
    re.IGNORECASE,
)
_PRICE_START = re.compile(r"^(?:[-−+(\d$€£¥₹]|[A-Z]{1,2}\$|[A-Z]{3}\b|approx\b)")
_APPROX = re.compile(r"^approx(?:imately)?\.?(?= |$) *", re.IGNORECASE)
_AMOUNT_PAIR = re.compile(r"([^()]+?)(?: *\(([^()]+)\))?")
_CHARGE_CURRENCY = re.compile(r"\bYou['’]ll pay in ([A-Z]{3})\b")
_APPROX_NOTE = re.compile(r"\b([A-Z]{3}) prices are approx\b")


@dataclass(frozen=True, slots=True)
class DealPrice:
    total: Money
    charge_currency: str | None
    reward_applied: bool | None
    approximate: bool


@dataclass(frozen=True, slots=True)
class _RowPrice:
    primary: ParsedMoney
    equivalent: ParsedMoney | None
    approximate: bool

    @property
    def amounts(self) -> dict[str, Decimal]:
        results = {self.primary.currency: self.primary.amount}
        if self.equivalent is not None:
            results[self.equivalent.currency] = self.equivalent.amount
        return results


def _signed_text(value: str) -> str:
    return value[1:].lstrip() if value.startswith(("-", "−")) else value


def _amount(value: str, currency: str, *, reward: bool) -> ParsedMoney | None:
    value = value.strip()
    if reward:
        value = _signed_text(value)
    return parse_money(value, currency) if _MONEY_ONLY.fullmatch(value) else None


def _adjacent_amount(value: str) -> str | None:
    if value.startswith("(") and value.endswith(")"):
        value = value[1:-1].strip()
    return value if _MONEY_ONLY.fullmatch(_signed_text(value)) else None


def _row_price(
    lines: list[str], index: int, inline: str, currency: str, *, reward: bool,
) -> _RowPrice | None:
    following = iter(lines[index + 1:index + 5])
    value = inline or next(following, "")
    approx = _APPROX.match(value)
    if approx:
        value = value[approx.end():] or next(following, "")
    pair = _AMOUNT_PAIR.fullmatch(value)
    if pair is None:
        return None
    primary = _amount(pair[1], currency, reward=reward)
    if primary is None:
        return None

    alternative = pair[2]
    adjacent = _adjacent_amount(next(following, ""))
    if adjacent is not None:
        if alternative is not None or _adjacent_amount(next(following, "")) is not None:
            return None
        alternative = adjacent
    equivalent = _amount(alternative, currency, reward=reward) if alternative else None
    if alternative is not None and (equivalent is None or equivalent.currency == primary.currency):
        return None
    return _RowPrice(primary, equivalent, approx is not None)


def _price_section(lines: list[str]) -> tuple[int, int]:
    start = next((i + 1 for i, line in enumerate(lines) if line.casefold() in _BREAKDOWN), 0)
    end = next((i for i in range(start, len(lines)) if lines[i].casefold() == "continue"),
               len(lines))
    return start, end


def _included_reward(rows: dict[str, _RowPrice]) -> bool | None:
    charge, reward = rows.get("car rental charge"), rows.get("booking reward")
    if charge is None or reward is None:
        return None
    charge_amounts = charge.amounts
    reward_amounts = reward.amounts
    total_amounts = rows["total"].amounts
    shared_currencies = charge_amounts.keys() & reward_amounts.keys() & total_amounts.keys()
    if shared_currencies:
        return all(charge_amounts[code] - reward_amounts[code] == total_amounts[code]
                   for code in shared_currencies)
    return None


def parse_deal_price(lines: list[str], currency: str) -> DealPrice | None:
    """Read an explicitly displayed final total and its currency and reward evidence."""
    lines = [" ".join(line.split()) for line in lines if line.strip()]
    start, end = _price_section(lines)
    other_totals: list[_RowPrice] = []
    rows: dict[str, _RowPrice] = {}
    for index, line in enumerate(lines):
        match = _ROW.fullmatch(line)
        if match is None:
            continue
        label, tail = match[1].casefold(), match[2].strip()
        if tail and not tail.startswith(":") and _PRICE_START.match(tail) is None:
            continue
        if label == "car rental price":
            label = "car rental charge"
        elif label == "total rental price":
            label = "total"
        outside = index < start or index >= end
        if outside and label != "total":
            continue
        row = _row_price(lines, index, tail.removeprefix(":").strip(), currency,
                         reward=label == "booking reward")
        if row is None:
            return None
        if outside:
            other_totals.append(row)
            continue
        previous = rows.get(label)
        if previous is not None and (previous.primary != row.primary
                                     or (previous.equivalent is not None
                                         and row.equivalent is not None
                                         and previous.equivalent != row.equivalent)):
            return None
        if previous is not None:
            row = _RowPrice(row.primary, row.equivalent or previous.equivalent,
                            row.approximate or previous.approximate)
        rows[label] = row

    total = rows.get("total")
    if total is None or currency not in total.amounts:
        return None
    # A sticky footer can repeat the total. Never let it override or contradict the breakdown.
    for other in other_totals:
        if any(total.amounts.get(code) != value for code, value in other.amounts.items()):
            return None
    reward_applied = _included_reward(rows)
    if reward_applied is False:
        return None
    charges = {charge for line in lines for charge in _CHARGE_CURRENCY.findall(line)}
    if len(charges) > 1:
        return None
    charge_currency = next(iter(charges), total.primary.currency)
    if total.equivalent is not None and charge_currency not in total.amounts:
        return None
    approximate = (
        total.approximate
        or charge_currency != currency
        or total.primary.currency != currency
        or any(currency in _APPROX_NOTE.findall(line) for line in lines)
    )
    return DealPrice(Money(total.amounts[currency], currency),
                     charge_currency if charge_currency != currency else None,
                     reward_applied, approximate)
