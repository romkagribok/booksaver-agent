"""[jev_comparison] cap parsing and defaults."""

from __future__ import annotations

from typing import Any

import pytest

from booksaver.application.load_config import load_config
from booksaver.domain.errors import ConfigValidationError


class DictSource:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def read(self) -> dict[str, Any]:
        return self._data


def _load(section: dict[str, Any] | None = None) -> Any:
    data: dict[str, Any] = {"storage": {"data_directory": "~/.booksaver-test"}}
    if section is not None:
        data["jev_comparison"] = section
    return load_config(DictSource(data))


def test_defaults() -> None:
    assert _load().jev_comparison_settings.max_daily_cost_nano_usd == 250_000_000


def test_legacy_enabled_and_participants_keys_are_ignored() -> None:
    settings = _load(
        {"enabled": False, "participants": "all", "max_daily_cost_usd": "0.10"}
    ).jev_comparison_settings
    assert settings.max_daily_cost_nano_usd == 100_000_000
    assert settings.max_calls_per_arm == 100


def test_explicit_caps_parse() -> None:
    settings = _load(
        {
            "max_daily_cost_usd": "0.10",
            "max_calls_per_arm": 60,
            "arm_timeout_seconds": 120,
        }
    ).jev_comparison_settings
    assert settings.max_daily_cost_nano_usd == 100_000_000
    assert (settings.max_calls_per_arm, settings.arm_timeout_seconds) == (60, 120)


@pytest.mark.parametrize(
    "section",
    [
        {"model": "jev-latest"},
        {"max_daily_cost_usd": "5.00"},
        {"max_calls_per_arm": 500},
        {"arm_timeout_seconds": 600},
    ],
)
def test_invalid_settings_fail_closed(section: dict[str, Any]) -> None:
    with pytest.raises(ConfigValidationError, match="jev_comparison"):
        _load(section)


def _load_with(agentic: dict[str, Any]) -> Any:
    data: dict[str, Any] = {
        "storage": {"data_directory": "~/.booksaver-test"},
        "agentic_browser": agentic,
    }
    return load_config(DictSource(data))


def test_jev_can_be_the_configured_price_executor() -> None:
    cfg = _load_with({"price_executor": "jev"})
    assert cfg.agentic_browser_settings.price_executor.value == "jev"


def test_jev_price_method_needs_only_the_typesafe_key(monkeypatch: Any) -> None:
    from booksaver.application.browser_executor import InMemorySessionLeaseBroker
    from booksaver.cli.commands import _make_price_executor_factory
    from booksaver.infrastructure.browser.jev_primary_executor import JevPrimaryPriceExecutor

    jev = _load_with({"price_executor": "jev"})
    monkeypatch.delenv("BOOKSAVER_TYPESAFE_API_KEY", raising=False)
    assert _make_price_executor_factory(jev) is None
    monkeypatch.setenv("BOOKSAVER_TYPESAFE_API_KEY", "typesafe-key")
    factory = _make_price_executor_factory(jev)
    assert isinstance(factory(InMemorySessionLeaseBroker()), JevPrimaryPriceExecutor)
