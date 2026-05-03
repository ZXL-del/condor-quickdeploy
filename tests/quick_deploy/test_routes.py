# tests/quick_deploy/test_routes.py
import time
import pytest
from fastapi.testclient import TestClient

from condor.web.app import create_app


@pytest.fixture
def client(monkeypatch):
    from condor.web.routes import quick_deploy as qd_routes
    from condor.web.models import WebUser

    def _fake_user():
        return WebUser(id=1, username="test", role="admin")

    app = create_app()
    app.dependency_overrides[qd_routes.get_current_user] = _fake_user
    return TestClient(app)


@pytest.fixture
def patch_hb_client(monkeypatch):
    """Patch config_manager.get_client + has_server_access to return canned data."""
    from config_manager import get_config_manager
    from condor.quick_deploy.cache import SNAPSHOT_CACHE

    SNAPSHOT_CACHE.clear()

    class FakeMarketData:
        async def get_candles(self, connector, pair, interval, limit):
            return [
                {"timestamp": time.time() - i * 60, "open": 100.0, "high": 100.5,
                 "low": 99.5, "close": 100.0, "volume": 1.0}
                for i in range(limit)
            ]

        async def get_historical_candles(self, *args, **kwargs):
            return None

        async def get_orderbook(self, connector, pair):
            return {
                "bids": [["99.9", "1.0"], ["99.8", "1.0"]],
                "asks": [["100.1", "1.0"], ["100.2", "1.0"]],
            }

        async def get_funding_rate(self, connector, pair):
            return {"funding_rate": 0.0001, "mark_price": 100.0}

        async def get_trading_rules(self, connector):
            return [{
                "trading_pair": "BTC-USDT",
                "min_order_size": 0.0001,
                "min_notional_size": 5.0,
                "min_price_increment": 0.01,
                "min_base_amount_increment": 0.0001,
            }]

    class FakeClient:
        market_data = FakeMarketData()

    cm = get_config_manager()
    monkeypatch.setattr(cm, "has_server_access", lambda uid, name: True)

    async def _get_client(name):
        return FakeClient()
    monkeypatch.setattr(cm, "get_client", _get_client)


def test_snapshot_returns_indicators_and_regime(client, patch_hb_client):
    resp = client.post(
        "/api/v1/servers/main/quick-deploy/snapshot",
        json={"server": "main", "connector": "binance_perpetual", "pair": "BTC-USDT"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["pair"] == "BTC-USDT"
    assert data["mid_price"] > 0
    assert "indicators" in data
    assert data["regime_label"] in {
        "range_low_vol", "range_high_vol", "trend_up", "trend_down", "breakout",
    }
    assert len(data["candles"]["1h"]) > 0


def test_snapshot_cached_within_ttl(client, patch_hb_client):
    resp1 = client.post(
        "/api/v1/servers/main/quick-deploy/snapshot",
        json={"server": "main", "connector": "binance_perpetual", "pair": "BTC-USDT"},
    )
    t1 = resp1.json()["generated_at"]
    resp2 = client.post(
        "/api/v1/servers/main/quick-deploy/snapshot",
        json={"server": "main", "connector": "binance_perpetual", "pair": "BTC-USDT"},
    )
    t2 = resp2.json()["generated_at"]
    assert t1 == t2  # cache hit returns same timestamp
