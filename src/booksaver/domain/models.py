from __future__ import annotations

import builtins
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .agent import AgentSettings
from .browser_executor import AgenticBrowserSettings
from .car_rental import CarFacts
from .meal_plan import MealPlan
from .mobile_web import MobileWebSettings
from .price_comparison import JevComparisonSettings
from .remote_auth import RemoteAuthSettings
from .schedule import ScheduleSettings
from .value_objects import (
    CheckInterval,
    ConfirmationId,
    DataDirectory,
    LimitsSettings,
    Money,
    NotificationSettings,
    Occupancy,
    Platform,
    ProductType,
    Property,
    RefundabilityPolicy,
    RoomType,
    StayDates,
    TelegramBotSettings,
)


class BookingStatus(Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


@dataclass
class Booking:
    booking_id: str
    platform: Platform
    product_type: ProductType
    confirmation_id: ConfirmationId
    property: Property
    stay_dates: StayDates
    room_type: RoomType
    baseline_price: Money
    refundability: RefundabilityPolicy
    registered_at: datetime
    status: BookingStatus = BookingStatus.ACTIVE
    # None is reserved for rows registered before schema v5 (ADR-014); new
    # registrations always carry occupancy via create().
    occupancy: Occupancy | None = None
    # Recorded by account synchronization; UNKNOWN until the reservation page has been read.
    meal_plan: MealPlan = MealPlan.UNKNOWN
    # "jev" when the baseline total was read by Jev rather than by code (ADR-060).
    baseline_source: str = "code"
    # Car-only facts (ADR-068); None for hotels.
    car_facts: CarFacts | None = None

    @builtins.property  # the `property` field shadows the builtin inside this class
    def display_name(self) -> str:
        """What users read: the car label for a rental, the property name for a hotel."""
        return self.car_facts.label if self.car_facts is not None else self.property.name

    @classmethod
    def create(
        cls,
        platform: Platform,
        product_type: ProductType,
        confirmation_id: ConfirmationId,
        property: Property,
        stay_dates: StayDates,
        room_type: RoomType,
        baseline_price: Money,
        refundability: RefundabilityPolicy,
        registered_at: datetime,
        occupancy: Occupancy,
    ) -> Booking:
        return cls(
            booking_id=str(uuid.uuid4()),
            platform=platform,
            product_type=product_type,
            confirmation_id=confirmation_id,
            property=property,
            stay_dates=stay_dates,
            room_type=room_type,
            baseline_price=baseline_price,
            refundability=refundability,
            registered_at=registered_at,
            occupancy=occupancy,
        )


@dataclass
class Config:
    check_interval: CheckInterval | None
    data_directory: DataDirectory
    notification_settings: NotificationSettings
    loaded_at: datetime
    agent_settings: AgentSettings = field(default_factory=AgentSettings)
    telegram_bot_settings: TelegramBotSettings = field(default_factory=TelegramBotSettings)
    limits_settings: LimitsSettings = field(default_factory=LimitsSettings)
    mobile_web_settings: MobileWebSettings = field(default_factory=MobileWebSettings)
    remote_auth_settings: RemoteAuthSettings = field(default_factory=RemoteAuthSettings)
    schedule_settings: ScheduleSettings = field(default_factory=ScheduleSettings)
    agentic_browser_settings: AgenticBrowserSettings = field(
        default_factory=AgenticBrowserSettings
    )
    jev_comparison_settings: JevComparisonSettings = field(
        default_factory=JevComparisonSettings
    )
