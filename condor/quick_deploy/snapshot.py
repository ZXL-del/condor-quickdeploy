"""Snapshot computation: indicators + regime classification + hashing.

The actual market-data fetch (candles, depth, funding) is in the route
handler — this module is pure functions over already-fetched data so it's
easy to unit-test.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass
class Indicators:
    atr_14: float          # as fraction of price (e.g. 0.009 = 0.9%)
    ema_20: float
    ema_50: float
    ema_200: float
    rsi_14: float
    bbands_upper: float
    bbands_middle: float
    bbands_lower: float


def _ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    if len(values) < period:
        return sum(values) / len(values)
    k = 2.0 / (period + 1)
    ema = sum(values[:period]) / period
    for v in values[period:]:
        ema = v * k + ema * (1 - k)
    return ema


def _rsi(closes: list[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def _atr(highs: list[float], lows: list[float], closes: list[float], period: int = 14) -> float:
    """Returns ATR as a fraction of the latest close."""
    if not closes or len(closes) < 2:
        return 0.0
    trs = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    if not trs:
        return 0.0
    window = trs[-period:]
    atr = sum(window) / len(window)
    return atr / closes[-1] if closes[-1] else 0.0


def _bbands(closes: list[float], period: int = 20, k: float = 2.0) -> tuple[float, float, float]:
    if len(closes) < period:
        m = sum(closes) / max(len(closes), 1)
        return (m, m, m)
    window = closes[-period:]
    mean = sum(window) / period
    var = sum((x - mean) ** 2 for x in window) / period
    sd = var ** 0.5
    return (mean + k * sd, mean, mean - k * sd)


def compute_indicators(
    highs: list[float], lows: list[float], closes: list[float],
) -> Indicators:
    upper, middle, lower = _bbands(closes)
    return Indicators(
        atr_14=_atr(highs, lows, closes, 14),
        ema_20=_ema(closes, 20),
        ema_50=_ema(closes, 50),
        ema_200=_ema(closes, 200),
        rsi_14=_rsi(closes, 14),
        bbands_upper=upper,
        bbands_middle=middle,
        bbands_lower=lower,
    )


def classify_regime(closes: list[float], ind: Indicators) -> str:
    """Heuristic regime classifier — deterministic, no LLM."""
    if not closes:
        return "range_low_vol"
    last = closes[-1]
    # Trend test: EMA20 vs EMA200 separation > 1%
    if ind.ema_200 > 0:
        sep = (ind.ema_20 - ind.ema_200) / ind.ema_200
        if sep > 0.01:
            return "trend_up"
        if sep < -0.01:
            return "trend_down"
    # Breakout: last close beyond 2-sigma bband
    if last > ind.bbands_upper or last < ind.bbands_lower:
        return "breakout"
    # Range: split by ATR magnitude
    if ind.atr_14 > 0.02:
        return "range_high_vol"
    return "range_low_vol"


def snapshot_hash(
    *, connector: str, pair: str, mid_price: float, generated_at: float,
) -> str:
    blob = f"{connector}|{pair}|{mid_price:.6f}|{generated_at:.0f}"
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]
