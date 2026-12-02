from __future__ import annotations

import json
import socket
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from booksaver.application.remote_auth import RemoteBrowserWork
from booksaver.domain.remote_auth import LoginDevice, RemoteAuthSettings
from booksaver.infrastructure.remote_auth import login_worker
from booksaver.infrastructure.remote_auth.login_worker import (
    MAX_ATTEMPT_SECONDS,
    LoginWorkerClient,
    LoginWorkerError,
    StreamPassthrough,
    child_environment,
    validate_attempt,
)

TOKEN = "t" * 43
GOOD = {"websocket_token": TOKEN, "width": 480, "height": 960, "device": "mobile", "seconds": 1860}


def test_attempt_validation_accepts_bounded_input() -> None:
    assert validate_attempt(GOOD) == (TOKEN, (480, 960), True, 1860)
    assert validate_attempt({**GOOD, "device": "desktop"})[2] is False


@pytest.mark.parametrize(
    "change",
    [
        {"websocket_token": "short"},
        {"websocket_token": "bad token with spaces and more"},
        {"websocket_token": "x" * 129},
        {"width": 100},
        {"height": 5000},
        {"width": True},
        {"width": "480"},
        {"device": "tablet"},
        {"seconds": 0},
        {"seconds": MAX_ATTEMPT_SECONDS + 1},
    ],
)
def test_attempt_validation_rejects_unsafe_input(change: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        validate_attempt({**GOOD, **change})
    with pytest.raises(ValueError):
        validate_attempt([GOOD])


def test_child_environment_never_carries_booksaver_secrets() -> None:
    env = child_environment(
        {"PATH": "/usr/bin", "BOOKSAVER_SECRET_KEY": "k", "BOOKSAVER_TELEGRAM_BOT_TOKEN": "t"}
    )
    assert env == {"PATH": "/usr/bin", "DISPLAY": ":99"}


def _serve_worker(monkeypatch: Any, tmp_path: Path) -> tuple[Any, str, threading.Thread]:
    started: list[Any] = []

    def fake_start(self: Any, data: Any) -> None:
        validate_attempt(data)
        self.deadline = time.monotonic() + 600
        started.append(data)

    monkeypatch.setattr(login_worker._Worker, "start", fake_start)
    worker = login_worker._Worker(tmp_path)
    server = HTTPServer(("127.0.0.1", 0), login_worker._handler(worker))
    server.timeout = 0.2

    def loop() -> None:
        while not worker.should_exit():
            server.handle_request()
        server.server_close()

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    worker.started = started
    return worker, f"http://127.0.0.1:{server.server_address[1]}", thread


def _post(url: str, body: Any) -> int:
    import urllib.error
    import urllib.request

    data = json.dumps(body).encode() if body is not None else b""
    request = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return int(response.status)
    except urllib.error.HTTPError as exc:
        return int(exc.code)


def test_worker_serves_exactly_one_attempt_then_exits(monkeypatch: Any, tmp_path: Path) -> None:
    worker, url, thread = _serve_worker(monkeypatch, tmp_path)

    assert _post(url + "/attempt", {**GOOD, "width": 1}) == 400
    assert not worker.should_exit()  # a rejected request leaves the worker waiting, unused
    assert _post(url + "/attempt", GOOD) == 204
    assert _post(url + "/attempt", GOOD) == 409
    assert worker.started == [GOOD]
    assert _post(url + "/end", None) == 204
    thread.join(timeout=5)
    assert not thread.is_alive()


def test_worker_exits_at_deadline_or_when_a_child_dies(tmp_path: Path) -> None:
    worker = login_worker._Worker(tmp_path)
    assert not worker.should_exit()
    worker.deadline = time.monotonic() - 1
    assert worker.should_exit()

    class Dead:
        def poll(self) -> int:
            return 1

    worker = login_worker._Worker(tmp_path)
    worker.deadline = time.monotonic() + 600
    worker.processes = [Dead()]  # type: ignore[list-item]
    assert worker.should_exit()


class _Control(BaseHTTPRequestHandler):
    statuses: dict[str, int] = {}
    seen: list[tuple[str, bytes]] = []

    def log_message(self, *_args: Any) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        _Control.seen.append((self.path, body))
        self.send_response(_Control.statuses.get(self.path, 204))
        self.send_header("Content-Length", "0")
        self.end_headers()


@pytest.fixture
def control() -> Any:
    _Control.statuses = {}
    _Control.seen = []
    server = HTTPServer(("127.0.0.1", 0), _Control)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _work() -> RemoteBrowserWork:
    return RemoteBrowserWork(
        "attempt",
        42,
        TOKEN,
        datetime.now(UTC) + timedelta(minutes=10),
        threading.Event(),
        LoginDevice.DESKTOP,
    )


def test_client_starts_attempt_with_token_framebuffer_and_lifetime(control: str) -> None:
    client = LoginWorkerClient(control)
    assert client.browser_endpoint == "ws://127.0.0.1:3000/"

    client.start(_work())

    path, body = _Control.seen[0]
    sent = json.loads(body)
    assert path == "/attempt"
    assert validate_attempt(sent)[:3] == (TOKEN, (1280, 800), False)
    # The worker's watchdog covers the longest slid deadline, not the initial expiry.
    assert sent["seconds"] == MAX_ATTEMPT_SECONDS == 1860


def test_client_recycles_a_held_worker_and_fails_this_attempt(control: str) -> None:
    _Control.statuses = {"/attempt": 409}

    with pytest.raises(LoginWorkerError):
        LoginWorkerClient(control).start(_work())

    assert [path for path, _body in _Control.seen] == ["/attempt", "/end"]


def test_client_end_tolerates_an_unreachable_worker() -> None:
    LoginWorkerClient("http://127.0.0.1:9", timeout=1).end()


def test_passthrough_copies_bytes_both_ways() -> None:
    upstream = socket.socket()
    upstream.bind(("127.0.0.1", 0))
    upstream.listen()

    def echo() -> None:
        connection, _ = upstream.accept()
        with connection:
            connection.sendall(connection.recv(1024).upper())

    threading.Thread(target=echo, daemon=True).start()
    passthrough = StreamPassthrough(("127.0.0.1", 0), upstream.getsockname())
    passthrough.serve_in_background()
    try:
        with socket.create_connection(passthrough.address, timeout=5) as client:
            client.sendall(b"rfb bytes")
            assert client.recv(1024) == b"RFB BYTES"
    finally:
        passthrough.close()
        upstream.close()


def test_worker_url_must_be_a_plain_http_origin() -> None:
    url = "http://booksaver-login:7000"
    assert RemoteAuthSettings(browser_worker_url=url).browser_worker_url == url
    for bad in ("https://x:7000", "http://user:pw@x:7000", "http://x:7000/path", "booksaver-login"):
        with pytest.raises(ValueError):
            RemoteAuthSettings(browser_worker_url=bad)
