"""Shared fixtures for Quick Deploy tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest


@dataclass
class FakeSnapshot:
    """Minimal snapshot used across clamp/engine/route tests."""
    mid_price: float = 62450.0
    bid: float = 62448.0
    ask: float = 62452.0
    atr_14: float = 0.009  # 0.9%
    rsi_14: float = 52.0
    funding_rate: float | None = 0.00012
    regime_label: str = "range_low_vol"
    trading_rules: dict[str, float] = None

    def __post_init__(self) -> None:
        if self.trading_rules is None:
            self.trading_rules = {
                "min_qty": 0.0001,
                "min_notional": 5.0,
                "price_step": 0.01,
                "qty_step": 0.0001,
            }


@pytest.fixture
def fake_snapshot() -> FakeSnapshot:
    return FakeSnapshot()
