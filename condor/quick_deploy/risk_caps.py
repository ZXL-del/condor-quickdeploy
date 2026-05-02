"""Risk caps for Quick Deploy. Env-driven with hard ceilings."""

from __future__ import annotations

import os
from dataclasses import dataclass


HARD_CEILING_CAPITAL = 50_000.0
HARD_CEILING_LEVERAGE = 20

DEFAULT_MAX_CAPITAL = 1_000.0
DEFAULT_MAX_LEVERAGE = 5
DEFAULT_MAX_ORDERS_PER_SIDE = 10


@dataclass(frozen=True)
class RiskCaps:
    max_capital_quote: float
    max_leverage: int
    max_orders_per_side: int


def _read_float(name: str, default: float, ceiling: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return max(0.0, min(value, ceiling))


def _read_int(name: str, default: int, ceiling: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(1, min(value, ceiling))


def get_risk_caps(server: str) -> RiskCaps:
    """Return effective risk caps. `server` is reserved for future per-server overrides."""
    return RiskCaps(
        max_capital_quote=_read_float(
            "QUICK_DEPLOY_MAX_CAPITAL", DEFAULT_MAX_CAPITAL, HARD_CEILING_CAPITAL
        ),
        max_leverage=_read_int(
            "QUICK_DEPLOY_MAX_LEVERAGE", DEFAULT_MAX_LEVERAGE, HARD_CEILING_LEVERAGE
        ),
        max_orders_per_side=DEFAULT_MAX_ORDERS_PER_SIDE,
    )
