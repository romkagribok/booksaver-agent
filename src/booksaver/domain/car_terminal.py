"""Conservative terminal classification for Booking.com car depot names."""

from __future__ import annotations

import re
from typing import Literal

_AIRPORT_DEPOT = re.compile(r"(?P<airport>.+ airport)(?: (?:t|terminal )(?P<code>[1-9][0-9]?))?")
_AMBIGUOUS_STEM = re.compile(r"\b(?:terminal|shuttle|shuttlebus|t ?[0-9]+)\b")


def _normalize(name: str) -> str:
    return " ".join(name.casefold().split())


def _airport_depot(name: str) -> tuple[str, str | None] | None:
    match = _AIRPORT_DEPOT.fullmatch(name)
    if match is None:
        return None
    airport = match["airport"]
    airport_name = airport.removesuffix(" airport")
    if not any(character.isalpha() for character in airport_name):
        return None
    if _AMBIGUOUS_STEM.search(airport_name):
        return None
    code = match["code"]
    return airport, f"T{code}" if code else None


def terminal_code(name: str) -> str | None:
    """Return the explicit terminal code of a named airport depot, when present."""
    depot = _airport_depot(_normalize(name))
    return depot[1] if depot is not None else None


def depot_relation(booked: str, offered: str) -> Literal["exact", "terminal", "different"]:
    """Classify the offered depot relative to the booked depot."""
    booked_name = _normalize(booked)
    offered_name = _normalize(offered)
    if booked_name == offered_name:
        return "exact"

    booked_depot = _airport_depot(booked_name)
    offered_depot = _airport_depot(offered_name)
    if booked_depot is None or offered_depot is None:
        return "different"

    booked_airport, _ = booked_depot
    offered_airport, offered_terminal = offered_depot
    if booked_airport == offered_airport and offered_terminal is not None:
        return "terminal"
    return "different"
