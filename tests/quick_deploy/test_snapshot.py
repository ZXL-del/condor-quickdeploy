import math
import pytest

from condor.quick_deploy.snapshot import (
    compute_indicators,
    classify_regime,
    snapshot_hash,
    Indicators,
)


def _flat_closes(price: float, n: int = 200) -> list[float]:
    return [price] * n


def _trend_closes(start: float, step: float, n: int = 200) -> list[float]:
    return [start + i * step for i in range(n)]


def test_indicators_on_flat_series():
    closes = _flat_closes(100.0, 200)
    highs = [c * 1.001 for c in closes]
    lows = [c * 0.999 for c in closes]
    ind = compute_indicators(highs, lows, closes)
    assert math.isclose(ind.ema_20, 100.0, rel_tol=1e-6)
    assert math.isclose(ind.ema_200, 100.0, rel_tol=1e-6)
    assert 40 < ind.rsi_14 < 60  # flat → mid


def test_classify_range_low_vol():
    closes = _flat_closes(100.0, 200)
    highs = [c * 1.001 for c in closes]
    lows = [c * 0.999 for c in closes]
    ind = compute_indicators(highs, lows, closes)
    assert classify_regime(closes, ind) == "range_low_vol"


def test_classify_trend_up():
    closes = _trend_closes(100.0, 0.5, 200)
    highs = [c * 1.001 for c in closes]
    lows = [c * 0.999 for c in closes]
    ind = compute_indicators(highs, lows, closes)
    assert classify_regime(closes, ind) == "trend_up"


def test_classify_trend_down():
    closes = _trend_closes(200.0, -0.5, 200)
    highs = [c * 1.001 for c in closes]
    lows = [c * 0.999 for c in closes]
    ind = compute_indicators(highs, lows, closes)
    assert classify_regime(closes, ind) == "trend_down"


def test_snapshot_hash_stable():
    closes = _flat_closes(100.0, 200)
    h1 = snapshot_hash(connector="binance", pair="BTC-USDT", mid_price=100.0,
                       generated_at=1700000000.0)
    h2 = snapshot_hash(connector="binance", pair="BTC-USDT", mid_price=100.0,
                       generated_at=1700000000.0)
    assert h1 == h2
    h3 = snapshot_hash(connector="binance", pair="BTC-USDT", mid_price=101.0,
                       generated_at=1700000000.0)
    assert h1 != h3
