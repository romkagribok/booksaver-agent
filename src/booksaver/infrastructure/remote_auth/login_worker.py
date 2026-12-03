"""Isolated login browser worker (ADR-067).

The worker runs in its own container with no BookSaver secret, configuration or data. The
daemon starts exactly one attempt on it, drives the browser over Playwright's remote protocol,
and ends the attempt; the worker then exits so the container restarts clean.
"""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import signal
import socket
import socketserver
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

from booksaver.application.remote_auth import ATTEMPT_LIFETIME_CEILING

if TYPE_CHECKING:
    from booksaver.application.remote_auth import RemoteBrowserWork

logger = logging.getLogger(__name__)

CONTROL_PORT = 7000
BROWSER_PORT = 3000
WEBSOCKET_PORT = 6080
DISPLAY = ":99"
# The worker's own watchdog: the longest an attempt can live once viewer activity has slid its
# deadline (ATTEMPT_LIFETIME_CEILING), plus a margin. The daemon ends attempts earlier.
MAX_ATTEMPT_SECONDS = int(ATTEMPT_LIFETIME_CEILING.total_seconds()) + 60
_TOKEN = re.compile(r"[A-Za-z0-9_-]{16,128}")
_MAX_BODY_BYTES = 1024
# A stalled control request is dropped after this long, so it cannot jam the loop (ADR-071).
CONTROL_REQUEST_TIMEOUT = 5


class LoginWorkerError(RuntimeError):
    pass


def validate_attempt(data: Any) -> tuple[str, tuple[int, int], bool, int]:
    """Return token, framebuffer, mobile flag and lifetime seconds, or raise ValueError."""
    if not isinstance(data, dict):
        raise ValueError("attempt must be an object")
    token = data.get("websocket_token")
    if not isinstance(token, str) or not _TOKEN.fullmatch(token):
        raise ValueError("invalid websocket token")
    width, height, seconds = (_integer(data.get(key)) for key in ("width", "height", "seconds"))
    device = data.get("device")
    if not (200 <= width <= 4096 and 200 <= height <= 4096):
        raise ValueError("framebuffer out of range")
    if device not in {"mobile", "desktop"}:
        raise ValueError("device must be mobile or desktop")
    if not 1 <= seconds <= MAX_ATTEMPT_SECONDS:
        raise ValueError("seconds out of range")
    return token, (width, height), device == "mobile", seconds


def _integer(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("width, height and seconds must be integers")
    return value


def child_environment(environ: dict[str, str]) -> dict[str, str]:
    # Defence in depth: even a misconfigured worker never hands a BookSaver secret to Chromium.
    env = {key: value for key, value in environ.items() if not key.startswith("BOOKSAVER_")}
    env["DISPLAY"] = DISPLAY
    return env


class _Worker:
    def __init__(self, temp_dir: Path) -> None:
        self.temp_dir = temp_dir
        self.processes: list[subprocess.Popen[bytes]] = []
        self.deadline: float | None = None
        self.done = False
        # Lets the daemon tell a restarted worker from one that never exited (ADR-071).
        self.boot = secrets.token_hex(8)

    @property
    def busy(self) -> bool:
        return self.deadline is not None and not self.done

    def start(self, data: Any) -> None:
        from booksaver.domain.remote_auth import LoginDevice

        from .browser_runner import (
            display_commands,
            require_display_tools,
            spawn,
            wait_started,
            write_token_file,
        )

        token, framebuffer, mobile, seconds = validate_attempt(data)
        require_display_tools()
        env = child_environment(dict(os.environ))
        token_file = self.temp_dir / "websockify.tokens"
        write_token_file(token_file, token)
        self.deadline = time.monotonic() + seconds
        device = LoginDevice.MOBILE if mobile else LoginDevice.DESKTOP
        commands = display_commands(DISPLAY, framebuffer, device, token_file, WEBSOCKET_PORT)
        commands.append(
            [
                "playwright",
                "run-server",
                "--host",
                "0.0.0.0",
                "--port",
                str(BROWSER_PORT),
                "--max-clients",
                "1",
                # Lets the daemon, the only client on the private network, pass kiosk arguments.
                "--unsafe",
            ]
        )
        for command in commands:
            self.processes.append(spawn(command, env))
            wait_started(self.processes[-1])
        _wait_for_port(BROWSER_PORT, timeout=20)

    def should_exit(self) -> bool:
        if self.done:
            return True
        if self.deadline is None:
            return False
        if time.monotonic() >= self.deadline:
            logger.info("Login worker attempt reached its deadline")
            return True
        return any(process.poll() is not None for process in self.processes)

    def stop(self) -> None:
        from .browser_runner import terminate

        terminate(self.processes)


def _wait_for_port(port: int, timeout: float) -> None:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("Playwright server did not start")


def _handler(worker: _Worker) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        timeout = CONTROL_REQUEST_TIMEOUT

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return  # request lines are not logged

        def _reply(self, status: int) -> None:
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            if self.path != "/health":
                self._reply(404)
                return
            body = json.dumps({"boot": worker.boot, "busy": worker.busy}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/end":
                worker.done = True
                self._reply(204)
                return
            if self.path != "/attempt":
                self._reply(404)
                return
            if worker.deadline is not None or worker.done:
                self._reply(409)  # one attempt per container life
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= _MAX_BODY_BYTES:
                    raise ValueError("body size")
                worker.start(json.loads(self.rfile.read(length)))
            except ValueError:
                self._reply(400)
                worker.done = worker.deadline is not None
                return
            except Exception as exc:
                logger.warning("Login worker start ended with %s", type(exc).__name__)
                worker.done = True
                self._reply(500)
                return
            self._reply(204)

    return Handler


def run_worker(host: str = "0.0.0.0", port: int = CONTROL_PORT) -> int:
    """Serve one attempt, then exit. Returns the process exit code."""
    stop = threading.Event()
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_args: stop.set())
    with tempfile.TemporaryDirectory(prefix="booksaver-login-") as temp_raw:
        worker = _Worker(Path(temp_raw))
        server = HTTPServer((host, port), _handler(worker))
        server.timeout = 1
        try:
            while not stop.is_set() and not worker.should_exit():
                server.handle_request()
        finally:
            server.server_close()
            worker.stop()
    return 0


class LoginWorkerClient:
    """The daemon's side of the control endpoint."""

    def __init__(self, base_url: str, timeout: float = 30) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        host = urlparse(self._base_url).hostname
        self.browser_endpoint = f"ws://{host}:{BROWSER_PORT}/"

    def start(self, work: RemoteBrowserWork) -> None:
        width, height = work.framebuffer
        body = {
            "websocket_token": work.websocket_token,
            "width": width,
            "height": height,
            "device": work.login_device.value,
            # Not work.expires_at: viewer activity slides that deadline (Codex review, PR #140).
            # The daemon enforces it and ends the attempt; this is only the worker's watchdog.
            "seconds": MAX_ATTEMPT_SECONDS,
        }
        status = self._post("/attempt", json.dumps(body).encode())
        if status == 409:
            # A previous attempt still holds the worker (e.g. a daemon restart): recycle it.
            self.end()
        if status != 204:
            raise LoginWorkerError(f"login worker refused the attempt ({status})")

    def end(self) -> None:
        try:
            self._post("/end", b"")
        except Exception as exc:
            logger.info("Login worker end ended with %s", type(exc).__name__)

    def health(self) -> dict[str, Any] | None:
        """The worker's boot identifier and busy flag, or None when it does not answer."""
        try:
            url = self._base_url + "/health"
            with urllib.request.urlopen(url, timeout=CONTROL_REQUEST_TIMEOUT) as response:  # noqa: S310
                data = json.loads(response.read(1024))
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def confirm_recycled(
        self, before: dict[str, Any] | None, timeout: float = 90, interval: float = 2
    ) -> bool:
        """Wait for an answer from a new worker process; False if it never comes.

        A new boot identifier is enough: the next login may already hold the restarted worker
        (Codex review, PR #147).
        """
        old_boot = before.get("boot") if before else None
        end = time.monotonic() + timeout
        while True:
            now = self.health()
            if now is not None and now.get("boot") not in (None, old_boot):
                return True
            if time.monotonic() >= end:
                return False
            time.sleep(interval)

    def _post(self, path: str, body: bytes) -> int:
        request = urllib.request.Request(
            self._base_url + path,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:  # noqa: S310
                return int(response.status)
        except urllib.error.HTTPError as exc:
            return int(exc.code)


class _ReusableThreadingServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class StreamPassthrough:
    """Copies the viewer's WebSocket bytes from the daemon's port to the worker, unread."""

    def __init__(self, listen: tuple[str, int], upstream: tuple[str, int]) -> None:
        upstream_address = upstream

        class Handler(socketserver.BaseRequestHandler):
            def handle(self) -> None:
                try:
                    with socket.create_connection(upstream_address, timeout=5) as up:
                        up.settimeout(None)
                        back = threading.Thread(target=_pipe, args=(up, self.request), daemon=True)
                        back.start()
                        _pipe(self.request, up)
                        back.join()
                except OSError:
                    pass

        self._server = _ReusableThreadingServer(listen, Handler)
        self.address = self._server.server_address

    def serve_in_background(self) -> threading.Thread:
        thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        thread.start()
        return thread

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def _pipe(source: socket.socket, target: socket.socket) -> None:
    try:
        while data := source.recv(65536):
            target.sendall(data)
    except OSError:
        pass
    finally:
        try:
            target.shutdown(socket.SHUT_WR)
        except OSError:
            pass
