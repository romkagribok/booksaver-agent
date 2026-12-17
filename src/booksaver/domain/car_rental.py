"""Car-rental facts stored beside the generic booking columns (ADR-068)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .car_terminal import depot_relation
from .value_objects import Money

PAYMENT_TIMINGS = frozenset({"pay_now", "pay_at_pickup"})
TRANSMISSIONS = frozenset({"automatic", "manual"})


def _text(value: object, name: str, *, maximum: int = 200, required: bool = True) -> str:
    if not isinstance(value, str):
        raise ValueError(f"car {name} must be text")
    text = " ".join(value.split())
    if required and not text:
        raise ValueError(f"car {name} is required")
    if len(text) > maximum:
        raise ValueError(f"car {name} is too long")
    return text


@dataclass(frozen=True, slots=True)
class CarDepot:
    """A pick-up or drop-off point. Desk is Booking's location type, empty when not shown."""

    name: str
    city: str
    latitude: float
    longitude: float
    desk: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _text(self.name, "depot name"))
        object.__setattr__(self, "city", _text(self.city, "depot city"))
        object.__setattr__(self, "desk", _text(self.desk, "depot desk", required=False))
        for field_name, limit in (("latitude", 90.0), ("longitude", 180.0)):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"car depot {field_name} must be a number")
            if not -limit <= float(value) <= limit:
                raise ValueError(f"car depot {field_name} is out of range")
            object.__setattr__(self, field_name, float(value))


@dataclass(frozen=True, slots=True)
class CarFacts:
    pick_up: CarDepot
    drop_off: CarDepot
    pick_up_at: datetime
    drop_off_at: datetime
    supplier: str
    car_class: str
    model: str
    transmission: str
    payment: str
    inclusions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for moment in (self.pick_up_at, self.drop_off_at):
            if moment.tzinfo is None or moment.utcoffset() is None:
                raise ValueError("car rental times must carry their local offset")
        if self.drop_off_at <= self.pick_up_at:
            raise ValueError("car drop-off must be after pick-up")
        object.__setattr__(self, "supplier", _text(self.supplier, "supplier"))
        object.__setattr__(self, "car_class", _text(self.car_class, "class"))
        object.__setattr__(self, "model", _text(self.model, "model"))
        if self.transmission not in TRANSMISSIONS:
            raise ValueError("car transmission must be automatic or manual")
        if self.payment not in PAYMENT_TIMINGS:
            raise ValueError("car payment timing must be pay_now or pay_at_pickup")
        object.__setattr__(
            self,
            "inclusions",
            tuple(sorted({_text(item, "inclusion") for item in self.inclusions})),
        )

    def to_json(self) -> str:
        def depot(value: CarDepot) -> dict[str, Any]:
            return {"name": value.name, "city": value.city, "desk": value.desk,
                    "latitude": value.latitude, "longitude": value.longitude}

        return json.dumps({
            "pick_up": depot(self.pick_up), "drop_off": depot(self.drop_off),
            "pick_up_at": self.pick_up_at.isoformat(), "drop_off_at": self.drop_off_at.isoformat(),
            "supplier": self.supplier, "car_class": self.car_class, "model": self.model,
            "transmission": self.transmission, "payment": self.payment,
            "inclusions": list(self.inclusions),
        }, sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_json(cls, raw: str) -> CarFacts:
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("car facts must be an object")
            inclusions = data.get("inclusions", [])
            if not isinstance(inclusions, list):
                raise ValueError("car inclusions must be a list")
            return cls(
                pick_up=CarDepot(**data["pick_up"]),
                drop_off=CarDepot(**data["drop_off"]),
                pick_up_at=datetime.fromisoformat(data["pick_up_at"]),
                drop_off_at=datetime.fromisoformat(data["drop_off_at"]),
                supplier=data["supplier"],
                car_class=data["car_class"],
                model=data["model"],
                transmission=data["transmission"],
                payment=data["payment"],
                inclusions=tuple(inclusions),
            )
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise ValueError("car facts are malformed") from exc

    @property
    def label(self) -> str:
        """Short user-facing name: "Budget · Premium (Alfa Romeo Stelvio or similar)"."""
        return f"{self.supplier} · {self.car_class} ({self.model} or similar)"


@dataclass(frozen=True, slots=True)
class CarOffer:
    """What a search card and its deal page show for one offered rental (ADR-070)."""

    supplier: str
    pick_up_name: str
    drop_off_name: str
    pick_up_local: tuple[int, int, int, int]  # month, day, hour, minute as shown on the deal page
    drop_off_local: tuple[int, int, int, int]
    transmission: str
    desk: str  # desk_kind() of the deal page: "terminal", "shuttle" or "unknown"
    unlimited_mileage: bool
    free_cancellation: bool
    payment: str
    inclusions: tuple[str, ...] = ()


def desk_kind(text: str) -> str:
    """Booking's pick-up desk wording, reduced to the two kinds both pages state."""
    folded = text.casefold()
    if "shuttle" in folded:
        return "shuttle"
    if "terminal" in folded:
        return "terminal"
    return "unknown"


def _same(left: str, right: str) -> bool:
    return " ".join(left.casefold().split()) == " ".join(right.casefold().split())


def _local(moment: datetime) -> tuple[int, int, int, int]:
    return (moment.month, moment.day, moment.hour, moment.minute)


def car_offer_rejections(booked: CarFacts, offer: CarOffer) -> tuple[str, ...]:
    """Every car rule an offer fails, in stable order; empty means equivalent (class aside).

    The car class (same or better) is judged by Jev separately; price and currency by the
    existing offer gates.
    """
    reasons: list[str] = []
    if not _same(offer.supplier, booked.supplier):
        reasons.append("supplier")
    if not _same(offer.pick_up_name, booked.pick_up.name):
        reasons.append("pick_up_depot")
    if not _same(offer.drop_off_name, booked.drop_off.name):
        reasons.append("drop_off_depot")
    # The same desk must be shown, not merely no different one: unknown on either side rejects.
    if offer.desk == "unknown" or offer.desk != desk_kind(booked.pick_up.desk):
        reasons.append("desk_type")
    if offer.pick_up_local != _local(booked.pick_up_at):
        reasons.append("pick_up_time")
    if offer.drop_off_local != _local(booked.drop_off_at):
        reasons.append("drop_off_time")
    if offer.transmission != booked.transmission:
        reasons.append("transmission")
    # The reservation page does not state mileage, so only unlimited is surely no worse.
    if not offer.unlimited_mileage:
        reasons.append("mileage")
    offered = {" ".join(item.casefold().split()) for item in offer.inclusions}
    if any(" ".join(item.casefold().split()) not in offered for item in booked.inclusions):
        reasons.append("inclusions")
    if not offer.free_cancellation:
        reasons.append("free_cancellation")
    if offer.payment != booked.payment:
        reasons.append("payment")
    return tuple(reasons)


@dataclass(frozen=True, slots=True)
class CarQuote:
    """Transient evidence from the deal page, never a persisted booking."""

    terms: CarOffer
    reward_applied: bool | None
    approximate: bool
    charge_currency: str | None


@dataclass(frozen=True, slots=True)
class CarAlternative:
    label: str
    total: Money
    quote: CarQuote


def is_terminal_alternative(booked: CarFacts, offer: CarOffer) -> bool:
    """Only depot differences can be relaxed, and never for a shuttle pickup."""
    reasons = car_offer_rejections(booked, offer)
    return (
        bool(reasons)
        and offer.desk == "terminal"
        and set(reasons) <= {"pick_up_depot", "drop_off_depot"}
        and depot_relation(booked.pick_up.name, offer.pick_up_name) != "different"
        and depot_relation(booked.drop_off.name, offer.drop_off_name) != "different"
    )


@dataclass(frozen=True, slots=True)
class CarDecision:
    """One anonymous card in snapshot order. No labels, URLs, page text or model output."""

    price: Money | None = None
    depot: str | None = None
    class_verdict: str | None = None
    reasons: tuple[str, ...] = ()
    total: Money | None = None
    reward_applied: bool | None = None
    pickup_terminal: str | None = None
    return_terminal: str | None = None
    outcome: str = "unparsed"

    @property
    def inconclusive(self) -> bool:
        """An unread or skipped candidate cannot prove that a strict deal disappeared."""
        return self.outcome in {"unparsed", "unread", "class_limit", "deal_limit"} or (
            self.class_verdict in {"disagree", "low_confidence"}
        )
