from __future__ import annotations

import json
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from booksaver.application.remote_auth import RemoteBrowserWork
from booksaver.domain.mobile_web import MobileWebSettings
from booksaver.domain.models import Config
from booksaver.domain.remote_auth import (
    LoginDevice,
    RemoteAuthFailure,
    RemoteAuthServerReceipt,
    RemoteAuthServerVerification,
    RemoteAuthSettings,
    RemoteAuthStatus,
    SafeServerEvidence,
    ServerMediaClass,
    ServerRedirectClass,
    ServerSessionProbeOutcome,
    ServerSizeClass,
    ServerStatusClass,
)
from booksaver.domain.value_objects import CheckInterval, DataDirectory, NotificationSettings
from booksaver.infrastructure.remote_auth.browser_runner import (
    SystemRemoteBrowserRunner,
)
from booksaver.infrastructure.remote_auth.network_session import (
    BookingServerSessionVerifier,
    CandidateSessionSnapshot,
)

NOW = datetime(2026, 8, 15, 22, 0, tzinfo=UTC)
DESCRIPTOR = {
    "user_agent": "Mozilla/5.0 (Linux; Android 13) Chrome Mobile",
    "viewport": {"width": 480, "height": 960},
    "is_mobile": True,
    "has_touch": True,
    "device_scale_factor": 1,
}


class FakeFrame:
    def __init__(self, parent: object | None) -> None:
        self.parent_frame = parent


class FakeRequest:
    def __init__(
        self,
        url: str,
        *,
        navigation: bool = True,
        parent: object | None = None,
    ) -> None:
        self.url = url
        self._navigation = navigation
        self.frame = FakeFrame(parent)
        self.resource_type = "document" if navigation else "script"

    def is_navigation_request(self) -> bool:
        return self._navigation


class FakeRoute:
    def __init__(self, request: FakeRequest) -> None:
        self.request = request
        self.outcome: str | None = None

    def abort(self, error: str) -> None:
        self.outcome = f"abort:{error}"

    def continue_(self) -> None:
        self.outcome = "continue"


class FakeContext:
    def __init__(self) -> None:
        self.route_handler: Any = None
        self.page_handler: Any = None

    def route(self, pattern: str, handler: Any) -> None:
        assert pattern == "**/*"
        self.route_handler = handler

    def on(self, event: str, handler: Any) -> None:
        assert event == "page"
        self.page_handler = handler


def _route(context: FakeContext, request: FakeRequest) -> str | None:
    route = FakeRoute(request)
    context.route_handler(route)
    return route.outcome


def test_remote_browser_allows_only_booking_owned_navigation() -> None:
    context = FakeContext()
    SystemRemoteBrowserRunner._secure_context(context)  # noqa: SLF001

    assert _route(context, FakeRequest("https://account.booking.com/sign-in")) == "continue"
    assert _route(context, FakeRequest("https://www.booking.com/index.html")) == "continue"
    for url in (
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://appleid.apple.com/auth/authorize",
        "https://arbitrary.example/sign-in",
        "https://booking.com.attacker.example/phish",
        "https://evilbooking.com/phish",
        "https://booking.com./sign-in",
    ):
        assert _route(context, FakeRequest(url)) == "abort:blockedbyclient"

    assert (
        _route(
            context,
            FakeRequest("https://cdn.example.test/script.js", navigation=False),
        )
        == "continue"
    )


def test_remote_browser_context_policy_covers_popups_and_downloads() -> None:
    context = FakeContext()
    SystemRemoteBrowserRunner._secure_context(context)  # noqa: SLF001
    assert (
        _route(
            context,
            FakeRequest("https://accounts.google.com/o/oauth2/v2/auth", parent=None),
        )
        == "abort:blockedbyclient"
    )

    handlers: dict[str, Any] = {}

    class Page:
        def on(self, event: str, handler: Any) -> None:
            handlers[event] = handler

    cancelled: list[bool] = []

    class Download:
        def cancel(self) -> None:
            cancelled.append(True)

    context.page_handler(Page())
    handlers["download"](Download())
    assert cancelled == [True]


@pytest.mark.parametrize(
    "area,expected",
    [
        (None, (480, 960)),
        ({"width": 390, "height": 585}, (480, 720)),
        ({"width": 390, "height": 780}, (480, 960)),
        ({"width": 1000, "height": 300}, (1000, 640)),
        ({"width": 300, "height": 1000}, (480, 1200)),
        ({"width": "390", "height": "590"}, (480, 726)),
        ({"width": 1000, "height": 1300}, (1000, 1200)),
        ({"width": 1180, "height": 700}, (1024, 640)),
        ({"width": 820, "height": 1000}, (820, 1000)),
        ({"width": 10, "height": 590}, (480, 960)),
        ({"width": None, "height": 590}, (480, 960)),
        ("390x590", (480, 960)),
    ],
)
def test_mobile_framebuffer_follows_the_viewer_aspect_within_bounds(
    area: object, expected: tuple[int, int]
) -> None:
    assert LoginDevice.MOBILE.framebuffer_for(area) == expected
    assert LoginDevice.DESKTOP.framebuffer_for(area) == (1280, 800)


def test_remote_browser_uses_chrome_free_kiosk_presentation() -> None:
    args = SystemRemoteBrowserRunner._chromium_args()  # noqa: SLF001

    assert "--kiosk" in args
    assert "--window-position=0,0" in args
    assert "--window-size=480,960" in args
    assert not any(argument.startswith("--app=") for argument in args)


def test_remote_browser_requires_all_viewer_modules(tmp_path: Any) -> None:
    settings = RemoteAuthSettings(
        enabled=True,
        public_url="https://connect.example.test",
        novnc_root=tmp_path,
    )
    runner = SystemRemoteBrowserRunner(settings, MobileWebSettings())
    required = (
        "core/rfb.js",
        "core/input/keyboard.js",
        "core/input/keysym.js",
        "core/input/keysymdef.js",
    )
    for relative in required:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("export default {}")

    runner._require_viewer_modules()  # noqa: SLF001
    (tmp_path / "core/input/keyboard.js").unlink()

    try:
        runner._require_viewer_modules()  # noqa: SLF001
    except RuntimeError as exc:
        assert str(exc) == "Required noVNC viewer modules are unavailable"
    else:  # pragma: no cover - assertion branch
        raise AssertionError("Missing noVNC input module was accepted")


class FakeResponse:
    def __init__(
        self,
        status: int,
        *,
        url: str = "https://secure.booking.com/myaccount.html",
        headers: dict[str, str] | None = None,
        body: bytes = b"account",
    ) -> None:
        self.status = status
        self.url = url
        self.headers = headers or {"content-type": "text/html"}
        self._body = body

    def body(self) -> bytes:
        return self._body


class FakeRequestContext:
    def __init__(self, response: FakeResponse) -> None:
        self.response = response

    def get(self, _url: str, **_kwargs: Any) -> FakeResponse:
        return self.response


class ProbeContext:
    def __init__(self, response: FakeResponse) -> None:
        self.request = FakeRequestContext(response)
        self.cookies: list[dict[str, Any]] = []
        self.closed = False

    def add_cookies(self, cookies: list[dict[str, Any]]) -> None:
        self.cookies = cookies

    def close(self) -> None:
        self.closed = True


class FakeBrowser:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = responses
        self.contexts: list[ProbeContext] = []

    def new_context(self, **_kwargs: Any) -> ProbeContext:
        context = ProbeContext(self.responses.pop(0))
        self.contexts.append(context)
        return context


def _verified_fixture() -> tuple[
    BookingServerSessionVerifier,
    CandidateSessionSnapshot,
    RemoteAuthServerVerification,
]:
    browser = FakeBrowser(
        [
            FakeResponse(
                302,
                headers={
                    "content-type": "text/html",
                    "location": "https://account.booking.com/auth/oauth2?state=redacted",
                },
            ),
            FakeResponse(200),
            FakeResponse(200),
        ]
    )
    verifier = BookingServerSessionVerifier(
        browser,
        MobileWebSettings(),
        DESCRIPTOR,
        clock=lambda: NOW,
        hmac_key=b"k" * 32,
    )
    assert verifier.establish_baseline().outcome is ServerSessionProbeOutcome.SIGNED_OUT
    snapshot = verifier.snapshot(
        [
            {
                "name": "session",
                "value": "secret-value",
                "domain": ".booking.com",
                "path": "/",
                "secure": True,
            }
        ]
    )
    assert snapshot is not None
    verification = verifier.verify_candidate(
        snapshot,
        attempt_id="attempt-1",
        telegram_user_id=42,
    )
    return verifier, snapshot, verification


def test_verified_server_receipt_finalizes_exact_snapshot() -> None:
    verifier, snapshot, verification = _verified_fixture()
    work = RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws",
        expires_at=NOW + timedelta(minutes=5),
        cancel_event=threading.Event(),
    )
    execution = SystemRemoteBrowserRunner._verified_execution(  # noqa: SLF001
        verifier,
        snapshot,
        verification,
        work,
        lambda: True,
    )

    assert execution.result.status is RemoteAuthStatus.SUCCEEDED
    assert execution.result.cookies_json is not None
    assert "secret-value" in execution.result.cookies_json
    assert "pending-code-owned-capture" not in execution.result.cookies_json


def test_server_receipt_cannot_be_reused_for_finalization() -> None:
    verifier, snapshot, verification = _verified_fixture()
    work = RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws",
        expires_at=NOW + timedelta(minutes=5),
        cancel_event=threading.Event(),
    )
    first = SystemRemoteBrowserRunner._verified_execution(  # noqa: SLF001
        verifier,
        snapshot,
        verification,
        work,
        lambda: True,
    )
    second = SystemRemoteBrowserRunner._verified_execution(  # noqa: SLF001
        verifier,
        snapshot,
        verification,
        work,
        lambda: True,
    )

    assert first.result.status is RemoteAuthStatus.SUCCEEDED
    assert second.result.failure is RemoteAuthFailure.VERIFICATION_RECEIPT_REJECTED


def _safe_evidence() -> SafeServerEvidence:
    return SafeServerEvidence(
        contract_version="booking-account-session-v2",
        status=ServerStatusClass.SUCCESS,
        media=ServerMediaClass.OTHER,
        redirect=ServerRedirectClass.NONE,
        size=ServerSizeClass.BOUNDED,
    )


def test_contract_change_builds_model_free_content_safe_incident() -> None:
    work = RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws-secret",
        expires_at=NOW + timedelta(minutes=5),
        cancel_event=threading.Event(),
    )
    runner = SystemRemoteBrowserRunner(
        RemoteAuthSettings(),
        MobileWebSettings(),
        source_user_resolver=lambda _telegram_user_id: 7,
    )
    execution = runner._failed_server_execution(  # noqa: SLF001
        work,
        RemoteAuthServerVerification(
            ServerSessionProbeOutcome.CONTRACT_CHANGED,
            _safe_evidence(),
        ),
    )

    assert execution.result.failure is RemoteAuthFailure.VERIFICATION_CONTRACT_CHANGED
    assert execution.incident_draft is not None
    occurrence = execution.incident_draft.occurrence
    assert occurrence.model_roles == ()
    assert occurrence.provider_state.value == "not_attempted"
    bundle = execution.incident_draft.diagnostic_bundle
    assert bundle is not None
    assert bundle.source_user_ids == (7,)
    rendered = repr(execution.incident_draft)
    assert "ws-secret" not in rendered
    assert "attempt-1" not in rendered


def test_predictable_server_failures_do_not_create_maintenance_incident() -> None:
    work = RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws",
        expires_at=NOW + timedelta(minutes=5),
        cancel_event=threading.Event(),
    )
    runner = SystemRemoteBrowserRunner(RemoteAuthSettings(), MobileWebSettings())

    for outcome, failure in (
        (ServerSessionProbeOutcome.UNAVAILABLE, RemoteAuthFailure.VERIFICATION_UNAVAILABLE),
        (ServerSessionProbeOutcome.BLOCKED_REDIRECT, RemoteAuthFailure.VERIFICATION_BLOCKED),
    ):
        execution = runner._failed_server_execution(  # noqa: SLF001
            work,
            RemoteAuthServerVerification(outcome, _safe_evidence()),
        )
        assert execution.result.failure is failure
        assert execution.incident_draft is None


def test_remote_auth_declares_no_dom_steps() -> None:
    from booksaver.infrastructure.remote_auth import browser_runner

    assert browser_runner.DOM_STEPS == ()


@pytest.fixture
def forbidden_model_calls(monkeypatch):
    """Observe forbidden model capability construction and use."""
    import browser_use

    from booksaver.infrastructure.browser.browser_use_inventory_executor import (
        BrowserUseInventoryBrowserExecutor,
        LocalBrowserUseInventoryRuntime,
    )
    from booksaver.infrastructure.browser.jev_primary_executor import JevPrimaryPriceExecutor
    from booksaver.infrastructure.llm.typesafe_client import TypeSafeClient

    calls = Mock(side_effect=AssertionError("remote authentication must be model-free"))
    monkeypatch.setattr(browser_use, "Agent", calls)
    monkeypatch.setattr(BrowserUseInventoryBrowserExecutor, "__init__", calls)
    monkeypatch.setattr(LocalBrowserUseInventoryRuntime, "__init__", calls)
    monkeypatch.setattr(TypeSafeClient, "__init__", calls)
    monkeypatch.setattr(JevPrimaryPriceExecutor, "__init__", calls)
    yield calls
    calls.assert_not_called()


def test_remote_auth_runtime_assembles_without_model_capabilities(
    tmp_path: Path,
    forbidden_model_calls: Mock,
) -> None:
    from booksaver.infrastructure.remote_auth.runtime import (
        RemoteAuthRuntime,
        build_remote_auth_runtime,
    )

    config = Config(
        check_interval=CheckInterval(duration=timedelta(hours=6)),
        data_directory=DataDirectory(path=tmp_path),
        notification_settings=NotificationSettings(),
        loaded_at=NOW,
        remote_auth_settings=RemoteAuthSettings(
            enabled=True,
            public_url="https://connect.example.test",
        ),
    )

    runtime = build_remote_auth_runtime(
        config,
        tmp_path / "booksaver.db",
        threading.Event(),
        "telegram-bot-token",
        Mock(),
        threading.Lock(),
    )

    assert isinstance(runtime, RemoteAuthRuntime)


def test_worker_stuck_alert_messages_owner_at_most_every_half_hour() -> None:
    from booksaver.infrastructure.remote_auth.runtime import (
        WORKER_STUCK_MESSAGE,
        worker_stuck_alert,
    )

    sent: list[str] = []
    now = [1000.0]
    alert = worker_stuck_alert(sent.append, clock=lambda: now[0])

    alert()
    now[0] += 1799
    alert()
    assert sent == [WORKER_STUCK_MESSAGE]
    assert "docker compose restart booksaver-login" in WORKER_STUCK_MESSAGE
    now[0] += 1
    alert()
    assert len(sent) == 2


def test_worker_stuck_alert_survives_a_telegram_failure() -> None:
    from booksaver.infrastructure.remote_auth.runtime import worker_stuck_alert

    def fail(_text: str) -> None:
        raise OSError("telegram down")

    worker_stuck_alert(fail)()  # logged, not raised


class _RunnerProcess:
    def __init__(self) -> None:
        self.terminated = False

    def poll(self) -> None:
        return None

    def terminate(self) -> None:
        self.terminated = True

    def wait(self, timeout: int) -> None:
        assert timeout == 3


class _RunnerPage:
    def __init__(self) -> None:
        self.goto_calls: list[tuple[str, dict[str, Any]]] = []

    def goto(self, url: str, **kwargs: Any) -> None:
        self.goto_calls.append((url, kwargs))


class _RunnerCdp:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []
        self.detached = False

    def send(self, command: str, parameters: Any = None) -> dict[str, int]:
        self.calls.append((command, parameters))
        return {"windowId": 7}

    def detach(self) -> None:
        self.detached = True


class _RunnerContext(FakeContext):
    def __init__(self, cookie_states: list[str]) -> None:
        super().__init__()
        self.cookie_states = cookie_states
        self.page = _RunnerPage()
        self.closed = False
        self.default_timeout: int | None = None
        self.cdp = _RunnerCdp()

    def new_cdp_session(self, page: Any) -> _RunnerCdp:
        assert page is self.page
        return self.cdp

    def set_default_timeout(self, value: int) -> None:
        self.default_timeout = value

    def new_page(self) -> _RunnerPage:
        return self.page

    def cookies(self) -> list[dict[str, str]]:
        state = self.cookie_states.pop(0)
        return [{"state": state}]

    def close(self) -> None:
        self.closed = True


class _RunnerBrowser:
    def __init__(self, context: Any = None) -> None:
        self.closed = False
        self.context = context
        self.context_options: list[dict[str, Any]] = []
        self.connected = True

    def is_connected(self) -> bool:
        return self.connected

    def new_context(self, **kwargs: Any) -> Any:
        self.context_options.append(kwargs)
        return self.context

    def close(self) -> None:
        self.closed = True


class _RunnerChromium:
    def __init__(self, browser: _RunnerBrowser) -> None:
        self.browser = browser
        self.launch_options: dict[str, Any] = {}
        self.local_browser: _RunnerBrowser | None = None
        self.connect_calls: list[tuple[str, dict[str, Any]]] = []

    def launch(self, **kwargs: Any) -> _RunnerBrowser:
        self.launch_options = kwargs
        if self.connect_calls:
            # Remote mode: the only local launch is the headless verifier browser.
            self.local_browser = _RunnerBrowser()
            return self.local_browser
        return self.browser

    def connect(self, endpoint: str, **kwargs: Any) -> _RunnerBrowser:
        self.connect_calls.append((endpoint, kwargs))
        return self.browser


class _RunnerPlaywright:
    def __init__(self, browser: _RunnerBrowser) -> None:
        self.chromium = _RunnerChromium(browser)
        self.devices = {"Pixel 7": DESCRIPTOR}
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True


class _RunnerPlaywrightStarter:
    def __init__(self, playwright: _RunnerPlaywright) -> None:
        self.playwright = playwright

    def start(self) -> _RunnerPlaywright:
        return self.playwright


class _NoWaitEvent:
    def is_set(self) -> bool:
        return False

    def wait(self, _timeout: float) -> bool:
        return False


class _RunnerVerifier:
    def __init__(self, baseline: ServerSessionProbeOutcome) -> None:
        self.baseline = baseline
        self.verified_states: list[str] = []
        self.consumed = False

    def establish_baseline(self) -> RemoteAuthServerVerification:
        return RemoteAuthServerVerification(self.baseline, _safe_evidence())

    def snapshot(self, cookies: list[dict[str, str]]) -> CandidateSessionSnapshot:
        state = cookies[0]["state"]
        return CandidateSessionSnapshot(
            f'{{"state":"{state}"}}'.encode(),
            state.encode().ljust(32, b"0"),
        )

    def verify_candidate(
        self,
        snapshot: CandidateSessionSnapshot,
        *,
        attempt_id: str,
        telegram_user_id: int,
    ) -> RemoteAuthServerVerification:
        state = snapshot.persistence_json()
        self.verified_states.append(state)
        if "anonymous" in state:
            return RemoteAuthServerVerification(
                ServerSessionProbeOutcome.SIGNED_OUT,
                _safe_evidence(),
            )
        receipt = RemoteAuthServerReceipt(
            attempt_id=attempt_id,
            telegram_user_id=telegram_user_id,
            contract_version="booking-account-session-v2",
            verified_at=NOW,
            expires_at=NOW + timedelta(seconds=30),
            verifier="booking_server_session_v2",
            _snapshot_hmac=b"h" * 32,
            _nonce=b"n" * 32,
        )
        return RemoteAuthServerVerification(
            ServerSessionProbeOutcome.AUTHENTICATED,
            _safe_evidence(),
            receipt,
        )

    def consume_receipt(self, *_args: Any, **_kwargs: Any) -> bool:
        self.consumed = True
        return True


@pytest.mark.parametrize("login_device", list(LoginDevice))
def test_runner_uses_server_evidence_without_page_inspection_or_reload(
    monkeypatch: Any,
    login_device: LoginDevice,
    forbidden_model_calls: Mock,
) -> None:
    from playwright import sync_api

    from booksaver.infrastructure.remote_auth import browser_runner

    browser = _RunnerBrowser()
    playwright = _RunnerPlaywright(browser)
    context = _RunnerContext(["anonymous", "anonymous", "authenticated", "authenticated"])
    browser.context = context
    verifier = _RunnerVerifier(ServerSessionProbeOutcome.SIGNED_OUT)
    verifier_inputs: list[tuple[Any, ...]] = []

    def make_verifier(*args: Any) -> _RunnerVerifier:
        verifier_inputs.append(args)
        return verifier

    processes: list[_RunnerProcess] = []
    commands: list[list[str]] = []

    def spawn(command: list[str]) -> _RunnerProcess:
        commands.append(command)
        process = _RunnerProcess()
        processes.append(process)
        return process

    monkeypatch.setattr(sync_api, "sync_playwright", lambda: _RunnerPlaywrightStarter(playwright))
    monkeypatch.setattr(browser_runner, "new_mobile_context", lambda *_args: context)
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_require_tools", lambda _self: None)
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_spawn", staticmethod(spawn))
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_wait_started", staticmethod(lambda _p: None))
    monkeypatch.setattr(
        SystemRemoteBrowserRunner,
        "_terminate",
        staticmethod(lambda items: [item.terminate() for item in items]),
    )
    ready: list[bool] = []
    finalizing: list[bool] = []
    runner = SystemRemoteBrowserRunner(
        RemoteAuthSettings(),
        MobileWebSettings(),
        server_verifier_factory=make_verifier,  # type: ignore[arg-type]
    )
    work = RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws",
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
        cancel_event=_NoWaitEvent(),  # type: ignore[arg-type]
        login_device=login_device,
    )

    result = runner.run(
        work,
        _NoWaitEvent(),
        lambda: ready.append(True),
        lambda: finalizing.append(True) or True,
    )

    width, height = login_device.display_size
    assert commands[0][:4] == ["Xvfb", ":99", "-screen", "0"]
    assert commands[0][4] == f"{width}x{height}x24"
    vnc = next(command for command in commands if command[0] == "x11vnc")
    assert "-skip_lockkeys" in vnc
    # Touch viewers stream no pointer; desktop keeps the arrow.
    assert ("-nocursor" in vnc) is (login_device is LoginDevice.MOBILE)
    assert f"--window-size={width},{height}" in playwright.chromium.launch_options["args"]
    assert len(verifier_inputs) == 1
    assert verifier_inputs[0] == (browser, MobileWebSettings(), DESCRIPTOR, work)
    if login_device is LoginDevice.DESKTOP:
        assert browser.context_options[0]["is_mobile"] is False
        assert browser.context_options[0]["has_touch"] is False
        assert "user_agent" not in browser.context_options[0]
        assert browser.context_options[0]["no_viewport"] is True
    # Every device streams a fullscreen window: no tab strip or address bar on phones either.
    assert context.cdp.calls == [
        ("Browser.getWindowForTarget", None),
        ("Browser.setWindowBounds", {"windowId": 7, "bounds": {"windowState": "fullscreen"}}),
    ]
    assert context.cdp.detached
    assert result.status is RemoteAuthStatus.SUCCEEDED
    assert result.cookies_json == '{"state":"authenticated"}'
    assert ready == [True]
    assert finalizing == [True]
    assert verifier.verified_states == [
        '{"state":"anonymous"}',
        '{"state":"authenticated"}',
    ]
    assert verifier.consumed
    assert context.page.goto_calls == [
        (
            "https://account.booking.com/sign-in",
            {"timeout": 45_000, "wait_until": "domcontentloaded"},
        )
    ]
    assert context.closed and browser.closed and playwright.stopped
    assert all(process.terminated for process in processes)


def test_runner_refuses_to_admit_viewer_when_negative_baseline_changes(
    monkeypatch: Any,
    forbidden_model_calls: Mock,
) -> None:
    from playwright import sync_api

    from booksaver.infrastructure.remote_auth import browser_runner

    browser = _RunnerBrowser()
    playwright = _RunnerPlaywright(browser)
    context = _RunnerContext(["unused"])
    verifier = _RunnerVerifier(ServerSessionProbeOutcome.CONTRACT_CHANGED)
    monkeypatch.setattr(sync_api, "sync_playwright", lambda: _RunnerPlaywrightStarter(playwright))
    monkeypatch.setattr(browser_runner, "new_mobile_context", lambda *_args: context)
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_require_tools", lambda _self: None)
    monkeypatch.setattr(
        SystemRemoteBrowserRunner, "_spawn", staticmethod(lambda _cmd: _RunnerProcess())
    )
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_wait_started", staticmethod(lambda _p: None))
    runner = SystemRemoteBrowserRunner(
        RemoteAuthSettings(),
        MobileWebSettings(),
        server_verifier_factory=lambda *_args: verifier,  # type: ignore[arg-type]
    )
    ready: list[bool] = []

    result = runner.run(
        RemoteBrowserWork(
            attempt_id="attempt-1",
            telegram_user_id=42,
            websocket_token="ws",
            expires_at=datetime.now(UTC) + timedelta(minutes=5),
            cancel_event=_NoWaitEvent(),  # type: ignore[arg-type]
        ),
        _NoWaitEvent(),
        lambda: ready.append(True),
        lambda: True,
    )

    assert result.failure is RemoteAuthFailure.VERIFICATION_CONTRACT_CHANGED
    assert ready == []
    assert context.page.goto_calls == []
    assert browser.closed and playwright.stopped


@pytest.mark.parametrize("login_device", list(LoginDevice))
def test_login_context_uses_server_owned_profile_and_configured_locale(
    login_device: LoginDevice,
) -> None:
    settings = MobileWebSettings(locale="de-DE", timezone_id="Europe/Berlin")
    runner = SystemRemoteBrowserRunner(RemoteAuthSettings(), settings)
    browser = _RunnerBrowser()

    runner._new_login_context(browser, DESCRIPTOR, login_device)  # noqa: SLF001

    assert len(browser.context_options) == 1
    options = browser.context_options[0]
    if login_device is LoginDevice.MOBILE:
        expected = settings.context_options(DESCRIPTOR)
        # The page viewport equals the framebuffer so the stream has no dead margin.
        expected.update(
            viewport={"width": 480, "height": 960}, screen={"width": 480, "height": 960}
        )
        assert options == expected
        runner._new_login_context(browser, DESCRIPTOR, login_device, (480, 720))  # noqa: SLF001
        assert browser.context_options[1]["viewport"] == {"width": 480, "height": 720}
        assert browser.context_options[1]["screen"] == {"width": 480, "height": 720}
        assert browser.context_options[1]["user_agent"] == expected["user_agent"]
    else:
        assert options == {
            "no_viewport": True,
            "screen": {"width": 1280, "height": 800},
            "is_mobile": False,
            "has_touch": False,
            "locale": "de-DE",
            "timezone_id": "Europe/Berlin",
        }


@pytest.mark.parametrize("stop_reason", ["cancel", "shutdown", "expiry"])
def test_runner_does_not_start_tools_for_stopped_attempt(
    monkeypatch: Any, stop_reason: str,
) -> None:
    def tools_must_not_start(_self: Any) -> None:
        raise AssertionError("Stopped attempts must not initialize the browser stack")

    monkeypatch.setattr(SystemRemoteBrowserRunner, "_require_tools", tools_must_not_start)
    cancel = threading.Event()
    shutdown = threading.Event()
    if stop_reason == "cancel":
        cancel.set()
    if stop_reason == "shutdown":
        shutdown.set()
    expires = datetime.now(UTC) + timedelta(minutes=-1 if stop_reason == "expiry" else 5)
    runner = SystemRemoteBrowserRunner(RemoteAuthSettings(), MobileWebSettings())
    callbacks: list[str] = []
    result = runner.run(
        RemoteBrowserWork("attempt", 42, "token", expires, cancel, LoginDevice.DESKTOP),
        shutdown,
        lambda: callbacks.append("ready"),
        lambda: callbacks.append("finalizing") or True,
    )
    expected = RemoteAuthStatus.EXPIRED if stop_reason == "expiry" else RemoteAuthStatus.CANCELLED
    assert result.status is expected
    assert callbacks == []


class _FakeWorker:
    instances: list[_FakeWorker] = []
    recycled = True

    def __init__(self, base_url: str, fail_start: bool = False) -> None:
        self.base_url = base_url
        self.browser_endpoint = "ws://booksaver-login:3000/"
        self.started: list[RemoteBrowserWork] = []
        self.ended = False
        self.fail_start = fail_start
        _FakeWorker.instances.append(self)

    def start(self, work: RemoteBrowserWork) -> None:
        if self.fail_start:
            from booksaver.infrastructure.remote_auth.login_worker import LoginWorkerError

            raise LoginWorkerError("refused")
        self.started.append(work)

    def end(self) -> None:
        self.ended = True

    def health(self) -> dict[str, Any]:
        return {"boot": "before", "busy": False}

    def confirm_recycled(self, before: dict[str, Any] | None) -> bool:
        self.checked_against = before
        return _FakeWorker.recycled


def _remote_runner(
    monkeypatch: Any,
    cookie_states: list[str],
    *,
    fail_start: bool = False,
    on_worker_stuck: Any = None,
) -> tuple[SystemRemoteBrowserRunner, _RunnerPlaywright, _RunnerContext, list[Any]]:
    from playwright import sync_api

    from booksaver.infrastructure.remote_auth import browser_runner

    browser = _RunnerBrowser()
    playwright = _RunnerPlaywright(browser)
    context = _RunnerContext(cookie_states)
    browser.context = context
    verifier_inputs: list[Any] = []
    verifier = _RunnerVerifier(ServerSessionProbeOutcome.SIGNED_OUT)

    def make_verifier(*args: Any) -> _RunnerVerifier:
        verifier_inputs.append(args)
        return verifier

    def no_local_display(*_args: Any) -> None:
        raise AssertionError("remote mode must not start a local display or tools")

    _FakeWorker.instances = []
    monkeypatch.setattr(
        browser_runner,
        "LoginWorkerClient",
        lambda url: _FakeWorker(url, fail_start=fail_start),
    )
    monkeypatch.setattr(sync_api, "sync_playwright", lambda: _RunnerPlaywrightStarter(playwright))
    monkeypatch.setattr(browser_runner, "new_mobile_context", lambda *_args: context)
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_require_tools", no_local_display)
    monkeypatch.setattr(SystemRemoteBrowserRunner, "_spawn", staticmethod(no_local_display))
    runner = SystemRemoteBrowserRunner(
        RemoteAuthSettings(browser_worker_url="http://booksaver-login:7000"),
        MobileWebSettings(),
        server_verifier_factory=make_verifier,  # type: ignore[arg-type]
        on_worker_stuck=on_worker_stuck,
    )
    return runner, playwright, context, verifier_inputs


def _remote_work() -> RemoteBrowserWork:
    return RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws",
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
        cancel_event=_NoWaitEvent(),  # type: ignore[arg-type]
    )


def test_remote_runner_drives_worker_browser_and_verifies_locally(monkeypatch: Any) -> None:
    runner, playwright, context, verifier_inputs = _remote_runner(
        monkeypatch, ["anonymous", "authenticated", "authenticated"]
    )
    work = _remote_work()

    result = runner.run(work, _NoWaitEvent(), lambda: None, lambda: True)

    assert result.status is RemoteAuthStatus.SUCCEEDED
    assert result.cookies_json == '{"state":"authenticated"}'
    worker = _FakeWorker.instances[0]
    assert worker.base_url == "http://booksaver-login:7000"
    assert worker.started == [work] and worker.ended
    endpoint, options = playwright.chromium.connect_calls[0]
    assert endpoint == "ws://booksaver-login:3000/"
    launch = json.loads(options["headers"]["x-playwright-launch-options"])
    # The daemon's environment never travels to the login container.
    assert launch["headless"] is False and "env" not in launch
    assert "--kiosk" in launch["args"]
    # The deciding probes run in the daemon's own headless browser, not the login browser.
    assert playwright.chromium.launch_options == {"headless": True}
    local = playwright.chromium.local_browser
    assert local is not None and verifier_inputs[0][0] is local
    assert verifier_inputs[0][0] is not playwright.chromium.browser
    assert context.closed and playwright.chromium.browser.closed and local.closed


def test_remote_runner_fails_closed_when_worker_refuses(monkeypatch: Any) -> None:
    runner, playwright, _context, _inputs = _remote_runner(
        monkeypatch, ["unused"], fail_start=True
    )

    result = runner.run(_remote_work(), _NoWaitEvent(), lambda: None, lambda: True)

    assert result.status is RemoteAuthStatus.FAILED
    assert result.failure is RemoteAuthFailure.SETUP_FAILED
    assert playwright.chromium.connect_calls == []
    assert playwright.chromium.launch_options == {}
    assert _FakeWorker.instances[0].ended


def test_remote_runner_fails_when_login_browser_disconnects(monkeypatch: Any) -> None:
    runner, playwright, _context, _inputs = _remote_runner(monkeypatch, ["anonymous"])
    playwright.chromium.browser.connected = False
    ready: list[bool] = []

    result = runner.run(_remote_work(), _NoWaitEvent(), lambda: ready.append(True), lambda: True)

    assert result.failure is RemoteAuthFailure.BROWSER_FAILED
    assert ready == [True]
    assert _FakeWorker.instances[0].ended


def test_remote_runner_saves_nothing_while_local_probe_reads_signed_out(
    monkeypatch: Any,
) -> None:
    cancel = threading.Event()
    states = ["anonymous", "anonymous", "anonymous"]
    runner, _playwright, context, _inputs = _remote_runner(monkeypatch, list(states))

    def cookies() -> list[dict[str, str]]:
        if not context.cookie_states:
            cancel.set()
            return [{"state": "anonymous"}]
        return [{"state": context.cookie_states.pop(0)}]

    context.cookies = cookies  # type: ignore[method-assign]
    work = RemoteBrowserWork(
        attempt_id="attempt-1",
        telegram_user_id=42,
        websocket_token="ws",
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
        cancel_event=cancel,
    )
    finalizing: list[bool] = []

    result = runner.run(work, _NoWaitEvent(), lambda: None, lambda: finalizing.append(True) or True)

    assert result.status is RemoteAuthStatus.CANCELLED
    assert result.cookies_json is None
    assert finalizing == []


@pytest.mark.parametrize("recycled", [True, False])
def test_remote_runner_reports_a_worker_that_did_not_recycle(
    monkeypatch: Any, recycled: bool
) -> None:
    stuck = threading.Event()
    runner, playwright, _context, _inputs = _remote_runner(
        monkeypatch, ["anonymous"], on_worker_stuck=stuck.set
    )
    monkeypatch.setattr(_FakeWorker, "recycled", recycled)
    playwright.chromium.browser.connected = False

    result = runner.run(_remote_work(), _NoWaitEvent(), lambda: None, lambda: True)

    # The result is decided before the background check runs.
    assert result.failure is RemoteAuthFailure.BROWSER_FAILED
    assert stuck.wait(timeout=5) is not recycled
    assert _FakeWorker.instances[0].checked_against == {"boot": "before", "busy": False}
