"""Pydantic models for Quick Deploy request/response and LLM output."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


Mode = Literal["low", "balanced", "aggressive"]


# ── /snapshot ──

class SnapshotRequest(BaseModel):
    server: str
    connector: str
    pair: str


class CandleBar(BaseModel):
    timestamp: float
    open: float
    high: float
    low: float
    close: float
    volume: float


class OrderBookLevel(BaseModel):
    price: float
    amount: float


class OrderBookDepth(BaseModel):
    bids: list[OrderBookLevel]
    asks: list[OrderBookLevel]


class TradingRules(BaseModel):
    min_qty: float
    min_notional: float
    price_step: float
    qty_step: float


class Indicators(BaseModel):
    atr_14: float
    ema_20: float
    ema_50: float
    ema_200: float
    rsi_14: float
    bbands: dict[str, float]  # {upper, middle, lower}


RegimeLabel = Literal[
    "range_low_vol", "range_high_vol", "trend_up", "trend_down", "breakout"
]


class SnapshotResponse(BaseModel):
    server: str
    connector: str
    pair: str
    mid_price: float
    bid: float
    ask: float
    candles: dict[str, list[CandleBar]]  # interval → bars
    indicators: Indicators
    depth: OrderBookDepth
    trading_rules: TradingRules
    regime_label: RegimeLabel
    generated_at: float  # unix seconds
    funding_rate: Optional[float] = None
    mark_price: Optional[float] = None


# ── /suggest ──

class ControllerRef(BaseModel):
    type: str
    name: str


class SuggestRequest(BaseModel):
    server: str
    connector: str
    pair: str
    capital_quote: float = Field(gt=0)
    mode: Mode
    controller: Optional[ControllerRef] = None  # omitted = rank mode


class Suggestion(BaseModel):
    controller_type: str
    controller_name: str
    score: float = Field(ge=0.0, le=1.0)
    regime_match: str
    reasoning: str = Field(max_length=280)
    params: Optional[dict[str, Any]] = Field(
        default=None,
        description="Null in rank mode; populated with controller params in suggest mode.",
    )
    clamped_fields: list[str] = Field(default_factory=list)


class SnapshotUsed(BaseModel):
    mid_price: float
    regime_label: str
    generated_at: float


class SuggestResponse(BaseModel):
    suggestions: list[Suggestion]
    snapshot_used: SnapshotUsed
    cache_hit: bool


# ── /deploy ──

class DeployRequest(BaseModel):
    server: str
    controller_type: str
    controller_name: str
    config_id: Optional[str] = None      # generated if missing
    bot_name: Optional[str] = None       # generated if missing
    account_name: str = "master_account"
    params: dict[str, Any]
    max_global_drawdown: Optional[float] = None
    max_controller_drawdown: Optional[float] = None


class DeployResponse(BaseModel):
    bot_name: str
    config_id: str
    deployed_at: float
