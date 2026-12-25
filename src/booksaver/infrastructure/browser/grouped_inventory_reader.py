"""Bounded grouped-trip traversal inside the existing authenticated inventory episode.

Only fresh rendered anchors can be followed. This reader never declares all history complete,
exports a session, changes a remote reservation, or logs page contents.
Separate code-owned Active coverage can authorize local retirement under ADR049.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .car_reservation_facts import (
    APOLLO_CARS_JS,
    CANCELLED_CAR_STATUSES,
    apollo_cars_by_id,
    car_booking_id,
    car_booking_link,
    parse_car_reservation,
)
from .inventory_confirmation_facts import (
    parse_cancelled_confirmation,
    parse_confirmation_facts,
)
from .inventory_link_resolution import (
    ResolvedInventoryLink,
    resolve_rendered_confirmation_view,
    resolve_rendered_inventory_link,
)
from .inventory_root_coverage import TRIP_REFERENCE, verified_active_trip_urls
from .inventory_traversal import InventoryTraversal, inventory_page_kind

logger = logging.getLogger(__name__)
_ACTIVE_CARD_STATUSES = frozenset({"Confirmed", "Upcoming", "In progress"})
_INACTIVE_CARD_STATUSES = frozenset({"Completed", "Canceled", "Cancelled"})


_READ = """(() => {
 const visible = e => e.isConnected && e.getClientRects().length > 0 &&
   getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility === 'visible';
 const text = document.body.innerText;
 const anchors = Array.from(document.querySelectorAll('a[href]')).filter(visible);
 const bookingCount = anchor => {
   const counts = new Set(Array.from(anchor.querySelectorAll('*')).filter(visible).map(e =>
     e.textContent.trim().match(/^([1-9][0-9]?)\\s*bookings?$/))
     .filter(Boolean).map(m => Number(m[1])));
   return counts.size === 1 ? Array.from(counts)[0] : null;
 };
 const links = anchors.map(a=>({url:a.href,text:a.innerText.trim(),
                              booking_count:bookingCount(a)}));
 // Bind the property link to its actual DOM position inside this confirmation header.
 // A heading can contain icon markup that splits its text across several text nodes.
 const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6'))
   .filter(visible);
 const exactHeading = label => {
   const matches = headings.filter(e => e.textContent.trim() === label);
   return matches.length === 1 ? matches[0] : null;
 };
 const confirmed = exactHeading('Your stay is confirmed');
 const checkin = exactHeading('Check-in');
 const cancellation = location.hostname === 'cars.booking.com'
   ? /^Your (?:booking|reservation|car rental(?: booking)?) (?:is|has been) cancel(?:led|ed)[.!]?$/i
   : /^Your (?:stay|booking|reservation) (?:is|has been) cancel(?:led|ed)[.!]?$/i;
 // The current rental page says "Your booking has been cancelled" outside any heading; the
 // parser still requires that sentence and Booking.com's own cancelled status.
 const cancelledCar = e => location.hostname === 'cars.booking.com' &&
   /^Your cancel(?:led|ed) booking details$/i.test(e.textContent.trim());
 const cancelledHeaders = headings.filter(e =>
   cancellation.test(e.textContent.trim()) || cancelledCar(e));
 const cancelledHeader = cancelledHeaders.length === 1 && !confirmed;
 const follows = (left, right) => Boolean(left.compareDocumentPosition(right) &
                                        Node.DOCUMENT_POSITION_FOLLOWING);
 const hotels = confirmed && checkin ? anchors.filter(a=>
   new URL(a.href).pathname.startsWith('/hotel/') && a.innerText.trim() &&
   follows(confirmed, a) && follows(a, checkin))
   .map(a=>({url:a.href,text:a.innerText.trim()})) : [];
 // Explicit accessible totals or a qualified terminal page cache prove root exhaustion.
 // Stable links, page bottom, and missing Next controls alone never establish completeness.
 let activeRootTotal = null;
 let activeRootUrls = [];
 let activeRootEvidence = null;
 const activeTabs = Array.from(document.querySelectorAll('[role="tab"][aria-selected="true"]'))
   .filter(e => visible(e) && e.textContent.trim() === 'Active');
 if (activeTabs.length === 1) {
   const panel = document.getElementById(activeTabs[0].getAttribute('aria-controls') || '');
   const lists = panel ? Array.from(panel.querySelectorAll('[role="list"]')).filter(visible) : [];
   // Booking.com's page-owned Active query supplies an explicit terminal token. Read only
   // this bounded inventory cache; never send script data to the model or execute it.
   const stores = Array.from(document.querySelectorAll(
     'script[type="application/json"][data-capla-store-data="apollo"]')).filter(e =>
       /^b-trips-frontend-trip-xp-mfe[A-Za-z0-9]+$/.test(
         e.getAttribute('data-capla-namespace') || ''));
   if (panel && visible(panel) && panel.getAttribute('role') === 'tabpanel' &&
       document.querySelectorAll('#mytrips-mfe').length === 1 && stores.length === 1 &&
       stores[0].textContent.length <= 500000 &&
       !panel.querySelector('[aria-busy="true"],[role="progressbar"]') &&
       !Array.from(panel.querySelectorAll('button,a[rel="next"]')).some(e =>
         visible(e) && !e.disabled && e.getAttribute('aria-disabled') !== 'true')) {
     try {
       const cache = JSON.parse(stores[0].textContent);
       const queries = cache.ROOT_QUERY?.tripsQueries;
       const pages = Object.entries(queries || {}).filter(([key]) => key !== '__typename');
       const refs = pages.length === 1 ? pages[0][1]?.trips : null;
       // Historical cache records do not belong to this Active query. Copy only its
       // bounded references; the verifier independently validates scope and every ref.
       if (Array.isArray(refs) && refs.length <= 25 && refs.every(ref =>
           typeof ref?.__ref === 'string' &&
           /^""" + TRIP_REFERENCE + """$/.test(ref.__ref))) {
         const keys = refs.map(ref => ref.__ref);
         const store = {ROOT_QUERY: {
           __typename: cache.ROOT_QUERY?.__typename,
           tripsQueries: cache.ROOT_QUERY?.tripsQueries
         }};
         for (const key of keys) {
           const trip = cache[key];
           store[key] = {__typename:trip.__typename,id:trip.id,
             numberOfReservations:trip.numberOfReservations,
             numberOfNonCancelledReservations:trip.numberOfNonCancelledReservations,
             canceled:trip.canceled};
         }
         activeRootEvidence = {selected_active:true,store,
           links:Array.from(panel.querySelectorAll('a[href]')).filter(visible).map(a =>
             ({url:a.href,booking_count:bookingCount(a)}))};
       }
     } catch (_) { /* Unsupported cache leaves coverage incomplete. */ }
   }
   const emptyText = panel ? panel.innerText.replaceAll('’', "'")
     .replace(/\\s+/g, ' ').toLowerCase() : '';
   if (panel && visible(panel) &&
       emptyText.includes("you haven't started any trips yet.") &&
       emptyText.includes("once you make a booking, it'll appear here.") &&
       !panel.querySelector('a[href*="trip_id="],a[href*="confirmation"],' +
         '[aria-busy="true"],[role="progressbar"]') &&
       !Array.from(panel.querySelectorAll('button,a[rel="next"]')).some(e =>
         visible(e) && !e.disabled && e.getAttribute('aria-disabled') !== 'true')) {
     activeRootTotal = 0;
   }
   if (lists.length === 1 && !panel.querySelector('[aria-busy="true"],[role="progressbar"]')) {
     const items = Array.from(lists[0].children).filter(e => e.getAttribute('role') === 'listitem');
     const sizes = items.map(e => Number(e.getAttribute('aria-setsize')));
     const positions = items.map(e => Number(e.getAttribute('aria-posinset'))).sort((a,b)=>a-b);
     const pending = Array.from(panel.querySelectorAll('button,a[rel="next"]')).some(e =>
       visible(e) && !e.disabled && e.getAttribute('aria-disabled') !== 'true');
     if (!pending && items.length === lists[0].children.length &&
         items.length > 0 && items.length <= 25 && items.every(visible) &&
         sizes.every(n => n === items.length) && positions.every((n,i) => n === i+1) &&
         items.every(e => e.querySelectorAll('a[href*="trip_id="]').length === 1)) {
       activeRootTotal = items.length;
       activeRootUrls = items.map(e => e.querySelector('a[href*="trip_id="]').href);
     }
   }
 }
 return JSON.stringify({url:location.href,text:text.slice(0,60001),
   activeRootTotal,activeRootUrls,activeRootEvidence,cancelledHeader,cars:null,
   links:links.slice(0,251),hotels:hotels.slice(0,11)});
})()"""
# One JS evaluation binds the nodes to the rendered membership and location.
_READ_WITH_CARS = _READ.replace("cars:null", "cars:" + APOLLO_CARS_JS)


@dataclass(frozen=True, slots=True)
class RenderedLink:
    url: str = field(repr=False)
    text: str = field(repr=False)
    booking_count: int | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class InventorySnapshot:
    url: str = field(repr=False)
    text: str = field(repr=False)
    links: tuple[RenderedLink, ...] = field(repr=False)
    hotel_anchors: tuple[tuple[str, str], ...] = field(repr=False)
    active_root_total: int | None = field(default=None, repr=False)
    cancelled_header: bool = field(default=False, repr=False)
    active_root_urls: tuple[str, ...] = field(default=(), repr=False)
    root_exhaustion: str = field(default="verified_total", repr=False)
    car_nodes: list[dict[str, Any]] | None = field(default=None, repr=False)


async def read_inventory_snapshot(
    session: Any, *, car_trip: str | None = None,
) -> InventorySnapshot | None:
    try:
        async with asyncio.timeout(5):
            target = session.agent_focus_target_id
            if not isinstance(target, str) or not target:
                return None
            source = await session.get_current_page_url()
            if (
                inventory_page_kind(source) is None
                or (car_trip is not None and (
                    inventory_page_kind(source) != "trip"
                    or InventoryTraversal._key(source) != InventoryTraversal._key(car_trip)
                ))
                or session.agent_focus_target_id != target
                or len(session.get_page_targets()) != 1
            ):
                return None
            pooled = await session.get_or_create_cdp_session(target, focus=False)
            sid = getattr(pooled, "session_id", None)
            if (
                getattr(pooled, "target_id", None) != target
                or not isinstance(sid, str)
                or not sid
                or await session.get_current_page_url() != source
                or session.agent_focus_target_id != target
                or len(session.get_page_targets()) != 1
            ):
                return None
            raw = await pooled.cdp_client.send.Runtime.evaluate(
                params={"expression": _READ_WITH_CARS if car_trip else _READ,
                        "returnByValue": True},
                session_id=sid,
            )
            encoded = raw.get("result", {}).get("value")
            if not isinstance(encoded, str) or len(encoded) > 1_100_000:
                return None
            value = json.loads(encoded)
            if not isinstance(value, dict) or value.get("url") != source:
                return None
            body, links, hotels = value.get("text"), value.get("links"), value.get("hotels")
            if not isinstance(body, str) or len(body) > 60_000:
                return None
            if not isinstance(links, list) or len(links) > 250:
                return None
            if not isinstance(hotels, list) or len(hotels) > 10:
                return None
            for item in links + hotels:
                if not isinstance(item, dict) or any(
                    not isinstance(item.get(key), str) or len(item[key]) > limit
                    for key, limit in (("url", 4_000), ("text", 8_000))
                ):
                    return None
            if any(item.get("booking_count") is not None and (
                type(item["booking_count"]) is not int or not 1 <= item["booking_count"] <= 99
            ) for item in links):
                return None
            if (
                await session.get_current_page_url() != source
                or pooled.target_id != target or pooled.session_id != sid
                or session.agent_focus_target_id != target
                or len(session.get_page_targets()) != 1
            ):
                return None
            cancelled_header = value.get("cancelledHeader", False)
            if type(cancelled_header) is not bool:
                return None
            total = value.get("activeRootTotal")
            if total is not None and (type(total) is not int or not 0 <= total <= 25):
                return None
            root_urls = value.get("activeRootUrls", [])
            if (not isinstance(root_urls, list) or len(root_urls) > 25
                or any(not isinstance(url, str) or len(url) > 4_000 for url in root_urls)):
                return None
            exhaustion = "verified_total"
            verified_urls = verified_active_trip_urls(value.get("activeRootEvidence"))
            if verified_urls is not None:
                # The rendered explicit empty state remains required for zero-trip authority.
                if verified_urls or total == 0:
                    if total is not None and (total != len(verified_urls)
                            or set(root_urls) != set(verified_urls)):
                        return None
                    total, root_urls = len(verified_urls), list(verified_urls)
                    exhaustion = "verified_terminal"
            nodes = value.get("cars") if car_trip else None
            if not isinstance(nodes, list) or len(nodes) > 25 or any(
                not isinstance(node, dict) or node.get("__typename") != "CarReservation"
                or not isinstance(node.get("bookingUrl"), str)
                or car_booking_id(node["bookingUrl"]) is None for node in nodes
            ):
                nodes = None
            return InventorySnapshot(
                source,
                body,
                tuple(RenderedLink(x["url"], x["text"], x.get("booking_count")) for x in links),
                tuple((x["text"], x["url"]) for x in hotels),
                total,
                cancelled_header,
                tuple(root_urls),
                exhaustion,
                nodes,
            )
    except Exception:
        return None


@dataclass(slots=True)
class GroupedInventoryRead:
    reservations: list[dict[str, str]] = field(default_factory=list, repr=False)
    cancelled_confirmation_ids: set[str] = field(default_factory=set, repr=False)
    active_coverage_complete: bool = False
    root_exhaustion: str = "verified_total"
    root_detail_count: int | None = None
    trip_groups: int = 0
    trips_visited: int = 0
    verified_trip_counts: int = 0
    details_observed: int = 0
    inactive_skipped: int = 0
    nonhotel_skipped: int = 0
    auxiliary_links_skipped: int = 0
    unresolved: int = 0
    desktop_view_used: bool = False
    # Fixed "fact:reason" codes from the confirmation parser; never page text or identifiers.
    unknown_facts: dict[str, int] = field(default_factory=dict)

    def diagnostic(self) -> dict[str, int | bool | None | dict[str, int]]:
        return {
            "root_detail_count": self.root_detail_count,
            "active_coverage_complete": self.active_coverage_complete,
            "trip_groups": self.trip_groups,
            "trips_visited": self.trips_visited,
            "verified_trip_counts": self.verified_trip_counts,
            "details_observed": self.details_observed,
            "inactive_skipped": self.inactive_skipped,
            "cancelled_observed": len(self.cancelled_confirmation_ids),
            "nonhotel_skipped": self.nonhotel_skipped,
            "auxiliary_links_skipped": self.auxiliary_links_skipped,
            "unresolved": self.unresolved,
            "desktop_view_used": self.desktop_view_used,
            "parsed_reservations": len(self.reservations),
            "unknown_facts": dict(sorted(self.unknown_facts.items())),
        }


class GroupedInventoryReader:
    """One finite worklist; callbacks retain the host's meter, deadline and safety authority."""

    def __init__(
        self,
        session: Any,
        *,
        navigate: Callable[[ResolvedInventoryLink], Awaitable[None]],
        back: Callable[[str, str], Awaitable[bool]],
        check: Callable[[], Awaitable[None]],
        observed_at: datetime,
        result: GroupedInventoryRead,
        refresh_root: Callable[[str], Awaitable[bool]] | None = None,
        assist: Callable[[str, dict[str, str], dict[str, str]], Awaitable[None]] | None = None,
        classify: Callable[[list[list[str]]], Awaitable[list[str | None] | None]] | None = None,
    ) -> None:
        self.session = session
        self.assist = assist
        self.classify = classify
        self.navigate = navigate
        self.back = back
        self.check = check
        self.observed_at = observed_at
        self.result = result
        self.refresh_root = refresh_root
        self.last_snapshot: InventorySnapshot | None = None
        self.dispatched_url: str | None = None
        self.car_retries_left = 3

    async def snapshot(self) -> InventorySnapshot | None:
        await self.check()
        snapshot = await read_inventory_snapshot(self.session)
        await self.check()
        return snapshot

    async def follow(self, target: str, *, parent: str, desktop: bool = False) -> bool:
        self.last_snapshot = None
        self.dispatched_url = None
        await self.check()
        resolver = (
            resolve_rendered_confirmation_view if desktop else resolve_rendered_inventory_link
        )
        resolved = None
        # A history return can expose the parent shell before its cards finish rendering.
        # Retry only fresh passive resolution, never a stale URL replay or a second episode.
        for attempt in range(3):
            source = await self.session.get_current_page_url()
            if not self.same_page(source, parent):
                return False
            resolved = await resolver(
                self.session,
                source_url=source,
                observed_target_url=target,
            )
            await self.check()
            if resolved is not None:
                break
            if attempt < 2:
                await asyncio.sleep(0.4)
        if resolved is None:
            return False
        # Sticky before dispatch: an interrupted navigation may already have set cookies.
        self.result.desktop_view_used |= desktop
        await self.navigate(resolved)
        self.dispatched_url = resolved.target_url
        previous_facts: dict[str, str] | None = None
        for _ in range(20):
            await asyncio.sleep(0.2)
            current = await self.snapshot()
            if (
                current
                and self.same_page(current.url, resolved.target_url)
                and self.ready(current, desktop=desktop)
            ):
                if not desktop:
                    self.last_snapshot = current
                    return True
                # Wait for actual identity/header values, then stable extracted facts.
                # Whole-body equality waits on unrelated menus and promotional content.
                cancelled = self.cancelled_facts(current)
                if cancelled is not None:
                    if cancelled == previous_facts:
                        self.last_snapshot = current
                        return True
                    previous_facts = cancelled
                    continue
                facts = parse_confirmation_facts(
                    current.text, current.hotel_anchors, observed_at=self.observed_at,
                )
                if facts is not None and all(facts.get(key) not in {None, "", "unknown"}
                        for key in ("confirmation_id", "property_name", "property_reference",
                                    "check_in", "check_out")):
                    if facts == previous_facts:
                        self.last_snapshot = current
                        return True
                    previous_facts = facts
                else:
                    previous_facts = None
            else:
                previous_facts = None
        return False

    @staticmethod
    def cancelled_facts(snapshot: InventorySnapshot) -> dict[str, str] | None:
        return parse_cancelled_confirmation(snapshot.text) if snapshot.cancelled_header else None

    @staticmethod
    def ready(snapshot: InventorySnapshot, *, desktop: bool) -> bool:
        if inventory_page_kind(snapshot.url) == "car_detail" and snapshot.cancelled_header:
            return "Booking number" in snapshot.text
        if GroupedInventoryReader.cancelled_facts(snapshot) is not None:
            return True
        if len(snapshot.text) <= 100:
            return False
        if inventory_page_kind(snapshot.url) == "car_detail":
            return all(label in snapshot.text for label in (
                "Booking number", "Pick-up and drop-off", "Car price breakdown"))
        if inventory_page_kind(snapshot.url) != "reservation_detail":
            return True
        if "Confirmation number" not in snapshot.text:
            return False
        full_details = all(
            label in snapshot.text for label in ("Booking Details", "Your room details", "Price")
        )
        return (
            full_details and len(snapshot.hotel_anchors) == 1
            if desktop
            else (
                full_details
                or any(link.text.strip() == "Desktop version" for link in snapshot.links)
            )
        )

    @staticmethod
    def same_page(left: str, right: str) -> bool:
        return inventory_page_kind(left) is not None and InventoryTraversal._key(
            left
        ) == InventoryTraversal._key(right)

    async def return_to(
        self, target: str, *, group: InventorySnapshot | None = None,
        expected_detail: str | None = None,
    ) -> bool:
        """Restore an observed parent once, then wait passively for its cards."""
        await self.check()
        source = await self.session.get_current_page_url()
        if not self.same_page(source, target):
            if group is not None and (
                expected_detail is None or not self.same_page(source, expected_detail)
            ):
                return False
            if not await self.back(target, source):
                return False
        for _ in range(40):
            await asyncio.sleep(0.2)
            current = await self.snapshot()
            if current is None:
                continue
            if not self.same_page(current.url, target):
                if not self.same_page(current.url, source):
                    return False
                continue
            if len(current.text) <= 100:
                continue
            if group is not None:
                membership = self.membership(current)
                if not membership:
                    continue  # The restored trip shell can precede all cards.
                if not self.same_trip(current, group):
                    return False
            return True
        return False

    async def restore_trip(
        self, group: InventorySnapshot, *, failed_step: str | None = None,
        mobile: str | None = None,
    ) -> bool:
        if failed_step is not None:
            self.unresolved(failed_step if self.dispatched_url else "detail_link")
        # A missing desktop anchor can leave us on the verified mobile detail.
        if await self.return_to(
            group.url, group=group, expected_detail=self.dispatched_url or mobile,
        ):
            return True
        self.unresolved("trip_return")
        return False

    @staticmethod
    def targets(
        snapshot: InventorySnapshot, kind: str, *, status_only: bool = False,
    ) -> list[RenderedLink]:
        unique: dict[str, RenderedLink] = {}
        for link in snapshot.links:
            if inventory_page_kind(link.url) != kind or not link.text:
                continue
            if status_only and not (
                {line.strip() for line in link.text.splitlines()}
                & (_ACTIVE_CARD_STATUSES | _INACTIVE_CARD_STATUSES)
            ):
                continue
            key = InventoryTraversal._key(link.url)
            # The card carries status; a generic Manage alias carries less evidence.
            prior = unique.get(key)
            if prior is None or (len(prior.text) < len(link.text)):
                unique[key] = link
        return list(unique.values())

    @classmethod
    def reservation_targets(
        cls, snapshot: InventorySnapshot, expected: int | None,
    ) -> list[RenderedLink]:
        links = cls.targets(snapshot, "reservation_detail")
        cards = cls.targets(snapshot, "reservation_detail", status_only=True)
        # A separate management link may carry another token for a listed reservation.
        # Only the observed group's exact booking count plus explicit card statuses can
        # qualify that distinction. Otherwise unknown targets still require inspection.
        if expected is not None and cls.count_matches(snapshot, expected):
            return cards
        return links

    @classmethod
    def count_matches(cls, snapshot: InventorySnapshot, expected: int) -> bool:
        """Cards match the trip's count, with or without cancelled ones (Booking.com omits them)."""
        cards = cls.targets(snapshot, "reservation_detail", status_only=True)
        active = [
            card for card in cards
            if not {line.strip() for line in card.text.splitlines()} & _INACTIVE_CARD_STATUSES
        ]
        nonhotels = cls.nonhotels(snapshot)
        return expected in {len(cards) + nonhotels, len(active) + nonhotels}

    @staticmethod
    def nonhotels(snapshot: InventorySnapshot) -> int:
        # Count a rendered confirmed non-hotel card once, never its promotional links.
        return len(
            {
                link.url
                for link in snapshot.links
                if (
                    {line.strip() for line in link.text.splitlines()}.intersection(
                        {"Car rental", "Rental car"}
                    )
                    or car_booking_link(link.url)
                )
                and "Confirmed" in {line.strip() for line in link.text.splitlines()}
                and inventory_page_kind(link.url) in {None, "car_detail"}
            }
        )

    @staticmethod
    def cards(snapshot: InventorySnapshot) -> dict[str, list[str]]:
        """Booking-like cards: reservation links merged per booking, other multi-line links."""
        merged: dict[str, list[str]] = {}
        for link in snapshot.links:
            kind = inventory_page_kind(link.url)
            lines = [line.strip() for line in link.text.splitlines() if line.strip()]
            if kind == "reservation_detail":
                key = InventoryTraversal._key(link.url)
            elif kind in {None, "car_detail"} and (len(lines) >= 2 or car_booking_link(link.url)):
                # The car route is recognised by URL even when its card shows one line.
                key = link.url
            else:
                continue
            kept = merged.setdefault(key, [])
            kept.extend(line for line in lines if line not in kept)
        return merged

    async def card_classes(self, snapshot: InventorySnapshot) -> dict[str, str | None] | None:
        """Jev's class per card key (ADR-066); None when Jev gave no answer (code words decide)."""
        if self.classify is None:
            return None
        cards = self.cards(snapshot)
        asked = list(cards.values())[:30]
        classes = await self.classify(asked)
        if classes is None or len(classes) != len(asked):
            return None
        # Cards beyond the limit stay unclassified: they block count proof and are opened.
        classes = [*classes, *([None] * (len(cards) - len(asked)))]
        details = {
            InventoryTraversal._key(link.url) for link in snapshot.links
            if inventory_page_kind(link.url) == "reservation_detail"
        }
        result = dict(zip(cards, classes, strict=True))
        for key, value in result.items():
            # Only a reservation link can be a stay this reader opens; anything else is unknown.
            if (value or "").startswith("stay_") and key not in details:
                result[key] = None
        return result

    def unresolved(self, step: str, count: int = 1) -> None:
        self.result.unresolved += count
        # Fixed internal step names only: never log page text, URLs or booking identifiers.
        logger.warning("Grouped inventory incomplete step=%s count=%s", step, count)

    async def run(self) -> bool:
        root = await self.snapshot()
        if root is None or inventory_page_kind(root.url) != "root":
            return False
        self.result.root_exhaustion = root.root_exhaustion
        self.result.root_detail_count = len(self.targets(root, "reservation_detail"))
        trips = self.targets(root, "trip")
        if not trips:
            if root.active_root_total == 0 and self.result.root_detail_count == 0:
                await asyncio.sleep(0.4)
                final = await self.snapshot()
                self.result.active_coverage_complete = bool(
                    final is not None and self.same_page(final.url, root.url)
                    and final.active_root_total == 0
                    and self.membership(final) == self.membership(root)
                )
                return self.result.active_coverage_complete
            return False
        self.result.trip_groups = len(trips)
        if len(trips) > 25:
            self.unresolved("trip_limit", len(trips))
            return True
        seen: set[str] = set()
        for trip in trips:
            if not await self.follow(trip.url, parent=root.url):
                self.unresolved("trip_navigation")
                return True
            expected = re.search(r"(?:^|\n)([1-9][0-9]?) bookings?(?:\n|$)", trip.text)
            expected_count = trip.booking_count
            if expected_count is None and expected is not None:
                expected_count = int(expected[1])
            group = await self.snapshot()
            if expected_count is not None:
                for _ in range(20):
                    if group is not None and self.count_matches(group, expected_count):
                        break
                    await asyncio.sleep(0.2)
                    group = await self.snapshot()
            if group is None or not self.same_page(group.url, trip.url):
                self.unresolved("trip_snapshot")
                return True
            classes = await self.card_classes(group)
            if classes is not None:
                stays = {k for k, v in classes.items() if (v or "").startswith("stay_")}
                active = {k for k in stays if classes[k] == "stay_active"}
                nonhotel_count = sum(v == "other_active" for v in classes.values())
                # Every card must be classified before the count can prove coverage.
                count_verified = (
                    expected_count is not None
                    and all(classes.values())
                    and expected_count in {len(stays) + nonhotel_count,
                                           len(active) + nonhotel_count}
                )
            else:
                nonhotel_count = self.nonhotels(group)
                count_verified = expected_count is not None and self.count_matches(
                    group, expected_count,
                )
            if count_verified:
                self.result.verified_trip_counts += 1
            elif expected_count is not None:
                self.unresolved("trip_card_count")
            self.result.trips_visited += 1
            if classes is not None:
                details = [
                    link for link in self.targets(group, "reservation_detail")
                    if not count_verified or InventoryTraversal._key(link.url) in stays
                ]
            else:
                details = self.reservation_targets(group, expected_count)
            self.result.auxiliary_links_skipped += (
                len(self.targets(group, "reservation_detail")) - len(details)
            )
            if not details and not (count_verified and nonhotel_count > 0):
                self.unresolved("empty_trip")
            cars, inactive_cars = self.car_targets(group, classes)
            # Other positive non-hotel classifications are counted without being opened.
            self.result.nonhotel_skipped += max(nonhotel_count - len(cars), 0)
            for detail in details:
                key = InventoryTraversal._key(detail.url)
                if key in seen:
                    continue
                seen.add(key)
                if len(seen) > 25:
                    self.unresolved("detail_limit")
                    return True
                # Canonical aliases can carry different status labels. A longer inactive label
                # must not hide an active status on another rendered link to the same booking.
                lines = {
                    line.strip()
                    for alias in group.links
                    if inventory_page_kind(alias.url) == "reservation_detail"
                    and InventoryTraversal._key(alias.url) == key
                    for line in alias.text.splitlines()
                }
                if classes is not None:
                    card_conflict = False
                    if classes.get(key) == "stay_completed":
                        self.result.inactive_skipped += 1
                        continue
                    claims_cancelled = classes.get(key) == "stay_cancelled"
                else:
                    card_conflict = bool(
                        lines & _INACTIVE_CARD_STATUSES and lines & _ACTIVE_CARD_STATUSES
                    )
                    if lines & _INACTIVE_CARD_STATUSES:
                        if not lines & _ACTIVE_CARD_STATUSES:
                            if "Completed" in lines and not lines & {"Canceled", "Cancelled"}:
                                self.result.inactive_skipped += 1
                                continue
                        else:
                            self.unresolved("conflicting_card_status")
                    claims_cancelled = bool(lines & {"Canceled", "Cancelled"})
                if not await self.follow(detail.url, parent=group.url):
                    if not await self.restore_trip(group, failed_step="detail_navigation"):
                        return True
                    continue
                snapshot = self.last_snapshot
                if snapshot is None:
                    self.unresolved("detail_snapshot")
                    return True
                desktop = [
                    link for link in snapshot.links if link.text.strip() == "Desktop version"
                ]
                if len(desktop) == 1 and self.cancelled_facts(snapshot) is None:
                    if not await self.follow(desktop[0].url, parent=snapshot.url, desktop=True):
                        if not await self.restore_trip(
                            group, failed_step="desktop_details", mobile=snapshot.url,
                        ):
                            return True
                        continue
                    snapshot = self.last_snapshot
                self.result.details_observed += 1
                if snapshot is not None:
                    cancelled = self.cancelled_facts(snapshot)
                    cancellation_card = claims_cancelled and not card_conflict
                    if cancellation_card and cancelled is None:
                        self.unresolved("cancellation_not_verified")
                    reasons: dict[str, str] = {}
                    facts = cancelled or parse_confirmation_facts(
                        snapshot.text, snapshot.hotel_anchors, observed_at=self.observed_at,
                        reasons=reasons,
                    )
                    if (cancelled is not None and card_conflict) or (
                        cancellation_card and cancelled is None
                    ):
                        facts = None
                    if (
                        facts is not None and cancelled is None and self.assist is not None
                        and facts.get("lifecycle") in {"upcoming", "unknown"}
                    ):
                        # Jev reads every upcoming page, and pages whose dates code cannot read.
                        await self.assist(snapshot.text, facts, reasons)
                    if facts is not None:
                        for fact, reason in reasons.items():
                            code = f"{fact}:{reason}"
                            self.result.unknown_facts[code] = (
                                self.result.unknown_facts.get(code, 0) + 1
                            )
                    if cancelled is not None and not card_conflict:
                        self.result.cancelled_confirmation_ids.add(cancelled["confirmation_id"])
                    if facts is not None:
                        self.result.reservations.append(facts)
                    else:
                        self.unresolved("confirmation_facts")
                else:
                    self.unresolved("desktop_details")
                if not await self.restore_trip(group):
                    return True
            if (cars or inactive_cars) and not await self.read_cars(
                group, cars, inactive_cars, seen,
            ):
                return True
            final_group = await self.snapshot()
            if final_group is None or not self.same_trip(final_group, group):
                self.unresolved("group_membership_changed")
                return True
            if not await self.return_to(root.url):
                self.unresolved("root_return")
                return True
        final_root = await self.final_root_snapshot(root)
        self.result.active_coverage_complete = bool(
            root.active_root_total == len(trips)
            and len(root.active_root_urls) == len(trips)
            and all(inventory_page_kind(url) == "trip" for url in root.active_root_urls)
            and {InventoryTraversal._key(url) for url in root.active_root_urls}
                == {InventoryTraversal._key(trip.url) for trip in trips}
            and final_root is not None
            and self.same_page(final_root.url, root.url)
            and final_root.active_root_total == root.active_root_total
            and len(final_root.active_root_urls) == len(root.active_root_urls)
            and {InventoryTraversal._key(url) for url in final_root.active_root_urls}
                == {InventoryTraversal._key(url) for url in root.active_root_urls}
            and final_root.root_exhaustion == root.root_exhaustion
            and self.membership(final_root) == self.membership(root)
            and self.result.root_detail_count == 0
            and self.result.verified_trip_counts == len(trips)
            and self.result.trips_visited == len(trips)
            and self.result.unresolved == 0
            and self.result.details_observed == len(self.result.reservations)
            and all(raw.get("lifecycle") in {"upcoming", "current", "completed", "cancelled"}
                    and raw.get("confirmation_id") for raw in self.result.reservations)
            and len({raw["confirmation_id"] for raw in self.result.reservations})
                == len(self.result.reservations)
        )
        return True

    def car_targets(
        self, group: InventorySnapshot, classes: dict[str, str | None] | None,
    ) -> tuple[list[str], list[str]]:
        """Inactive cards are candidates for detail verification, never active trip counts."""
        active: dict[str, str] = {}
        inactive: dict[str, str] = {}
        active_claims: set[str] = set()
        inactive_claims: set[str] = set()
        for url, lines in self.cards(group).items():
            if not car_booking_link(url):
                continue
            booking_id = car_booking_id(url)
            if booking_id is None:
                self.unresolved("car_identity")
                continue
            is_active = classes.get(url) == "other_active" if classes is not None else (
                "Confirmed" in lines
            )
            is_inactive = classes.get(url) == "other_inactive" if classes is not None else (
                "Cancelled" in lines or "Canceled" in lines
            )
            if is_active or _ACTIVE_CARD_STATUSES.intersection(lines):
                active_claims.add(booking_id)
            if is_inactive or _INACTIVE_CARD_STATUSES.intersection(lines):
                inactive_claims.add(booking_id)
            if (is_active and booking_id in active) or (is_inactive and booking_id in inactive):
                # The group count may have counted two URLs for the same rental.
                self.unresolved("car_alias")
            if is_active:
                active.setdefault(booking_id, url)
            if is_inactive:
                inactive.setdefault(booking_id, url)
        # Locale aliases share the route ID. A model class cannot override a contradictory
        # label on a different alias or authorize cancellation of that rental.
        for booking_id in active_claims & inactive_claims:
            active.pop(booking_id, None)
            inactive.pop(booking_id, None)
            self.unresolved("conflicting_card_status")
        return list(active.values()), list(inactive.values())

    async def read_cars(
        self, group: InventorySnapshot, cars: list[str], inactive_cars: list[str], seen: set[str],
    ) -> bool:
        """Open each car card in the same tab and parse it by code (ADR-068)."""
        conflicts: set[str] = set()
        for url in [*cars, *inactive_cars]:
            key = InventoryTraversal._key(url)
            if key in seen:
                continue
            seen.add(key)
            if len(seen) > 25:
                self.unresolved("detail_limit")
                return False
            booking_id = car_booking_id(url)
            if booking_id is None:
                self.unresolved("car_identity")
                continue
            while True:
                await self.check()
                current = await read_inventory_snapshot(self.session, car_trip=group.url)
                await self.check()
                if current is None or not self.same_trip(current, group):
                    self.unresolved("car_trip")
                    return False
                if current.car_nodes is None:
                    # The whole cache is unusable. Later trips remain independent.
                    self.unresolved("car_cache_invalid")
                    return True
                apollo = apollo_cars_by_id(current.car_nodes, conflicts=conflicts)
                node = apollo.get(booking_id)
                if node is not None or booking_id in conflicts or not self.car_retries_left:
                    break
                # Only absence can settle. Never combine samples or retry a contradiction.
                self.car_retries_left -= 1
                await asyncio.sleep(0.4)
            if node is None:
                self.unresolved("car_conflict" if booking_id in conflicts else "car_apollo")
                continue
            status = node.get("reservationStatus")
            inactive = url in inactive_cars
            if inactive and status == "COMPLETED":
                continue
            if (inactive and status not in CANCELLED_CAR_STATUSES
                    or not inactive and status != "CONFIRMED"):
                self.unresolved("car_status")
                continue
            if not await self.follow(url, parent=current.url):
                if not await self.restore_trip(group, failed_step="car_navigation"):
                    return False
                continue
            snapshot = self.last_snapshot
            self.result.details_observed += 1
            facts = (parse_car_reservation(snapshot.text, node, url=snapshot.url,
                                           observed_at=self.observed_at,
                                           cancelled_header=snapshot.cancelled_header)
                     if snapshot is not None else None)
            if facts is None:
                self.unresolved("car_facts")
            else:
                if facts.get("lifecycle") == "cancelled":
                    self.result.cancelled_confirmation_ids.add(facts["confirmation_id"])
                elif facts.get("car_facts") == "unknown":
                    self.result.unknown_facts["car_facts:unread"] = (
                        self.result.unknown_facts.get("car_facts:unread", 0) + 1)
                self.result.reservations.append(facts)
            if not await self.restore_trip(group):
                return False
        return True

    async def final_root_snapshot(self, root: InventorySnapshot) -> InventorySnapshot | None:
        """Re-prove scope after history restoration; never reuse an earlier proof."""
        final = await self.snapshot()
        if root.active_root_total is None or self.refresh_root is None:
            return final

        def missing_scope(value: InventorySnapshot | None) -> bool:
            return bool(value is not None and value.url == root.url
                        and value.active_root_total is None
                        and self.membership(value) == self.membership(root))

        # Booking.com's restored cards may precede its Active-tab semantics. Permit
        # a short guarded settle, then one metered fresh GET of that same root.
        for _ in range(3):
            if not missing_scope(final):
                return final
            await asyncio.sleep(0.4)
            final = await self.snapshot()
        if not missing_scope(final):
            return final
        await self.check()
        if not await self.refresh_root(root.url):
            return final
        await self.check()
        for _ in range(20):
            await asyncio.sleep(0.2)
            final = await self.snapshot()
            if final is not None and final.url == root.url:
                if final.active_root_total is not None:
                    return final
        return final

    @classmethod
    def same_trip(cls, current: InventorySnapshot, group: InventorySnapshot) -> bool:
        # Booking can rotate unrelated link URLs when returning from a detail.
        # Match every inventory identity, status and count, including car aliases.
        # Other multi-line links are classification inputs only. Compare their
        # rendered lines with multiplicity, never use their URLs for navigation.
        return (
            cls.same_page(current.url, group.url)
            and cls.membership(current) == cls.membership(group)
            and sorted(cls.cards(current).values()) == sorted(cls.cards(group).values())
        )

    @staticmethod
    def membership(snapshot: InventorySnapshot) -> frozenset[tuple[str, str, int | None]]:
        return frozenset(
            (InventoryTraversal._key(link.url), link.text, link.booking_count)
            for link in snapshot.links
            if inventory_page_kind(link.url) in {"trip", "reservation_detail"}
            or car_booking_link(link.url)
        )
