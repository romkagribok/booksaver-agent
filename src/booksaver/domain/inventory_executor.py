"""Provider-neutral inventory observations and separately code-owned reconciliation proofs.

The executor is an untrusted perception/navigation capability.  Its observations may prove only
positive reservation facts; they never declare monitoring eligibility. Only separately bound
code-owned coverage can authorize scoped absence (ADR049); model claims cannot (ADR039).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from .account_sync import ReservationLifecycle
from .browser_executor import (
    AllInEvidence,
    EvidenceCompleteness,
    ExecutionLimits,
    ExecutionUsage,
    ExecutorSafetyViolation,
    RedactedProvenance,
    RefundabilityEvidence,
    SessionLeaseReference,
)
from .car_rental import CarFacts
from .meal_plan import MAX_MEAL_PLAN_TEXT, MealPlan
from .value_objects import Money, Occupancy, ProductType

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
MAX_INVENTORY_ACTIONS = 40
MAX_INVENTORY_SECONDS = 300


@dataclass(frozen=True, slots=True)
class InventoryExecutionLimits(ExecutionLimits):
    """Inventory may traverse multiple reservations within the same time and cost caps."""

    max_actions: int = MAX_INVENTORY_ACTIONS
    timeout_seconds: int = MAX_INVENTORY_SECONDS

    def __post_init__(self) -> None:
        self._validate(
            maximum_actions=MAX_INVENTORY_ACTIONS, maximum_seconds=MAX_INVENTORY_SECONDS,
        )


def _safe_id(value: str, field_name: str) -> str:
    normalized = value.strip()
    if not _SAFE_ID.fullmatch(normalized):
        raise ValueError(f"{field_name} must be a bounded machine identifier")
    return normalized


def _bounded_optional_text(
    value: str | None,
    field_name: str,
    *,
    maximum: int = 500,
) -> str | None:
    if value is None:
        return None
    normalized = " ".join(value.split())
    if not normalized or len(normalized) > maximum:
        raise ValueError(f"{field_name} must contain 1-{maximum} normalized characters")
    return normalized


def _bounded_required_text(value: str, field_name: str, *, maximum: int = 500) -> str:
    normalized = _bounded_optional_text(value, field_name, maximum=maximum)
    assert normalized is not None
    return normalized


class InventoryScope(Enum):
    UPCOMING = "upcoming"
    PAST = "past"
    CANCELLED = "cancelled"


REQUIRED_INVENTORY_SCOPES = frozenset(InventoryScope)


class InventoryExecutionStatus(Enum):
    OBSERVED = "observed"
    EMPTY_UPCOMING = "empty_upcoming"
    SESSION_UNAVAILABLE = "session_unavailable"
    SIGNED_OUT = "signed_out"
    MFA_REQUIRED = "mfa_required"
    CAPTCHA = "captcha"
    BOT_WALL = "bot_wall"
    UNAVAILABLE = "unavailable"
    UNSAFE_ACTION = "unsafe_action"
    ACTION_LIMIT = "action_limit"
    COST_LIMIT = "cost_limit"
    TIMEOUT = "timeout"
    PROVIDER_FAILURE = "provider_failure"
    VALIDATION_FAILURE = "validation_failure"


class ActiveInventoryRootExhaustion(Enum):
    VERIFIED_TOTAL = "verified_total"
    VERIFIED_TERMINAL = "verified_terminal"
    EXPLICIT_EMPTY = "explicit_empty"


@dataclass(frozen=True, slots=True)
class ActiveInventoryCoverage:
    """Code-owned proof, never model-submitted, of the complete selected Active view.

    The adapter must establish root exhaustion, stable membership, exact group counts,
    every active confirmation, no unresolved/truncated content, and final authentication
    and safety before creating this proof. Visible links alone do not qualify.
    """

    owner_user_id: int
    execution_id: str
    session_lease_id: str = field(repr=False)
    active_confirmation_ids: frozenset[str] = field(repr=False)
    root_exhaustion: ActiveInventoryRootExhaustion

    def __post_init__(self) -> None:
        if type(self.owner_user_id) is not int or self.owner_user_id < 1:
            raise ValueError("coverage owner must be positive")
        _safe_id(self.execution_id, "execution_id")
        _safe_id(self.session_lease_id, "session_lease_id")
        if not isinstance(self.root_exhaustion, ActiveInventoryRootExhaustion):
            raise TypeError("coverage requires a recognized root exhaustion proof")
        if not isinstance(self.active_confirmation_ids, frozenset):
            raise TypeError("coverage confirmation IDs must be immutable")
        if len(self.active_confirmation_ids) > 25:
            raise ValueError("coverage exceeds the bounded inventory limit")
        for confirmation_id in self.active_confirmation_ids:
            if _safe_id(confirmation_id, "confirmation_id") != confirmation_id:
                raise ValueError("coverage confirmation IDs must be normalized")
        if (
            self.root_exhaustion is ActiveInventoryRootExhaustion.EXPLICIT_EMPTY
            and self.active_confirmation_ids
        ):
            raise ValueError("explicit empty coverage cannot contain active confirmations")


@dataclass(frozen=True, slots=True)
class TrustedInventoryCancellation:
    """Exact confirmation cancellation parsed by code in this caller's authenticated view."""

    owner_user_id: int
    execution_id: str
    session_lease_id: str = field(repr=False)
    confirmation_id: str = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.owner_user_id) is not int or self.owner_user_id < 1:
            raise ValueError("cancellation owner must be positive")
        _safe_id(self.execution_id, "execution_id")
        _safe_id(self.session_lease_id, "session_lease_id")
        if _safe_id(self.confirmation_id, "confirmation_id") != self.confirmation_id:
            raise ValueError("cancellation confirmation must be normalized")


def inventory_session_subject(owner_user_id: int) -> str:
    if isinstance(owner_user_id, bool) or owner_user_id < 1:
        raise ValueError("owner_user_id must be positive")
    return f"account:{owner_user_id}"


@dataclass(frozen=True, slots=True)
class ObservedInventoryScope:
    """Typed traversal evidence for one requested lifecycle scope.

    Even complete evidence is diagnostic only in this unit.  ADR-039 forbids using it to infer
    that an unseen persisted reservation is absent.
    """

    scope: InventoryScope
    requested_scope_visible: bool | None
    explicit_empty: bool | None
    pagination_exhausted: bool | None
    pages_observed: int
    visible_reservation_count: int
    detail_count: int
    completeness: EvidenceCompleteness

    def __post_init__(self) -> None:
        for field_name in (
            "requested_scope_visible",
            "explicit_empty",
            "pagination_exhausted",
        ):
            value = getattr(self, field_name)
            if value is not None and type(value) is not bool:
                raise TypeError(f"{field_name} must be boolean evidence or None")
        for field_name in ("pages_observed", "visible_reservation_count", "detail_count"):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{field_name} must be a non-negative integer")
        if self.pages_observed == 0 and any(
            value is not None
            for value in (
                self.requested_scope_visible,
                self.explicit_empty,
                self.pagination_exhausted,
            )
        ):
            raise ValueError("scope evidence cannot be visible without an observed page")
        if self.explicit_empty is True and self.visible_reservation_count != 0:
            raise ValueError("an explicit empty scope cannot contain visible reservations")


@dataclass(frozen=True, slots=True)
class KnownInventoryReservation:
    """Caller-owned facts used only to verify a semantic positive match."""

    confirmation_id: str = field(repr=False)
    property_name: str = field(repr=False)
    check_in: date
    check_out: date

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "confirmation_id",
            _safe_id(self.confirmation_id, "known_confirmation_id"),
        )
        object.__setattr__(
            self,
            "property_name",
            _bounded_required_text(self.property_name, "known_property_name"),
        )
        if self.check_out <= self.check_in:
            raise ValueError("known reservation check-out must be after check-in")


@dataclass(frozen=True, slots=True)
class ObservedReservation:
    """Positive visible reservation evidence returned by an untrusted executor."""

    remote_id: str = field(repr=False)
    identity_evidence: EvidenceCompleteness
    scope: InventoryScope
    lifecycle: ReservationLifecycle | None = None
    confirmation_id: str | None = field(default=None, repr=False)
    property_name: str | None = field(default=None, repr=False)
    property_reference: str | None = field(default=None, repr=False)
    check_in: date | None = None
    check_out: date | None = None
    room_type: str | None = field(default=None, repr=False)
    booked_total: Money | None = field(default=None, repr=False)
    all_in: AllInEvidence = AllInEvidence.UNKNOWN
    refundability: RefundabilityEvidence = RefundabilityEvidence.UNKNOWN
    refundability_text: str | None = field(default=None, repr=False)
    refund_deadline: date | None = None
    occupancy: Occupancy | None = None
    completeness: EvidenceCompleteness = EvidenceCompleteness.INCOMPLETE
    # Set only by code-owned readers that took the name and URL from one verified page anchor.
    # Provider-submitted facts never set it, so they cannot rename a saved property.
    property_anchor_verified: bool = field(default=False, repr=False)
    # Set only by the code-owned confirmation parser; provider-submitted facts never set it.
    meal_plan: MealPlan = MealPlan.UNKNOWN
    meal_plan_text: str | None = field(default=None, repr=False)
    # Set only by code-owned readers that reconciled the all-in total on the confirmation page.
    # Provider-submitted totals never set it, so they cannot replace a saved booked total.
    booked_total_verified: bool = field(default=False, repr=False)
    # "jev" when Jev filled a total the code reader could not read (ADR-060); never verified.
    booked_total_source: str = field(default="code", repr=False)
    # Set only by the grouped reader, whose stay, room, occupancy and refund facts are parsed by
    # code. Provider-submitted facts never set it, so they cannot change saved facts.
    stay_facts_verified: bool = field(default=False, repr=False)
    product_type: ProductType = ProductType.HOTEL
    # Car-only facts parsed by the grouped reader (ADR-068); never set from provider output.
    car_facts: CarFacts | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.car_facts is not None and self.product_type is not ProductType.CAR:
            raise ValueError("only car reservations carry car facts")
        object.__setattr__(
            self,
            "remote_id",
            _bounded_required_text(self.remote_id, "remote_id", maximum=500),
        )
        for field_name, maximum in (
            ("confirmation_id", 128),
            ("property_name", 500),
            ("property_reference", 500),
            ("room_type", 500),
            ("refundability_text", 1_000),
            ("meal_plan_text", MAX_MEAL_PLAN_TEXT),
        ):
            object.__setattr__(
                self,
                field_name,
                _bounded_optional_text(
                    getattr(self, field_name),
                    field_name,
                    maximum=maximum,
                ),
            )
        if (self.check_in is None) != (self.check_out is None):
            raise ValueError("reservation stay dates must be both present or both absent")
        if self.check_in is not None and self.check_out is not None:
            if self.check_out <= self.check_in:
                raise ValueError("reservation check-out must be after check-in")
        if self.booked_total is not None and self.booked_total.amount <= 0:
            raise ValueError("observed booked total must be positive")
        if self.refund_deadline is not None and self.refundability is not (
            RefundabilityEvidence.EXPLICIT_REFUNDABLE
        ):
            raise ValueError("refund deadline requires explicit refundable evidence")


@dataclass(frozen=True, slots=True)
class InventoryExecutionRequest:
    execution_id: str
    owner_user_id: int
    session_lease: SessionLeaseReference
    limits: ExecutionLimits
    required_scopes: frozenset[InventoryScope] = REQUIRED_INVENTORY_SCOPES
    known_confirmation_ids: tuple[str, ...] = field(default=(), repr=False)
    known_reservations: tuple[KnownInventoryReservation, ...] = field(
        default=(), repr=False
    )

    def __post_init__(self) -> None:
        if not 1 <= self.limits.max_actions <= MAX_INVENTORY_ACTIONS:
            raise ValueError("inventory execution cannot exceed its 40-action capability limit")
        _safe_id(self.execution_id, "execution_id")
        if isinstance(self.owner_user_id, bool) or self.owner_user_id < 1:
            raise ValueError("owner_user_id must be positive")
        if self.required_scopes != REQUIRED_INVENTORY_SCOPES:
            raise ValueError("inventory execution requires upcoming, past, and cancelled scopes")
        if len(self.known_confirmation_ids) > 25:
            raise ValueError("known confirmation IDs exceed the bounded inventory hint limit")
        normalized_ids = tuple(
            _safe_id(value, "known_confirmation_id")
            for value in self.known_confirmation_ids
        )
        if len(set(normalized_ids)) != len(normalized_ids):
            raise ValueError("known confirmation IDs must be unique")
        object.__setattr__(self, "known_confirmation_ids", normalized_ids)
        if len(self.known_reservations) > 25:
            raise ValueError("known reservations exceed the bounded inventory hint limit")
        if len({item.confirmation_id for item in self.known_reservations}) != len(
            self.known_reservations
        ):
            raise ValueError("known reservation confirmations must be unique")
        if (
            self.session_lease.owner_user_id != self.owner_user_id
            or self.session_lease.subject_id != inventory_session_subject(self.owner_user_id)
            or self.session_lease.execution_id != self.execution_id
        ):
            raise ValueError("session lease binding does not match the inventory request")


@dataclass(frozen=True, slots=True)
class InventoryExecutionResult:
    status: InventoryExecutionStatus
    authenticated: bool | None = None
    scopes: tuple[ObservedInventoryScope, ...] = ()
    reservations: tuple[ObservedReservation, ...] = ()
    provenance: RedactedProvenance | None = None
    refreshed_session_eligible: bool = False
    usage: ExecutionUsage = ExecutionUsage()
    latency_ms: int = 0
    fallback_used: bool = False
    safety_violations: frozenset[ExecutorSafetyViolation] = frozenset()
    active_coverage: ActiveInventoryCoverage | None = None
    trusted_cancellations: tuple[TrustedInventoryCancellation, ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.latency_ms, bool) or self.latency_ms < 0:
            raise ValueError("latency_ms must be a non-negative integer")
        if self.status is InventoryExecutionStatus.OBSERVED:
            if self.authenticated is not True or not self.scopes or self.provenance is None:
                raise ValueError(
                    "observed inventory requires authenticated scope evidence and provenance"
                )
        elif any(
            (
                self.authenticated is not None,
                bool(self.scopes),
                bool(self.reservations),
            )
        ):
            raise ValueError("non-observed inventory status cannot carry observation content")
        if (
            self.refreshed_session_eligible
            and self.status is not InventoryExecutionStatus.OBSERVED
        ):
            raise ValueError("only an observed execution can carry refresh eligibility")
        if self.safety_violations and self.status is not InventoryExecutionStatus.UNSAFE_ACTION:
            raise ValueError("safety violations require an unsafe-action terminal result")
        if (self.active_coverage is not None or self.trusted_cancellations) and (
            self.status is not InventoryExecutionStatus.OBSERVED
        ):
            raise ValueError("reconciliation proof requires an authenticated observed result")
        if self.active_coverage is not None and not isinstance(
            self.active_coverage, ActiveInventoryCoverage,
        ):
            raise TypeError("active coverage must be a code-owned typed proof")
        if not isinstance(self.trusted_cancellations, tuple) or any(
            not isinstance(item, TrustedInventoryCancellation)
            for item in self.trusted_cancellations
        ):
            raise TypeError("cancellations must be immutable code-owned typed proofs")
        if len(self.trusted_cancellations) > 25:
            raise ValueError("cancellation proof exceeds the bounded inventory limit")
