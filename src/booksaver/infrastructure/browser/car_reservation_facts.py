"""Code-owned car-rental facts from the trip page's Apollo cache and the reservation page.

No model reads these pages (ADR-068): every fact below comes from structured JSON or a fixed
label, and an unrecognised page yields no car facts rather than a guess.
"""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from ...domain.car_rental import CarDepot, CarFacts

# Reads CarReservation nodes, refs resolved, from the trip page's Apollo stores.
APOLLO_CARS_JS = r"""(() => {
 const out = [];
 let bytes = 0, work = 0;
 for (const s of document.querySelectorAll('script[data-capla-store-data="apollo"]')) {
  bytes += s.textContent.length;
  if (bytes > 2000000 || ++work > 50000) return null;
  let data; try { data = JSON.parse(s.textContent); } catch (e) { return null; }
  if (!data || typeof data !== 'object') return null;
  const stores = [data, ...Object.values(data || {}).filter(v => v && typeof v === 'object')];
  for (const store of stores) {
   // Project only fields consumed by the parser. Avoid expanding unrelated references.
   const fields = (node, names) => {
    for (let depth = 0; depth < 6 && typeof node?.__ref === 'string'; depth++) {
     if (!Object.hasOwn(store, node.__ref)) return null;
     node = store[node.__ref];
    }
    if (!node || typeof node !== 'object' || node.__ref) return null;
    const copy = {};
    for (const k of names) {
     const v = node[k];
     if (typeof v === 'string' && v.length > 4000) throw new Error('cache limit');
     if (typeof v === 'string' || typeof v === 'number') copy[k] = v;
    }
    return copy;
   };
   for (const key of Object.keys(store)) {
    if (++work > 50000) return null;
    const node = store[key];
    if (node && typeof node === 'object' && node.__typename === 'CarReservation') {
     if (out.length >= 25) return null;
     try {
      const car = fields(node, ['__typename','bookingUrl','reservationStatus',
                                'startDateTime','endDateTime']);
      car.price = fields(node.price, ['amount','currency']);
      car.product = fields(node.product, ['supplier','carClass','name']);
      for (const k of ['pickUpLocation','dropOffLocation'])
       car[k] = fields(node[k], ['city','latitude','longitude']);
      out.push(car);
     } catch (_) { return null; }
    }
   }
  }
 }
 return out;
})()"""

_BOOKING_URL = re.compile(r"/my-booking/([0-9]{4,24})")
_CANCELLED_HEADING = re.compile(
    r"Your (?:booking|reservation|car rental(?: booking)?) (?:is|has been) cancel(?:led|ed)[.!]?",
    re.I,
)
CANCELLED_CAR_STATUSES = ("CANCELLED", "CANCELED")
_DEADLINE = re.compile(
    r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day, ([A-Z][a-z]+ [0-9]{1,2}, [0-9]{4}) · "
    r"[0-9]{1,2}:[0-9]{2} [AP]M"
)


def car_booking_link(url: str) -> bool:
    """Recognize the observed car-booking route for counting, never navigation authority."""
    try:
        parsed = urlsplit(url)
        query = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=2)
        return bool(
            parsed.scheme == "https"
            and parsed.hostname == "cars.booking.com"
            and parsed.username is None
            and parsed.password is None
            and parsed.port is None
            and not parsed.fragment
            and re.fullmatch(r"/my-booking/[0-9]+", parsed.path)
            and (not query or len(query) == 1 and query[0][0] == "preflang")
        )
    except ValueError:
        return False


def car_booking_id(url: str) -> str | None:
    if not car_booking_link(url):
        return None
    match = _BOOKING_URL.fullmatch(urlsplit(url).path)
    return match[1] if match else None


def apollo_cars_by_id(
    nodes: object, *, conflicts: set[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Index CarReservation nodes by the id in their ``bookingUrl``."""
    if not isinstance(nodes, list) or len(nodes) > 25:
        return {}
    indexed: dict[str, dict[str, Any]] = {}
    conflicting = conflicts if conflicts is not None else set()
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("bookingUrl"), str):
            continue
        booking_id = car_booking_id(node["bookingUrl"])
        if booking_id is None or booking_id in conflicting:
            continue
        previous = indexed.get(booking_id)
        if previous is not None and previous != node:
            conflicting.add(booking_id)
            del indexed[booking_id]
            continue
        indexed[booking_id] = node
    return indexed


def _lines(text: str) -> list[str]:
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


def _after(lines: list[str], label: str) -> str | None:
    if lines.count(label) != 1 or lines.index(label) + 1 >= len(lines):
        return None
    return lines[lines.index(label) + 1]


def _depot(location: object, name: str | None, desk: str = "") -> CarDepot | None:
    if not isinstance(location, dict) or not name:
        return None
    try:
        return CarDepot(name=name, city=str(location.get("city") or ""), desk=desk,
                        latitude=location.get("latitude"),  # type: ignore[arg-type]
                        longitude=location.get("longitude"))  # type: ignore[arg-type]
    except ValueError:
        return None


def _inclusions(lines: list[str]) -> tuple[str, ...]:
    found: list[str] = []
    for line in lines:
        if line.startswith("Price includes "):
            found += [part.strip() for part in
                      re.split(r",| and ", line.removeprefix("Price includes ")) if part.strip()]
    return tuple(found)


def parse_car_reservation(
    text: str, apollo: dict[str, Any], *, url: str, observed_at: datetime,
    cancelled_header: bool = False,
) -> dict[str, str] | None:
    """Read a confirmed rental or a positively identified cancellation (ADR-049/068).

    Facts that cannot be read leave ``car_facts`` unknown, so the rental is stored ineligible.
    """
    booking_id = car_booking_id(url)
    lines = _lines(text)
    node_url = apollo.get("bookingUrl")
    if (booking_id is None or not isinstance(node_url, str)
            or car_booking_id(node_url) != booking_id):
        return None
    number = _after(lines, "Booking number")
    if number is None or not re.fullmatch(r"[0-9]{6,20}", number):
        return None
    status = apollo.get("reservationStatus")
    headings = sum(bool(_CANCELLED_HEADING.fullmatch(line)) for line in lines)
    reference = f"https://cars.booking.com/my-booking/{booking_id}"
    if cancelled_header or headings:
        identity_labels = [
            line for line in lines
            if line.partition(":")[0].strip().casefold() in {
                "booking number", "confirmation number",
            }
        ]
        if (not cancelled_header or headings != 1 or status not in CANCELLED_CAR_STATUSES
                or identity_labels != ["Booking number"]
                or any(line.casefold().rstrip(".!") in {
                    "confirmed", "upcoming", "in progress", "completed",
                    "your booking is confirmed", "your reservation is confirmed",
                    "your car rental is confirmed", "your car rental booking is confirmed",
                } for line in lines)):
            return None
        # The route id and the visible booking number are different identifiers.
        # Do not replace saved terms with values from a cancelled reservation.
        return {
            "remote_id": number, "confirmation_id": number, "identity_evidence": "complete",
            "completeness": "incomplete", "scope": "cancelled", "lifecycle": "cancelled",
            "product_type": "car", "property_reference": reference,
        }
    if (status != "CONFIRMED" or lines.count("Your car rental booking") != 1
            or "Confirmed" not in lines
            or any(line.casefold().rstrip(".!") in {"cancelled", "canceled"} for line in lines)):
        return None
    raw_price, raw_product = apollo.get("price"), apollo.get("product")
    price: dict[str, Any] = raw_price if isinstance(raw_price, dict) else {}
    product: dict[str, Any] = raw_product if isinstance(raw_product, dict) else {}
    payload = {
        "remote_id": number, "confirmation_id": number, "identity_evidence": "complete",
        "completeness": "incomplete", "scope": "unknown", "lifecycle": "unknown",
        "product_type": "car", "car_facts": "unknown",
        "property_name": str(product.get("supplier") or "unknown"),
        "property_reference": reference,
        "room_type": str(product.get("carClass") or "unknown"),
    }
    try:
        amount = Decimal(str(price.get("amount")))
        currency = str(price.get("currency") or "")
        if amount.is_finite() and amount > 0 and re.fullmatch(r"[A-Z]{3}", currency):
            payload.update(
                {"booked_total": str(amount), "currency": currency, "all_in": "explicit"})
    except InvalidOperation:
        pass
    deadline_line = _after(lines, "Full refund if you cancel before:")
    deadline = _DEADLINE.fullmatch(deadline_line or "")
    if deadline is not None:
        try:
            refund_date = datetime.strptime(deadline[1], "%B %d, %Y").date()
        except ValueError:
            pass  # An impossible calendar date cannot establish refundability.
        else:
            payload.update({
                "refundability": "explicit_refundable",
                "refundability_text": f"Full refund if you cancel before: {deadline_line}",
                "refund_deadline": refund_date.isoformat(),
            })
    try:
        pick_up_at = datetime.fromisoformat(str(apollo.get("startDateTime")))
        drop_off_at = datetime.fromisoformat(str(apollo.get("endDateTime")))
    except ValueError:
        return payload
    if pick_up_at.tzinfo is None or drop_off_at.tzinfo is None or drop_off_at <= pick_up_at:
        return payload
    lifecycle = ("completed" if drop_off_at <= observed_at
                 else "current" if pick_up_at <= observed_at else "upcoming")
    payload.update(
        {"lifecycle": lifecycle, "scope": "past" if lifecycle == "completed" else "upcoming"})
    # shortcut: a same-day rental keeps unknown dates (not monitored); upgrade if users need it.
    if pick_up_at.date() < drop_off_at.date():
        payload.update({
            "check_in": pick_up_at.date().isoformat(), "check_out": drop_off_at.date().isoformat(),
        })
    supplier = next((line.removeprefix("Supplied by ") for line in lines
                     if line.startswith("Supplied by ")), None)
    label = "Pick-up and drop-off"
    sections = lines[lines.index(label):] if label in lines else []
    pick_name = sections[2] if len(sections) > 2 else None
    drop_index = next(
        (i for i, line in enumerate(sections) if line == "View pick-up instructions"), None)
    drop_name = None
    if drop_index is not None:
        rest = [line for line in sections[drop_index + 1:]
                if not re.fullmatch(r"[0-9]+ days?", line)]
        drop_name = rest[1] if len(rest) > 1 else None
    head = lines[:lines.index(label)] if sections else lines
    desk = ""
    if pick_name in head:
        position = head.index(pick_name) + 1
        following = head[position] if position < len(head) else ""
        if not following.startswith(("Price includes ", "Supplied by ")):
            desk = following
    transmission = next(
        (line.casefold() for line in head if line in {"Automatic", "Manual"}), None)
    payment = {"Pay now": "pay_now", "Pay at pick-up": "pay_at_pickup"}.get(
        _after(lines, "Car price breakdown") or "")
    pick_up = _depot(apollo.get("pickUpLocation"), pick_name, desk)
    drop_off = _depot(apollo.get("dropOffLocation"), drop_name)
    if (supplier is None or supplier.casefold() != payload["property_name"].casefold()
            or pick_up is None or drop_off is None or transmission is None or payment is None):
        return payload
    try:
        facts = CarFacts(
            pick_up=pick_up, drop_off=drop_off, pick_up_at=pick_up_at, drop_off_at=drop_off_at,
            supplier=supplier, car_class=payload["room_type"], model=str(product.get("name") or ""),
            transmission=transmission, payment=payment, inclusions=_inclusions(head),
        )
    except ValueError:
        return payload
    payload["car_facts"] = facts.to_json()
    return payload
