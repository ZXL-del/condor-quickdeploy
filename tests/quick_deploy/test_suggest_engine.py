import pytest

from condor.quick_deploy.suggest_engine import (
    SuggestionRequest,
    SuggestionResult,
    run_suggest,
)
from condor.quick_deploy.risk_caps import RiskCaps


async def fake_llm_suggest(prompt: str, *, schema: dict | None = None) -> dict:
    """Fake LLM caller — returns a fixed valid suggestion."""
    return {
        "suggestions": [
            {
                "controller_type": "market_making",
                "controller_name": "pmm_dynamic",
                "score": 0.84,
                "regime_match": "range_low_vol",
                "reasoning": "Range regime, ATR 0.9%. Tight ±12 bps spread captures the chop.",
                "params": {
                    "buy_spread": 0.0012,
                    "sell_spread": 0.0014,
                    "order_amount_quote": 50.0,
                    "leverage": 3,
                    "total_amount_quote": 150.0,
                },
            }
        ]
    }


async def fake_llm_invalid(prompt: str, *, schema: dict | None = None) -> dict:
    return {"suggestions": [{"bogus": True}]}


@pytest.mark.asyncio
async def test_run_suggest_returns_clamped_params(fake_snapshot):
    caps = RiskCaps(max_capital_quote=100.0, max_leverage=2, max_orders_per_side=10)
    req = SuggestionRequest(
        connector="binance_perpetual", pair="BTC-USDT",
        snapshot=fake_snapshot, capital_quote=100.0, mode="balanced",
        controller_type="market_making", controller_name="pmm_dynamic",
        caps=caps,
    )
    result = await run_suggest(req, llm_caller=fake_llm_suggest)
    assert isinstance(result, SuggestionResult)
    assert len(result.suggestions) == 1
    s = result.suggestions[0]
    assert s.params["total_amount_quote"] == 100.0
    assert "total_amount_quote" in s.clamped_fields
    assert s.params["leverage"] == 2
    assert "leverage" in s.clamped_fields


@pytest.mark.asyncio
async def test_run_suggest_retries_on_invalid_response_then_fails(fake_snapshot):
    caps = RiskCaps(max_capital_quote=1000.0, max_leverage=5, max_orders_per_side=10)
    req = SuggestionRequest(
        connector="binance_perpetual", pair="BTC-USDT",
        snapshot=fake_snapshot, capital_quote=500.0, mode="balanced",
        controller_type="market_making", controller_name="pmm_dynamic",
        caps=caps,
    )
    call_count = {"n": 0}

    async def counting_caller(prompt: str, *, schema: dict | None = None) -> dict:
        call_count["n"] += 1
        return {"suggestions": [{"bogus": True}]}

    with pytest.raises(ValueError, match="invalid LLM response"):
        await run_suggest(req, llm_caller=counting_caller)
    assert call_count["n"] == 2  # one initial + one retry


@pytest.mark.asyncio
async def test_run_suggest_writes_audit_record(fake_snapshot, tmp_path, monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    caps = RiskCaps(max_capital_quote=1000.0, max_leverage=5, max_orders_per_side=10)
    req = SuggestionRequest(
        connector="binance_perpetual", pair="BTC-USDT",
        snapshot=fake_snapshot, capital_quote=500.0, mode="balanced",
        controller_type="market_making", controller_name="pmm_dynamic",
        caps=caps, user_id=99,
    )
    await run_suggest(req, llm_caller=fake_llm_suggest)
    audit_text = (tmp_path / "audit.jsonl").read_text()
    assert "user_id\":99" in audit_text or '"user_id": 99' in audit_text
    assert "pmm_dynamic" in audit_text


@pytest.mark.asyncio
async def test_run_suggest_succeeds_on_retry(fake_snapshot):
    """Engine recovers when first call invalid but second is valid."""
    caps = RiskCaps(max_capital_quote=1000.0, max_leverage=5, max_orders_per_side=10)
    req = SuggestionRequest(
        connector="binance_perpetual", pair="BTC-USDT",
        snapshot=fake_snapshot, capital_quote=500.0, mode="balanced",
        controller_type="market_making", controller_name="pmm_dynamic",
        caps=caps,
    )
    call_count = {"n": 0}

    async def flaky_caller(prompt: str, *, schema: dict | None = None) -> dict:
        call_count["n"] += 1
        if call_count["n"] == 1:
            return {"suggestions": [{"bogus": True}]}
        return await fake_llm_suggest(prompt)

    result = await run_suggest(req, llm_caller=flaky_caller)
    assert call_count["n"] == 2
    assert len(result.suggestions) == 1
    assert result.suggestions[0].controller_name == "pmm_dynamic"
