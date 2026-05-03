from condor.quick_deploy.prompts import (
    build_system_prompt,
    build_snapshot_prompt,
    build_user_intent_prompt,
)
from condor.quick_deploy.risk_caps import RiskCaps


def test_system_prompt_mentions_json_schema_and_caps():
    sp = build_system_prompt()
    assert "JSON" in sp
    assert "risk caps" in sp.lower()
    assert "280" in sp


def test_snapshot_prompt_includes_key_numbers(fake_snapshot):
    sp = build_snapshot_prompt(
        connector="binance_perpetual", pair="BTC-USDT", snapshot=fake_snapshot,
    )
    assert "BTC-USDT" in sp
    assert "62450" in sp
    assert "range_low_vol" in sp


def test_intent_prompt_includes_caps():
    caps = RiskCaps(max_capital_quote=1000.0, max_leverage=5, max_orders_per_side=10)
    ip = build_user_intent_prompt(
        capital_quote=500, mode="balanced",
        controller_type="market_making", controller_name="pmm_dynamic",
        caps=caps,
    )
    assert "500" in ip
    assert "balanced" in ip
    assert "1000" in ip
