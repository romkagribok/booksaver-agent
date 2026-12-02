"""Car-rental facts stored beside the generic booking columns (ADR-068)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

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
