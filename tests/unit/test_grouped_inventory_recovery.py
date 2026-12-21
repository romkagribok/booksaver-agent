"""Synthetic grouped trip replay. No browser, provider, or caller session."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tests.unit.test_grouped_inventory_reader import (
    CAR_APOLLO,
    CAR_TEXT,
    DETAILS,
    ROOT,
    TRIPS,
    qualified_browser,
    reader,
    snapshot,
)

CARS = [f"https://cars.booking.com/my-booking/{800000000 + i}" for i in range(2)]
NODES = [dict(CAR_APOLLO, bookingUrl=url) for url in CARS]


def mixed_inventory(monkeypatch):
    browser, worker, result = qualified_browser(monkeypatch)
    worker.observed_at = datetime(2026, 12, 20, tzinfo=UTC)
    browser.pages[ROOT] = replace(
        browser.pages[ROOT],
        links=(reader.RenderedLink(TRIPS[0], "Trip", 3), reader.RenderedLink(TRIPS[1], "Trip", 4)),
    )
    cards = [(url, "Hotel\nConfirmed") for url in DETAILS[3:5]]
    for i, url in enumerate(CARS):
        cards.append((url, "Car rental\nConfirmed"))
        body = CAR_TEXT.replace("1234567890", str(7000000000 + i))
        browser.pages[url] = snapshot(url, text=body)
    browser.pages[TRIPS[1]] = snapshot(TRIPS[1], cards)
    browser.apollo = {str(i): node for i, node in enumerate(NODES)}
    return browser, worker, result


@pytest.mark.parametrize("case,expected_cars,reads", [
    ("ready", 2, 2), ("late", 2, 3), ("last_retry", 2, 5),
    ("missing", 0, 5), ("withdrawn", 1, 5), ("second_only", 1, 5),
    ("conflict", 1, 2), ("invalid", 0, 1),
])
def test_per_car_reads_share_one_retry_budget(monkeypatch, case, expected_cars, reads, caplog):
    browser, worker, result = mixed_inventory(monkeypatch)
    samples = []
    original = reader.read_inventory_snapshot

    async def read(session, *, car_trip=None):
        page = await original(session, car_trip=car_trip)
        if car_trip is None:
            return page
        assert car_trip == TRIPS[1]
        samples.append(len(result.reservations))
        if case == "missing" or (case == "late" and len(samples) == 1) or (
            case == "last_retry" and len(samples) <= 3
        ) or (case == "withdrawn" and len(samples) > 1):
            return replace(page, car_nodes=[])
        if case == "second_only":
            return replace(page, car_nodes=NODES[1:])
        if case == "conflict" and len(samples) == 1:
            return replace(page, car_nodes=[*NODES, dict(NODES[0], price={"amount": 1})])
        if case == "invalid":
            return replace(page, car_nodes=None)
        return page

    monkeypatch.setattr(reader, "read_inventory_snapshot", read)
    assert asyncio.run(worker.run())
    assert samples[0] == 5 and len(samples) == reads
    if expected_cars == 2:
        assert samples[-1] == 6
    assert len(result.reservations) == 5 + expected_cars
    assert result.active_coverage_complete is (expected_cars == 2)
    assert bool(result.unresolved) is (expected_cars < 2)
    assert browser.actions == 19 + 2 * expected_cars
    assert not result.cancelled_confirmation_ids
    assert "booking.com" not in caplog.text and "800000000" not in caplog.text


@pytest.mark.parametrize("target", [
    DETAILS[0], DETAILS[3], DETAILS[3] + "&prefer_site_type=www", CARS[0],
])
@pytest.mark.parametrize("failure", ["not_ready", "anchor"])
def test_failed_detail_does_not_hide_siblings_or_next_trip(monkeypatch, target, failure):
    browser, worker, result = mixed_inventory(monkeypatch)
    if failure == "not_ready":
        browser.pages[target] = snapshot(target, text="Loading")
    else:
        method = ("resolve_rendered_confirmation_view" if "prefer_site_type" in target
                  else "resolve_rendered_inventory_link")
        original = getattr(reader, method)

        async def resolve(session, *, source_url, observed_target_url):
            if observed_target_url == target:
                return None
            return await original(
                session, source_url=source_url, observed_target_url=observed_target_url,
            )

        monkeypatch.setattr(reader, method, resolve)
    assert asyncio.run(worker.run())
    assert browser.url == ROOT and result.trips_visited == 2
    identities = {row["confirmation_id"] for row in result.reservations}
    assert len(identities) == 6
    assert "7000000001" in identities and "100004" in identities
    assert ("7000000000" in identities) is (target != CARS[0])
    assert result.unresolved == 1 and not result.active_coverage_complete
    assert not result.cancelled_confirmation_ids


@pytest.mark.parametrize("change", ["history", "wrong_trip", "membership", "redirect"])
def test_recovery_never_continues_without_original_trip(monkeypatch, change):
    browser, worker, result = mixed_inventory(monkeypatch)
    browser.pages[DETAILS[3]] = snapshot(DETAILS[3], text="Loading")
    original = worker.back

    async def back(target, source):
        if source == DETAILS[3]:
            if change == "history":
                return False
            if change == "wrong_trip":
                browser.url = TRIPS[0]
                return True
            if change == "membership":
                browser.pages[target] = snapshot(target, [(DETAILS[4], "Hotel\nConfirmed")])
        return await original(target, source)

    worker.back = back
    if change == "redirect":
        async def navigate(link):
            await browser.navigate(link)
            if browser.url == DETAILS[3]:
                browser.url = DETAILS[5]

        worker.navigate = navigate
    assert asyncio.run(worker.run())
    assert len(result.reservations) == 3
    assert not result.active_coverage_complete and result.unresolved
    assert not result.cancelled_confirmation_ids
    if change == "redirect":
        assert browser.url == DETAILS[5]


def test_guard_stop_during_passive_wait_propagates(monkeypatch):
    browser, worker, result = mixed_inventory(monkeypatch)
    browser.apollo.clear()
    waits = []

    async def sleep(delay):
        if delay == 0.4:
            waits.append(delay)

    async def check():
        if waits:
            raise PermissionError("stopped")

    monkeypatch.setattr(reader.asyncio, "sleep", sleep)
    worker.check = check
    with pytest.raises(PermissionError):
        asyncio.run(worker.run())
    assert len(waits) == 1 and len(result.reservations) == 5
    assert not result.active_coverage_complete and browser.url == TRIPS[1]


def test_mixed_detail_limit_applies_before_car_dispatch(monkeypatch):
    browser, worker, result = mixed_inventory(monkeypatch)
    browser.url = TRIPS[1]
    seen = {str(i) for i in range(24)}
    assert not asyncio.run(worker.read_cars(browser.pages[TRIPS[1]], CARS, [], seen))
    assert len(result.reservations) == 1 and browser.actions == 2
    assert result.unresolved == 1 and not result.active_coverage_complete


def test_two_locale_links_for_one_car_cannot_prove_a_second_booking(monkeypatch):
    browser, worker, result = mixed_inventory(monkeypatch)
    group = browser.pages[TRIPS[1]]
    alias = replace(group.links[-2], url=CARS[0] + "?preflang=fr")
    browser.pages[TRIPS[1]] = replace(group, links=(*group.links[:-1], alias))
    assert asyncio.run(worker.run())
    assert len(result.reservations) == 6
    assert result.unresolved == 1 and not result.active_coverage_complete


def test_trip_comparison_separates_auxiliary_links_from_reservation_identity():
    auxiliary = ("https://www.booking.com/offer?label=old", "Offer\nLearn more")
    rotated = ("https://www.booking.com/offer?label=new", auxiliary[1])
    hotel = (DETAILS[0], "Hotel\nConfirmed")
    rental = (CARS[0], "Car\nConfirmed")
    group = snapshot(TRIPS[0], [hotel, rental, auxiliary])
    same = reader.GroupedInventoryReader.same_trip
    assert same(snapshot(TRIPS[0], [rental, rotated, hotel]), group)
    for cards in (
        [hotel, rental, auxiliary, rotated],
        [hotel, rental, (rotated[0], "Flight\nConfirmed")],
        [(DETAILS[1], hotel[1]), rental, rotated],
        [hotel, (CARS[1], rental[1]), rotated],
        [hotel, (CARS[0], "Car\nCancelled"), rotated],
    ):
        assert not same(snapshot(TRIPS[0], cards), group)
