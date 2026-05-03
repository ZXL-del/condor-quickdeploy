import pytest
from pydantic import ValidationError

from condor.quick_deploy.models import (
    SnapshotRequest,
    SnapshotResponse,
    SuggestRequest,
    SuggestResponse,
    Suggestion,
    DeployRequest,
)


def test_snapshot_request_requires_fields():
    with pytest.raises(ValidationError):
        SnapshotRequest()  # missing fields


def test_snapshot_request_valid():
    req = SnapshotRequest(server="main", connector="binance_perpetual", pair="BTC-USDT")
    assert req.server == "main"


def test_suggest_request_capital_must_be_positive():
    with pytest.raises(ValidationError):
        SuggestRequest(
            server="main", connector="binance_perpetual", pair="BTC-USDT",
            capital_quote=0, mode="balanced",
        )


def test_suggest_request_mode_validation():
    with pytest.raises(ValidationError):
        SuggestRequest(
            server="main", connector="binance_perpetual", pair="BTC-USDT",
            capital_quote=500, mode="reckless",
        )


def test_suggestion_score_bounds():
    with pytest.raises(ValidationError):
        Suggestion(
            controller_type="market_making",
            controller_name="pmm_dynamic",
            score=1.5,  # > 1
            regime_match="range_low_vol",
            reasoning="x",
            params={},
        )


def test_deploy_request_minimal():
    req = DeployRequest(
        server="main",
        controller_type="market_making",
        controller_name="pmm_dynamic",
        params={"buy_spread": 0.0012},
    )
    assert req.bot_name is None  # generated server-side if absent


def test_suggestion_reasoning_max_length():
    # 280 chars accepted
    Suggestion(
        controller_type="market_making",
        controller_name="pmm_dynamic",
        score=0.5,
        regime_match="range_low_vol",
        reasoning="x" * 280,
        params={},
    )
    # 281 chars rejected
    with pytest.raises(ValidationError):
        Suggestion(
            controller_type="market_making",
            controller_name="pmm_dynamic",
            score=0.5,
            regime_match="range_low_vol",
            reasoning="x" * 281,
            params={},
        )


def test_suggestion_score_lower_bound():
    with pytest.raises(ValidationError):
        Suggestion(
            controller_type="market_making",
            controller_name="pmm_dynamic",
            score=-0.1,
            regime_match="range_low_vol",
            reasoning="x",
            params={},
        )
