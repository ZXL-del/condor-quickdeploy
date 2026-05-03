"""Server-side hard risk clamps applied after the LLM responds."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from condor.quick_deploy.risk_caps import RiskCaps


MIN_SPREAD_BP = 0.0001        # 1 bp
MIN_STOP_LOSS = 0.005         # 0.5%
DIRECTIONAL_TYPE = "directional_trading"


@dataclass
class ClampResult:
    params: dict[str, Any]
    clamped_fields: list[str] = field(default_factory=list)


def apply_clamps(
    params: dict[str, Any],
    caps: RiskCaps,
    snapshot: Any,                  # SnapshotResponse or FakeSnapshot
    controller_type: str,
    controller_name: str,
) -> ClampResult:
    """Apply layered hard clamps. Mutates a copy of params, never the original."""
    out = dict(params)
    clamped: list[str] = []

    # Capital clamp
    if "total_amount_quote" in out:
        capped = min(float(out["total_amount_quote"]), caps.max_capital_quote)
        if capped != out["total_amount_quote"]:
            out["total_amount_quote"] = capped
            clamped.append("total_amount_quote")

    # Leverage clamp
    if "leverage" in out:
        capped = min(int(out["leverage"]), caps.max_leverage)
        if capped != out["leverage"]:
            out["leverage"] = capped
            clamped.append("leverage")

    # Spread floors
    for field_name in ("buy_spread", "sell_spread", "min_spread_between_orders"):
        if field_name in out and float(out[field_name]) < MIN_SPREAD_BP:
            out[field_name] = MIN_SPREAD_BP
            clamped.append(field_name)

    # Order amount must meet min_notional
    rules = snapshot.trading_rules
    min_notional = float(getattr(rules, "min_notional", 0)) if not isinstance(rules, dict) else float(rules.get("min_notional", 0))
    for field_name in ("order_amount_quote", "min_order_amount_quote"):
        if field_name in out and float(out[field_name]) < min_notional:
            out[field_name] = min_notional
            clamped.append(field_name)

    # Directional controllers require a non-trivial stop loss
    if controller_type == DIRECTIONAL_TYPE:
        existing = float(out.get("stop_loss", 0))
        if existing < MIN_STOP_LOSS:
            out["stop_loss"] = MIN_STOP_LOSS
            if "stop_loss" not in clamped:
                clamped.append("stop_loss")

    return ClampResult(params=out, clamped_fields=clamped)
