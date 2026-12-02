from __future__ import annotations

import hmac
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum, StrEnum
from pathlib import Path
from urllib.parse import urlparse

REMOTE_AUTH_SERVER_CONTRACT_VERSION = "booking-account-session-v2"
REMOTE_AUTH_SERVER_VERIFIER = "booking_server_session_v2"


class LoginDevice(StrEnum):
    """Untrusted presentation hint restricted to server-owned Chromium profiles."""

    MOBILE = "mobile"
    DESKTOP = "desktop"

    @classmethod
    def from_hint(cls, value: object) -> LoginDevice:
        return cls.DESKTOP if isinstance(value, str) and value == "desktop" else cls.MOBILE

    @property
    def display_size(self) -> tuple[int, int]:
        return (1280, 800) if self is LoginDevice.DESKTOP else (480, 960)

    def framebuffer_for(self, viewer_area: object) -> tuple[int, int]:
        """Framebuffer matching the touch viewer's area, so the fitted stream has no
        letterbox bars and a tablet is not a blown-up phone page. Width follows the viewer
        (phones stay at 480, tablets up to 1024); height follows the aspect within bounds.
        Any invalid or absent hint yields the default size. Presentation only, never identity."""
        default_width, default_height = self.display_size
        if self is LoginDevice.DESKTOP:
            return default_width, default_height
        if not isinstance(viewer_area, dict):
            return default_width, default_height
        try:
            area_width = int(viewer_area.get("width"))  # type: ignore[arg-type]
            area_height = int(viewer_area.get("height"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return default_width, default_height
        if not (200 <= area_width <= 4000 and 200 <= area_height <= 4000):
            return default_width, default_height
        width = max(default_width, min(1024, area_width))
        height = round(width * area_height / area_width)
        return width, max(640, min(1200, height))


class RemoteAuthStatus(Enum):
    STARTING = "starting"
    READY = "ready"
    CONNECTED = "connected"
    FINALIZING = "finalizing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in {
            RemoteAuthStatus.SUCCEEDED,
            RemoteAuthStatus.FAILED,
            RemoteAuthStatus.EXPIRED,
            RemoteAuthStatus.CANCELLED,
        }


class RemoteAuthFailure(Enum):
    SETUP_FAILED = "setup_failed"
    BROWSER_FAILED = "browser_failed"
    CAPTURE_REJECTED = "capture_rejected"
    ACCESS_REVOKED = "access_revoked"
    VERIFICATION_CONTRACT_CHANGED = "verification_contract_changed"
    VERIFICATION_UNAVAILABLE = "verification_unavailable"
    VERIFICATION_BLOCKED = "verification_blocked"
    VERIFICATION_RECEIPT_REJECTED = "verification_receipt_rejected"


class ServerSessionProbeOutcome(Enum):
    SIGNED_OUT = "signed_out"
    AUTHENTICATED = "authenticated"
    CONTRACT_CHANGED = "contract_changed"
    BLOCKED_REDIRECT = "blocked_redirect"
    CHALLENGE = "challenge"
    UNAVAILABLE = "unavailable"


class ServerStatusClass(Enum):
    SUCCESS = "success"
    REDIRECTION = "redirection"
    CLIENT_ERROR = "client_error"
    SERVER_ERROR = "server_error"
    UNAVAILABLE = "unavailable"


class ServerMediaClass(Enum):
    HTML = "html"
    OTHER = "other"
    MISSING = "missing"


class ServerRedirectClass(Enum):
    NONE = "none"
    BOOKING_OAUTH = "booking_oauth"
    OTHER_BOOKING = "other_booking"
    EXTERNAL = "external"
    INVALID = "invalid"


class ServerSizeClass(Enum):
    EMPTY = "empty"
    BOUNDED = "bounded"
    OVERSIZED = "oversized"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class SafeServerEvidence:
    """Content-free server response classification safe for diagnostics."""

    contract_version: str
    status: ServerStatusClass
    media: ServerMediaClass
    redirect: ServerRedirectClass
    size: ServerSizeClass

    def __post_init__(self) -> None:
        if self.contract_version != REMOTE_AUTH_SERVER_CONTRACT_VERSION:
            raise ValueError("unsupported remote-auth server contract version")


@dataclass(frozen=True, slots=True)
class RemoteAuthServerReceipt:
    """Short-lived authority for one exact cookie snapshot.

    Secret-derived fields are deliberately excluded from repr and diagnostics.
    One-use state is owned by the attempt-local verifier that issued the receipt.
    """

    attempt_id: str
    telegram_user_id: int
    contract_version: str
    verified_at: datetime
    expires_at: datetime
    verifier: str
    _snapshot_hmac: bytes = field(repr=False)
    _nonce: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if not self.attempt_id or self.telegram_user_id < 1:
            raise ValueError("remote-auth receipt requires an attempt and caller")
        if self.contract_version != REMOTE_AUTH_SERVER_CONTRACT_VERSION:
            raise ValueError("unsupported remote-auth receipt contract")
        for label, value in (
            ("verified_at", self.verified_at),
            ("expires_at", self.expires_at),
        ):
            if value.tzinfo is None or value.utcoffset() != UTC.utcoffset(value):
                raise ValueError(f"{label} must be a timezone-aware UTC datetime")
        if self.expires_at <= self.verified_at:
            raise ValueError("remote-auth receipt expiry must follow verification")
        if self.verifier != REMOTE_AUTH_SERVER_VERIFIER:
            raise ValueError("unsupported remote-auth receipt verifier")
        if len(self._snapshot_hmac) != 32 or len(self._nonce) != 32:
            raise ValueError("remote-auth receipt secret bindings are malformed")

    def matches_snapshot_hmac(self, value: bytes) -> bool:
        return hmac.compare_digest(self._snapshot_hmac, value)


@dataclass(frozen=True, slots=True)
class RemoteAuthServerVerification:
    outcome: ServerSessionProbeOutcome
    evidence: SafeServerEvidence
    receipt: RemoteAuthServerReceipt | None = None

    def __post_init__(self) -> None:
        authenticated = self.outcome is ServerSessionProbeOutcome.AUTHENTICATED
        if authenticated != (self.receipt is not None):
            raise ValueError("only authenticated server evidence may carry a receipt")


@dataclass(frozen=True)
class RemoteAuthSettings:
    enabled: bool = False
    public_url: str | None = None
    listen_host: str = "0.0.0.0"
    listen_port: int = 8080
    websocket_port: int = 6080
    session_timeout_seconds: int = 600
    telegram_init_max_age_seconds: int = 300
    novnc_root: Path = Path("/usr/share/novnc")
    display: str = ":99"
    # Isolated login worker (ADR-067); unset keeps the in-process browser for development.
    browser_worker_url: str | None = None

    def __post_init__(self) -> None:
        if self.enabled:
            if self.public_url is None:
                raise ValueError("remote_auth.public_url is required when enabled")
            parsed = urlparse(self.public_url)
            if (
                parsed.scheme != "https"
                or not parsed.netloc
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path not in {"", "/"}
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError(
                    "remote_auth.public_url must be an HTTPS origin without credentials, "
                    "query, or fragment"
                )
        if not self.listen_host.strip():
            raise ValueError("remote_auth.listen_host must be non-empty")
        for label, value in (
            ("listen_port", self.listen_port),
            ("websocket_port", self.websocket_port),
        ):
            if not 1 <= value <= 65535:
                raise ValueError(f"remote_auth.{label} must be between 1 and 65535")
        if self.listen_port == self.websocket_port:
            raise ValueError("remote_auth listen and websocket ports must differ")
        if not 120 <= self.session_timeout_seconds <= 1800:
            raise ValueError("remote_auth.session_timeout_seconds must be between 120 and 1800")
        if not 60 <= self.telegram_init_max_age_seconds <= 900:
            raise ValueError("remote_auth.telegram_init_max_age_seconds must be between 60 and 900")
        if not self.display.startswith(":") or not self.display[1:].isdigit():
            raise ValueError("remote_auth.display must look like ':99'")
        if self.browser_worker_url is not None:
            worker = urlparse(self.browser_worker_url)
            if (
                worker.scheme != "http"
                or not worker.hostname
                or worker.username is not None
                or worker.password is not None
                or worker.path not in {"", "/"}
                or worker.query
                or worker.fragment
            ):
                raise ValueError(
                    "remote_auth.browser_worker_url must be an http origin such as "
                    "'http://booksaver-login:7000'"
                )

    @property
    def base_url(self) -> str:
        if self.public_url is None:
            raise RuntimeError("Remote authentication has no public URL")
        return self.public_url.rstrip("/")


@dataclass(frozen=True)
class AttemptLaunch:
    url: str
    expires_at: datetime


@dataclass(frozen=True)
class ViewerGrant:
    session_token: str
    expires_at: datetime


@dataclass(frozen=True)
class ViewerState:
    status: RemoteAuthStatus
    expires_at: datetime
    websocket_path: str | None = None
    websocket_token: str | None = None
    message: str | None = None
    # Negotiated framebuffer, so a resumed or reopened viewer can size its stream.
    display_size: tuple[int, int] | None = None


@dataclass(frozen=True)
class TelegramMiniAppIdentity:
    telegram_user_id: int
    authenticated_at: datetime
