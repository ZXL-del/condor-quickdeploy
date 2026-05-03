import pytest

from condor.quick_deploy.clamps import apply_clamps, ClampResult
from condor.quick_deploy.risk_caps import RiskCaps


@pytest.fixture
def caps() -> RiskCaps:
    return RiskCaps(max_capital_quote=1000.0, max_leverage=5, max_orders_per_side=10)


def test_capital_clamped_to_user_max(caps, fake_snapshot):
    params = {"total_amount_quote": 5000.0}
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="generic", controller_name="grid_striker",
    )
    assert result.params["total_amount_quote"] == 1000.0
    assert "total_amount_quote" in result.clamped_fields


def test_leverage_clamped(caps, fake_snapshot):
    params = {"leverage": 20}
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="market_making", controller_name="pmm_dynamic",
    )
    assert result.params["leverage"] == 5
    assert "leverage" in result.clamped_fields


def test_spread_minimum_one_bp(caps, fake_snapshot):
    params = {"buy_spread": 0.000001, "sell_spread": 0.0005}
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="market_making", controller_name="pmm_simple",
    )
    assert result.params["buy_spread"] >= 0.0001
    assert result.params["sell_spread"] == 0.0005  # untouched


def test_order_amount_meets_min_notional(caps, fake_snapshot):
    params = {"order_amount_quote": 1.0}  # below min_notional 5.0
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="market_making", controller_name="pmm_dynamic",
    )
    assert result.params["order_amount_quote"] >= 5.0
    assert "order_amount_quote" in result.clamped_fields


def test_directional_requires_stop_loss(caps, fake_snapshot):
    params = {"side": 1}  # no stop_loss
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="directional_trading", controller_name="dman_v3",
    )
    assert result.params["stop_loss"] >= 0.005


def test_directional_zero_stop_loss_bumped(caps, fake_snapshot):
    params = {"stop_loss": 0.001}
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="directional_trading", controller_name="dman_v3",
    )
    assert result.params["stop_loss"] >= 0.005
    assert "stop_loss" in result.clamped_fields


def test_no_clamp_for_in_bounds_values(caps, fake_snapshot):
    params = {"total_amount_quote": 500.0, "leverage": 3, "buy_spread": 0.0012}
    result = apply_clamps(
        params=params, caps=caps, snapshot=fake_snapshot,
        controller_type="market_making", controller_name="pmm_dynamic",
    )
    assert result.params == params
    assert result.clamped_fields == []
