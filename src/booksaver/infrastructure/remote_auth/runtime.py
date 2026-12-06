from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import cast
from urllib.parse import urlparse

from booksaver.application.dom_incident import DomIncidentRecorder, DomIncidentRepository
from booksaver.application.remote_auth import RemoteAuthenticationManager
from booksaver.application.user_sessions import UserSessionService
from booksaver.domain.dom_incident import IncidentDraft
from booksaver.domain.models import Config
from booksaver.infrastructure.persistence.dom_incident import SqliteDomIncidentRepository
from booksaver.infrastructure.persistence.encrypted_diagnostics import (
    EncryptedDiagnosticStore,
)
from booksaver.infrastructure.persistence.encrypted_session_store import (
    EncryptedUserSessionRepository,
)
from booksaver.infrastructure.persistence.sqlite_store import SqliteStore, SqliteUserRepository
from booksaver.infrastructure.telegram.client import TelegramBotClient
from booksaver.infrastructure.telegram.connect_command import ReconnectNotifier

from .browser_runner import SystemRemoteBrowserRunner
from .gateway import RemoteAuthGatewayRunner, RemoteAuthHttpApp
from .login_worker import WEBSOCKET_PORT, LoginWorkerClient, StreamPassthrough
from .telegram_init_data import TelegramInitDataVerifier

logger = logging.getLogger(__name__)

WORKER_STUCK_MESSAGE = (
    "BookSaver: the login browser container did not restart after a login attempt, so new "
    "logins may fail. Restart it on the server, from the folder that holds BookSaver's "
    "compose file: docker compose restart booksaver-login"
)
WORKER_STUCK_ALERT_INTERVAL_SECONDS = 1800


def worker_stuck_alert(
    send: Callable[[str], None], clock: Callable[[], float] = time.monotonic
) -> Callable[[], None]:
    """Log every stuck worker and pass at most one message per interval to the owner."""
    last_sent: list[float] = []
    lock = threading.Lock()

    def alert() -> None:
        logger.warning("Login worker did not recycle after an attempt")
        with lock:
            now = clock()
            if last_sent and now - last_sent[0] < WORKER_STUCK_ALERT_INTERVAL_SECONDS:
                return
            last_sent[:] = [now]
        try:
            send(WORKER_STUCK_MESSAGE)
        except Exception as exc:
            logger.warning("Login worker alert ended with %s", type(exc).__name__)

    return alert


@dataclass(frozen=True)
class RemoteAuthRuntime:
    manager: RemoteAuthenticationManager
    reconnect_notifier: ReconnectNotifier
    gateway: RemoteAuthGatewayRunner
    passthrough: StreamPassthrough | None = None

    def run(self, stop_event: threading.Event) -> None:
        if self.passthrough is not None:
            self.passthrough.serve_in_background()
        try:
            self.gateway.run(stop_event)
        finally:
            self.manager.stop_all()
            if self.passthrough is not None:
                self.passthrough.close()


def build_remote_auth_runtime(
    config: Config,
    db_path: Path,
    stop_event: threading.Event,
    bot_token: str,
    client: TelegramBotClient,
    browser_gate: threading.Lock,
    on_connected: Callable[[int], None] | None = None,
) -> RemoteAuthRuntime:
    settings = config.remote_auth_settings
    reconnect = ReconnectNotifier(
        db_path=db_path,
        client=client,
        bot_settings=config.telegram_bot_settings,
    )

    def _capture(telegram_user_id: int, cookies_json: str) -> object:
        with SqliteStore(db_path) as store:
            service = UserSessionService(
                SqliteUserRepository(store),
                EncryptedUserSessionRepository(config.data_directory),
            )
            return service.import_cookies(telegram_user_id, cookies_json)

    def _notify(chat_id: int, message: str) -> None:
        client.send_message(chat_id, message)

    def _connected(telegram_user_id: int) -> None:
        with SqliteStore(db_path) as store:
            user = SqliteUserRepository(store).get_by_telegram_id(telegram_user_id)
        if user is not None:
            reconnect.clear(user.user_id)
            if on_connected is not None:
                on_connected(telegram_user_id)

    def _source_user_id(telegram_user_id: int) -> int | None:
        with SqliteStore(db_path) as store:
            user = SqliteUserRepository(store).get_by_telegram_id(telegram_user_id)
        return user.user_id if user is not None else None

    def _record_incident(draft: IncidentDraft) -> None:
        # The runner invokes this sink only after Playwright/display cleanup.
        with SqliteStore(db_path) as store:
            DomIncidentRecorder(
                incidents=cast(
                    DomIncidentRepository,
                    SqliteDomIncidentRepository(store),
                ),
                diagnostics=EncryptedDiagnosticStore(store),
            ).record_safely(draft)

    owner_chat_id = config.telegram_bot_settings.owner_chat_id
    on_worker_stuck = None
    if settings.browser_worker_url is not None and owner_chat_id is not None:
        on_worker_stuck = worker_stuck_alert(lambda text: _notify(owner_chat_id, text))

    manager = RemoteAuthenticationManager(
        settings=settings,
        runner=SystemRemoteBrowserRunner(
            settings,
            config.mobile_web_settings,
            source_user_resolver=_source_user_id,
            on_worker_stuck=on_worker_stuck,
        ),
        daemon_stop_event=stop_event,
        capture_session=_capture,
        notify_user=_notify,
        on_success=_connected,
        browser_gate=browser_gate,
        incident_sink=_record_incident,
    )
    verifier = TelegramInitDataVerifier(
        bot_token,
        max_age_seconds=settings.telegram_init_max_age_seconds,
    )
    gateway = RemoteAuthGatewayRunner(
        settings,
        RemoteAuthHttpApp(settings, manager, verifier),
    )
    passthrough = None
    if settings.browser_worker_url is not None:
        # A worker attempt left over from before a daemon restart would refuse the next one.
        LoginWorkerClient(settings.browser_worker_url).end()
        worker_host = urlparse(settings.browser_worker_url).hostname or ""
        passthrough = StreamPassthrough(
            (settings.listen_host, settings.websocket_port),
            (worker_host, WEBSOCKET_PORT),
        )
    return RemoteAuthRuntime(manager, reconnect, gateway, passthrough)
