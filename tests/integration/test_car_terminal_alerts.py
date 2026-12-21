"""Replay a signed-in car search through validation, SQLite and owner notifications."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from booksaver.application.async_runner import AsyncLoopRunner
from booksaver.application.browser_executor import (
    AgenticPriceExecutionService,
    InMemorySessionLeaseBroker,
    OwnerBoundAgenticPriceCheck,
)
from booksaver.application.savings_pipeline import NotificationDispatcher, SavingsPipeline
from booksaver.domain.check_result import FailureCode
from booksaver.domain.value_objects import Money
from booksaver.infrastructure.browser import car_price_runtime
from booksaver.infrastructure.browser.car_price_runtime import run_car_price_check
from booksaver.infrastructure.browser.jev_price_executor import (
    JevBudgetStop,
    JevPriceBrowserExecutor,
)
from booksaver.infrastructure.persistence.sqlite_store import (
    SqliteAccountReservationRepository,
    SqliteBookingRepository,
    SqliteCheckHistoryRepository,
    SqliteCheckTraceRepository,
    SqliteSavingsRepository,
    SqliteStore,
    SqliteUserRepository,
)
from booksaver.monitor.failure_tracker import FailureTracker
from booksaver.monitor.search_check_job import BookingComSearchMonitor
from tests.integration.test_car_bookings_persistence import _reconcile
from tests.unit.savings.test_pipeline import FakeNotifier
from tests.unit.test_car_deal_price import MOBILE_CHARGE
from tests.unit.test_car_price_runtime import CARD, DEAL, DEAL_HREF, Decider, browse, search_page
from tests.unit.test_car_reservation_facts import car_observation


@pytest.fixture(autouse=True)
def simulated_polls(monkeypatch):
    async def no_sleep(seconds):
        await asyncio.sleep(0)

    monkeypatch.setattr(car_price_runtime, "asyncio", SimpleNamespace(sleep=no_sleep))


def _deal(terminal, amount):
    depot = "Test Airport" + terminal
    card = CARD.replace("Test Airport", depot).replace("€ 260", f"€ {amount}")
    deal = DEAL.replace("Test Airport", depot).replace("259.95", amount)
    if amount == "179.87":
        deal = deal.split("Car price breakdown")[0] + """Car price breakdown
Car rental price
US$202.29
Booking reward
-US$10.11
Total rental price
US$192.18 (€179.87)
Continue"""
    return card, deal


class Replay:
    def __init__(self, deals, signed_in):
        self.deals = {DEAL_HREF + str(i): deal for i, deal in enumerate(deals)}
        self.signed_in = signed_in

    def restore_session(self, data):
        assert data == b"fixture"

    def page(self, url):
        if url in self.deals:
            return {"title": "Your deal", "text": self.deals[url][1], "signIn": False}
        cards = [(href, data[0]) for href, data in self.deals.items()]
        return search_page(url, cards) | {"signIn": not self.signed_in}

    async def execute(self, request, **kwargs):
        _, navigate, read = browse(self.page)
        return await run_car_price_check(
            request, navigate=navigate, read_page=read, decider=Decider(), record=lambda _: None,
        )

    async def close(self):
        pass


def _run_monitor(booking, user_id, history, traces, runner, deals, signed_in):
    leases = InMemorySessionLeaseBroker()
    executor = JevPriceBrowserExecutor(
        client=None, lease_broker=leases, runner=runner, max_calls=2,
        max_cost_nano_usd=1_000_000, runtime_factory=lambda: Replay(deals, signed_in),
    )
    monitor = BookingComSearchMonitor(
        history, FailureTracker(history), traces, agentic_owner_user_id=user_id,
        agentic_price_check=OwnerBoundAgenticPriceCheck(
            AgenticPriceExecutionService(executor, leases), leases,
        ),
    )
    snapshot = SimpleNamespace(cookies=b"fixture", metadata=SimpleNamespace(revision_id="rev"))
    return monitor.run_authenticated(booking, snapshot)


def _check(tmp_path, deals, *, signed_in=True, reachable=True):
    with SqliteStore(tmp_path / "test.db") as store, AsyncLoopRunner() as runner:
        user_id = SqliteUserRepository(store).get_owner().user_id
        _reconcile(SqliteAccountReservationRepository(store), user_id, "test", car_observation())
        bookings = SqliteBookingRepository(store)
        booking, = bookings.list_active_for_user(user_id)
        history = SqliteCheckHistoryRepository(store)
        traces = SqliteCheckTraceRepository(store)
        savings = SqliteSavingsRepository(store)
        result = _run_monitor(booking, user_id, history, traces, runner, deals, signed_in)
        notifier = FakeNotifier("telegram")

        def resolve(item):
            assert bookings.get_owner_user_id(item.booking_id) == user_id
            return [notifier] if reachable else []

        pipeline = SavingsPipeline(bookings, savings, NotificationDispatcher(resolver=resolve))
        pipeline.process([result])
        stored, = history.get_recent(booking.booking_id)
        assert not stored.car_alternatives
        trace = traces.get(stored.check_id)
        assert trace is not None
        detail = trace.events[0].detail
        for private in ("Budget", "Test Airport", "Stelvio", "token-a", "1234567890", "http"):
            assert private not in detail
        recorded = savings.list_for_booking(booking.booking_id)
        return stored, recorded, notifier.sent, json.loads(detail)


def test_original_gap_and_strict_history_are_independent(tmp_path):
    result, savings, sent, trace = _check(tmp_path, [
        _deal(" T2", "179.87"), _deal("", "265.18"), _deal(" T3", "270.00"),
    ])
    assert result.live_price == Money.of("265.18", "EUR")
    assert [s.amount_saved for s in savings] == [Money.of("16.77", "EUR")]
    assert len(sent) == 3
    notices = [body for subject, body in sent if "terminal alternative" in subject]
    assert len(notices) == 2
    assert "Test Airport T2" in notices[0] and "Test Airport T3" in notices[1]
    assert "102.08 EUR less" in notices[0] and "11.95 EUR less" in notices[1]
    assert "Booking reward included" in notices[0] and "charged in USD" in notices[0]
    assert all("Mobile web deal price" in body and "checkout" in body for _, body in sent)
    assert trace["terminal_alternative_count"] == 2
    assert trace["car_cards"][0]["total"] == "179.87 EUR"
    assert trace["car_cards"][0]["pickup_terminal"] == "T2"
    assert trace["car_cards"][0]["reward_applied"] is True
    assert [item["selection"] for item in trace["offers"]] == [
        "selected", "terminal_alternative", "terminal_alternative",
    ]


def test_only_alternatives_apply_threshold_and_deduplicate_within_check(tmp_path):
    result, savings, sent, trace = _check(tmp_path, [
        _deal(" T2", "276.95"), _deal(" T2", "276.95"), _deal(" T3", "276.96"),
    ])
    assert result.failure_reason.code is FailureCode.NO_EQUIVALENT_OFFER
    assert result.live_price is None and not savings
    assert len(sent) == 1 and "5.00 EUR less" in sent[0][1]
    assert trace["offers"][-1]["selection"] == "below_minimum"


@pytest.mark.parametrize("signed_in,reachable", [(False, True), (True, False)])
def test_no_alert_without_authentication_or_recipient(tmp_path, signed_in, reachable):
    result, savings, sent, _ = _check(
        tmp_path, [_deal(" T2", "179.87")], signed_in=signed_in, reachable=reachable,
    )
    assert result.live_price is None and not savings and not sent


def test_filtered_and_ineligible_deals_explained_even_without_an_offer(tmp_path):
    card, deal = _deal(" T2", "179.87")
    _, savings, sent, trace = _check(tmp_path, [
        (card.replace("Test Airport", "Other Airport"), deal),
        (card, deal.replace("Price includes Snow Chains", "Price includes GPS")),
        ("unparseable", deal),
    ])
    assert not savings and not sent
    bad_depot, no_chains, unread = trace["car_cards"]
    assert bad_depot["reasons"] == ["pick_up_depot"] and bad_depot["card"] == "179.87 EUR"
    assert "inclusions" in no_chains["reasons"] and no_chains["class"] == "same"
    assert unread["outcome"] == "unparsed"


def test_unverified_strict_card_keeps_the_result_inconclusive_but_still_alerts(tmp_path):
    result, savings, sent, _ = _check(tmp_path, [
        _deal(" T2", "179.87"), ("unparseable", "unread"),
    ])
    assert result.failure_reason.code is FailureCode.EXTRACTION_FAILED
    assert result.live_price is None and not savings
    assert len(sent) == 1 and "179.87 EUR" in sent[0][1]


def test_reward_is_applied_once_to_the_strict_saving(tmp_path):
    result, savings, sent, _ = _check(tmp_path, [_deal("", "179.87")])
    assert result.live_price == Money.of("179.87", "EUR")
    assert [s.amount_saved for s in savings] == [Money.of("102.08", "EUR")]
    assert len(sent) == 1 and "Booking reward included" in sent[0][1]


def test_check_now_explains_terminal_only_result_without_hotel_language(tmp_path):
    from booksaver.daemon.check_coordinator import ImmediateCompletion, ImmediateCompletionKind
    from booksaver.domain.user import UserRole
    from booksaver.infrastructure.telegram.router import IncomingCommand
    from tests.unit.telegram.test_check_now import FakeCoordinator, _setup

    coordinator = FakeCoordinator()
    db_path, router, _, _, sent = _setup(tmp_path, coordinator)
    with SqliteStore(db_path) as store:
        user = SqliteUserRepository(store).get_or_create_by_telegram_id(101, UserRole.USER)
        repo = SqliteAccountReservationRepository(store)
        _reconcile(repo, user.user_id, "test", car_observation())
        booking, = SqliteBookingRepository(store).list_active_for_user(user.user_id)
        history = SqliteCheckHistoryRepository(store)
        with AsyncLoopRunner() as runner:
            result = _run_monitor(
                booking, user.user_id, history, None, runner, [_deal(" T2", "179.87")], True,
            )
    router.dispatch(IncomingCommand(101, 101, "/checknow", booking.booking_id, "raw"))
    coordinator.completions[0](ImmediateCompletion(ImmediateCompletionKind.RESULT, result=result))
    summary = sent[-1][1]
    assert "booked desk" in summary and "T2" in summary and "179.87 EUR" in summary
    assert "room" not in summary and "meals" not in summary
    assert "charged in USD" in summary and "reward" in summary and "checkout" in summary


def test_partial_check_cannot_erase_a_previous_strict_opportunity(tmp_path):
    first, savings, _, _ = _check(tmp_path, [_deal("", "265.18")])
    with SqliteStore(tmp_path / "test.db") as store, AsyncLoopRunner() as runner:
        bookings = SqliteBookingRepository(store)
        user_id = SqliteUserRepository(store).get_owner().user_id
        booking = bookings.get_by_id(first.booking_id)
        history = SqliteCheckHistoryRepository(store)
        result = _run_monitor(
            booking, user_id, history, None, runner,
            [("unparseable", "unread"), _deal(" T2", "179.87")], True,
        )
        repo = SqliteSavingsRepository(store)
        notified = FakeNotifier("telegram")
        pipeline = SavingsPipeline(bookings, repo, NotificationDispatcher([notified]))
        assert pipeline.process([result]) == []
        assert len(notified.sent) == 1
        assert repo.get_current_for_booking(first.booking_id) == savings[0]


def test_mobile_breakdown_sends_both_alternatives_but_saves_only_exact(tmp_path):
    def mobile(terminal):
        card, terms = _deal(terminal, "190.00")
        body = terms.split("Car price breakdown")[0] + "\n".join(MOBILE_CHARGE)
        return card, body

    result, savings, sent, trace = _check(tmp_path, [
        _deal("", "185.00"), mobile(" T2"), mobile(" T3"),
    ])
    assert result.live_price == Money.of("185.00", "EUR")
    assert len(savings) == 1 and len(sent) == 3
    assert trace["terminal_alternative_count"] == 2
    assert all(item["reward_applied"] is None for item in trace["car_cards"])
    assert [item["selection"] for item in trace["offers"]] == [
        "selected", "terminal_alternative", "terminal_alternative",
    ]


def test_cut_inside_a_number_never_reaches_savings_or_notifier(tmp_path, monkeypatch):
    body = DEAL.split("Car price breakdown")[0].ljust(19990, "x") + "\nTotal: €100\nContinue"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True)
        page.set_content("<pre>" + body + "</pre>")
        snapshot = car_price_runtime.decode_page(page.evaluate(car_price_runtime.CAR_PAGE_JS))
        browser.close()
    assert snapshot["text"].endswith("€1") and snapshot["truncated"] is True
    original = Replay.page

    def clipped(self, url):
        if url in self.deals:
            return {**snapshot, "url": url}
        return original(self, url)

    monkeypatch.setattr(Replay, "page", clipped)
    result, savings, sent, trace = _check(tmp_path, [(CARD, body)])
    assert result.failure_reason.code is FailureCode.EXTRACTION_FAILED
    assert result.live_price is None and not savings and not sent
    assert trace["car_cards"][0]["reasons"] == ["price", "truncated"]


def test_unread_price_trace_has_only_fixed_codes(tmp_path):
    payload = DEAL + "\nTotal: €1\nPRIVATE_SENTINEL"
    result, savings, sent, trace = _check(tmp_path, [(CARD, payload)])
    assert result.failure_reason.code is FailureCode.EXTRACTION_FAILED
    assert not savings and not sent and "PRIVATE_SENTINEL" not in json.dumps(trace)
    assert trace["car_cards"][0]["reasons"] == ["price", "footer_conflict"]


@pytest.mark.parametrize("failure", [FailureCode.TIMEOUT, FailureCode.BUDGET_EXCEEDED])
def test_stop_during_confirmation_never_promotes_the_first_sample(tmp_path, monkeypatch, failure):
    async def stop(seconds):
        if failure is FailureCode.BUDGET_EXCEEDED:
            raise JevBudgetStop("budget exhausted")
        await asyncio.sleep(5)

    monkeypatch.setattr(car_price_runtime.asyncio, "sleep", stop)
    original = AsyncLoopRunner.run

    def bounded_run(self, operation, *, timeout):
        return original(self, operation, timeout=min(1, timeout))

    monkeypatch.setattr(AsyncLoopRunner, "run", bounded_run)
    result, savings, sent, _ = _check(tmp_path, [(CARD, DEAL)])
    assert result.failure_reason.code is failure
    assert result.live_price is None and not savings and not sent
