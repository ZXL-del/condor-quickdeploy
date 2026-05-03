"""Quick Deploy FastAPI routes."""

from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from config_manager import get_config_manager
from condor.quick_deploy.cache import (
    SNAPSHOT_CACHE,
    snapshot_cache_key,
)
from condor.quick_deploy.models import (
    CandleBar,
    Indicators as IndicatorsModel,
    OrderBookDepth,
    OrderBookLevel,
    SnapshotRequest,
    SnapshotResponse,
    TradingRules,
)
from condor.quick_deploy.snapshot import (
    classify_regime,
    compute_indicators,
)
from condor.web.auth import get_current_user
from condor.web.models import WebUser

log = logging.getLogger(__name__)
router = APIRouter(tags=["quick-deploy"], prefix="/servers/{name}/quick-deploy")


CANDLE_INTERVALS_LIMITS = (("5m", 200), ("1h", 200), ("1d", 200))


def _to_candle_bars(raw: Any) -> list[CandleBar]:
    if not isinstance(raw, list):
        return []
    bars: list[CandleBar] = []
    for c in raw:
        if not isinstance(c, dict):
            continue
        bars.append(CandleBar(
            timestamp=float(c.get("timestamp", 0)),
            open=float(c.get("open", 0)),
            high=float(c.get("high", 0)),
            low=float(c.get("low", 0)),
            close=float(c.get("close", 0)),
            volume=float(c.get("volume", 0)),
        ))
    return bars


async def _gather_candles(client: Any, connector: str, pair: str) -> dict[str, list[CandleBar]]:
    out: dict[str, list[CandleBar]] = {}
    for interval, limit in CANDLE_INTERVALS_LIMITS:
        try:
            raw = await client.market_data.get_candles(connector, pair, interval, limit)
            out[interval] = _to_candle_bars(raw)
        except Exception as e:
            log.warning("Failed to fetch candles %s/%s/%s: %s", connector, pair, interval, e)
            out[interval] = []
    return out


async def _gather_depth(client: Any, connector: str, pair: str) -> OrderBookDepth:
    try:
        raw = await client.market_data.get_orderbook(connector, pair)
    except Exception as e:
        log.warning("Failed to fetch orderbook: %s", e)
        return OrderBookDepth(bids=[], asks=[])
    bids = [OrderBookLevel(price=float(p), amount=float(a)) for p, a in (raw.get("bids") or [])[:5]]
    asks = [OrderBookLevel(price=float(p), amount=float(a)) for p, a in (raw.get("asks") or [])[:5]]
    return OrderBookDepth(bids=bids, asks=asks)


async def _gather_funding(client: Any, connector: str, pair: str) -> tuple[float | None, float | None]:
    if "perp" not in connector.lower() and "futures" not in connector.lower():
        return None, None
    try:
        raw = await client.market_data.get_funding_rate(connector, pair)
    except Exception:
        return None, None
    if not isinstance(raw, dict):
        return None, None
    return (
        float(raw.get("funding_rate", 0)) if "funding_rate" in raw else None,
        float(raw.get("mark_price", 0)) if "mark_price" in raw else None,
    )


async def _gather_trading_rules(client: Any, connector: str, pair: str) -> TradingRules:
    try:
        raw = await client.market_data.get_trading_rules(connector)
    except Exception:
        return TradingRules(min_qty=0.0, min_notional=0.0, price_step=0.0, qty_step=0.0)
    if isinstance(raw, list):
        for rule in raw:
            if isinstance(rule, dict) and rule.get("trading_pair") == pair:
                return TradingRules(
                    min_qty=float(rule.get("min_order_size", 0)),
                    min_notional=float(rule.get("min_notional_size", 0)),
                    price_step=float(rule.get("min_price_increment", 0)),
                    qty_step=float(rule.get("min_base_amount_increment", 0)),
                )
    return TradingRules(min_qty=0.0, min_notional=0.0, price_step=0.0, qty_step=0.0)


@router.post("/snapshot", response_model=SnapshotResponse)
async def snapshot_route(
    name: str, body: SnapshotRequest, user: WebUser = Depends(get_current_user),
) -> SnapshotResponse:
    cm = get_config_manager()
    if not cm.has_server_access(user.id, name):
        raise HTTPException(status_code=403, detail="No access")

    cache_key = snapshot_cache_key(name, body.connector, body.pair)
    cached = SNAPSHOT_CACHE.get(cache_key)
    if cached is not None:
        return cached

    client = await cm.get_client(name)

    candles = await _gather_candles(client, body.connector, body.pair)
    depth = await _gather_depth(client, body.connector, body.pair)
    funding, mark = await _gather_funding(client, body.connector, body.pair)
    rules = await _gather_trading_rules(client, body.connector, body.pair)

    h1 = candles.get("1h", [])
    if not h1:
        raise HTTPException(status_code=502, detail="No candles available for this market")
    closes = [b.close for b in h1]
    highs = [b.high for b in h1]
    lows = [b.low for b in h1]
    indicators_raw = compute_indicators(highs, lows, closes)
    regime = classify_regime(closes, indicators_raw)

    mid_price = closes[-1]
    bid = depth.bids[0].price if depth.bids else mid_price
    ask = depth.asks[0].price if depth.asks else mid_price

    response = SnapshotResponse(
        server=name,
        connector=body.connector,
        pair=body.pair,
        mid_price=mid_price,
        bid=bid,
        ask=ask,
        candles=candles,
        indicators=IndicatorsModel(
            atr_14=indicators_raw.atr_14,
            ema_20=indicators_raw.ema_20,
            ema_50=indicators_raw.ema_50,
            ema_200=indicators_raw.ema_200,
            rsi_14=indicators_raw.rsi_14,
            bbands={
                "upper": indicators_raw.bbands_upper,
                "middle": indicators_raw.bbands_middle,
                "lower": indicators_raw.bbands_lower,
            },
        ),
        funding_rate=funding,
        mark_price=mark,
        depth=depth,
        trading_rules=rules,
        regime_label=regime,
        generated_at=time.time(),
    )
    SNAPSHOT_CACHE.set(cache_key, response)
    return response


from condor.quick_deploy.cache import SUGGEST_CACHE, suggest_cache_key
from condor.quick_deploy.models import (
    SnapshotUsed,
    Suggestion as SuggestionModel,
    SuggestRequest,
    SuggestResponse,
)
from condor.quick_deploy.risk_caps import get_risk_caps
from condor.quick_deploy.suggest_engine import (
    SuggestionRequest,
    build_pydantic_ai_caller,
    run_suggest,
)


async def _ensure_snapshot(name: str, connector: str, pair: str, user: WebUser) -> SnapshotResponse:
    """Reuse cached snapshot if present, else fetch a fresh one."""
    cache_key = snapshot_cache_key(name, connector, pair)
    cached = SNAPSHOT_CACHE.get(cache_key)
    if cached is not None:
        return cached
    return await snapshot_route(
        name=name,
        body=SnapshotRequest(server=name, connector=connector, pair=pair),
        user=user,
    )


@router.post("/suggest", response_model=SuggestResponse)
async def suggest_route(
    name: str, body: SuggestRequest, user: WebUser = Depends(get_current_user),
) -> SuggestResponse:
    cm = get_config_manager()
    if not cm.has_server_access(user.id, name):
        raise HTTPException(status_code=403, detail="No access")

    snap = await _ensure_snapshot(name, body.connector, body.pair, user)
    caps = get_risk_caps(server=name)

    cache_hit = False
    if body.controller is not None:
        ck = suggest_cache_key(
            controller_type=body.controller.type,
            controller_name=body.controller.name,
            connector=body.connector, pair=body.pair,
            capital_quote=body.capital_quote, mode=body.mode,
        )
        cached = SUGGEST_CACHE.get(ck)
        if cached is not None:
            cache_hit = True
            return SuggestResponse(
                suggestions=cached, cache_hit=True,
                snapshot_used=SnapshotUsed(
                    mid_price=snap.mid_price, regime_label=snap.regime_label,
                    generated_at=snap.generated_at,
                ),
            )

    req = SuggestionRequest(
        connector=body.connector, pair=body.pair,
        snapshot=snap, capital_quote=body.capital_quote, mode=body.mode,
        controller_type=body.controller.type if body.controller else None,
        controller_name=body.controller.name if body.controller else None,
        caps=caps, user_id=user.id,
    )

    try:
        result = run_suggest(req, llm_caller=build_pydantic_ai_caller())
    except Exception as e:
        log.exception("Suggest failed")
        raise HTTPException(status_code=502, detail=f"Suggest failed: {e}")

    api_suggestions = [
        SuggestionModel(
            controller_type=s.controller_type,
            controller_name=s.controller_name,
            score=s.score,
            regime_match=s.regime_match,
            reasoning=s.reasoning,
            params=s.params or None,
            clamped_fields=s.clamped_fields,
        )
        for s in result.suggestions
    ]

    if body.controller is not None and api_suggestions:
        SUGGEST_CACHE.set(ck, api_suggestions)

    return SuggestResponse(
        suggestions=api_suggestions, cache_hit=cache_hit,
        snapshot_used=SnapshotUsed(
            mid_price=snap.mid_price, regime_label=snap.regime_label,
            generated_at=snap.generated_at,
        ),
    )


import hashlib
import secrets

from condor.quick_deploy.audit import audit_log_deploy
from condor.quick_deploy.clamps import apply_clamps
from condor.quick_deploy.models import DeployRequest, DeployResponse


def _generate_id(prefix: str) -> str:
    suffix = secrets.token_hex(3)
    return f"{prefix}_{int(time.time())}_{suffix}"


@router.post("/deploy", response_model=DeployResponse)
async def deploy_route(
    name: str, body: DeployRequest, user: WebUser = Depends(get_current_user),
) -> DeployResponse:
    cm = get_config_manager()
    if not cm.has_server_access(user.id, name):
        raise HTTPException(status_code=403, detail="No access")

    # Re-apply clamps in case the user edited the form
    caps = get_risk_caps(server=name)
    # We don't need a fresh snapshot just for clamps — only `trading_rules`
    # is consumed, so build a minimal stub. (The full snapshot was already
    # used during the suggest step; deploy is the editable-form commit.)
    from condor.quick_deploy.models import TradingRules
    stub_snap = type("S", (), {"trading_rules": TradingRules(
        min_qty=0.0, min_notional=0.0, price_step=0.0, qty_step=0.0,
    )})()
    clamped = apply_clamps(
        params=body.params, caps=caps, snapshot=stub_snap,
        controller_type=body.controller_type, controller_name=body.controller_name,
    ).params

    config_id = body.config_id or _generate_id("quick")
    bot_name = body.bot_name or _generate_id("bot")

    full_config = {
        **clamped,
        "id": config_id,
        "controller_name": body.controller_name,
        "controller_type": body.controller_type,
    }

    client = await cm.get_client(name)

    # Step 1: create config
    try:
        await client.controllers.create_or_update_controller_config(config_id, full_config)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Save config failed: {e}")

    # Step 2: deploy bot — rollback on failure
    from mcp_servers.hummingbot_api.tools.controllers import deploy_bot
    try:
        deploy_response = await deploy_bot(
            client=client,
            bot_name=bot_name,
            controllers_config=[config_id],
            account_name=body.account_name,
            image="hummingbot/hummingbot:latest",
            max_global_drawdown_quote=body.max_global_drawdown,
            max_controller_drawdown_quote=body.max_controller_drawdown,
        )
    except Exception as e:
        try:
            await client.controllers.delete_controller_config(config_id)
            log.info("Rolled back config %s after deploy failure", config_id)
        except Exception:
            log.exception("Rollback failed for config %s", config_id)
        raise HTTPException(status_code=502, detail=f"Deploy failed: {e}")

    audit_log_deploy(
        user_id=user.id,
        controller_type=body.controller_type,
        controller_name=body.controller_name,
        params=clamped,
        deploy_response={"bot_name": bot_name, "config_id": config_id, "raw": deploy_response},
    )

    return DeployResponse(bot_name=bot_name, config_id=config_id, deployed_at=time.time())
