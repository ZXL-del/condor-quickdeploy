"""Prompt slot builders. Three slots: system, snapshot, user-intent."""

from __future__ import annotations

from typing import Any

from condor.quick_deploy.risk_caps import RiskCaps


SYSTEM_PROMPT = """You are a quantitative trading assistant generating Hummingbot V2 controller configs.

You MUST output JSON matching the provided JSON schema exactly.
You MUST cite which numbers from the market snapshot drove each parameter choice.
You MUST stay within the risk caps the user provides.
Reasoning ≤ 280 characters, plain English, no markdown.
Do not invent fields. Do not omit required fields."""


def build_system_prompt() -> str:
    return SYSTEM_PROMPT


def build_snapshot_prompt(*, connector: str, pair: str, snapshot: Any) -> str:
    """Render a compact text view of the snapshot for the LLM.

    `snapshot` may be a SnapshotResponse or a FakeSnapshot — we read attributes
    defensively so tests can use lightweight fakes.
    """
    mid = getattr(snapshot, "mid_price", 0.0)
    bid = getattr(snapshot, "bid", 0.0)
    ask = getattr(snapshot, "ask", 0.0)
    atr = getattr(snapshot, "atr_14", None)
    if atr is None:
        ind = getattr(snapshot, "indicators", None)
        atr = getattr(ind, "atr_14", 0.0) if ind else 0.0
    rsi = getattr(snapshot, "rsi_14", None)
    if rsi is None:
        ind = getattr(snapshot, "indicators", None)
        rsi = getattr(ind, "rsi_14", 50.0) if ind else 50.0
    funding = getattr(snapshot, "funding_rate", None)
    regime = getattr(snapshot, "regime_label", "unknown")

    funding_line = (
        f"funding 8h: {funding * 100:.4f}%" if funding is not None else "funding: n/a (spot)"
    )
    return (
        f"MARKET SNAPSHOT  {connector} / {pair}\n"
        f"mid: {mid:.2f}  bid: {bid:.2f}  ask: {ask:.2f}\n"
        f"ATR-14: {atr * 100:.2f}%   RSI-14: {rsi:.0f}\n"
        f"{funding_line}\n"
        f"regime: {regime}"
    )


def build_user_intent_prompt(
    *,
    capital_quote: float,
    mode: str,
    controller_type: str | None,
    controller_name: str | None,
    caps: RiskCaps,
) -> str:
    target = (
        f"controller: {controller_name} ({controller_type})"
        if controller_name
        else "controller: RANK — return top 3 candidates with score"
    )
    return (
        "USER INTENT\n"
        f"capital: ${capital_quote:.0f}   mode: {mode}\n"
        f"{target}\n"
        "RISK CAPS\n"
        f"max_capital_quote: {caps.max_capital_quote:.0f}   "
        f"max_leverage: {caps.max_leverage}   "
        f"max_orders_per_side: {caps.max_orders_per_side}"
    )
