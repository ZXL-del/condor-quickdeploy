"""AI eval set — runs against the real configured provider.

Skipped locally if no LLM API key is set. Pass condition: at least
ceil(N * 0.83) cases produce params within the expected ranges
(roughly 10/12 once the set grows to 12).
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pytest

from condor.quick_deploy.risk_caps import RiskCaps
from condor.quick_deploy.suggest_engine import (
    SuggestionRequest,
    build_pydantic_ai_caller,
    run_suggest,
)


CASES = json.loads((Path(__file__).parent / "eval_cases.json").read_text())


def _has_llm_key() -> bool:
    return bool(
        os.environ.get("OPENAI_API_KEY")
        or os.environ.get("ANTHROPIC_API_KEY")
        or os.environ.get("QUICK_DEPLOY_MODEL")
    )


@pytest.mark.skipif(not _has_llm_key(), reason="No LLM provider key configured")
@pytest.mark.asyncio
async def test_eval_set_passes_threshold():
    caller = build_pydantic_ai_caller()
    threshold = math.ceil(len(CASES) * 0.83)
    passes = 0
    failures: list[str] = []

    for case in CASES:
        snap = type("S", (), case["snapshot"])()
        snap.trading_rules = type("R", (), {
            "min_qty": 0.0001, "min_notional": 5.0,
            "price_step": 0.01, "qty_step": 0.0001,
        })()
        req = SuggestionRequest(
            connector=case["snapshot"]["connector"],
            pair=case["snapshot"]["pair"],
            snapshot=snap,
            capital_quote=case["capital_quote"],
            mode=case["mode"],
            controller_type=case["controller"]["type"],
            controller_name=case["controller"]["name"],
            caps=RiskCaps(max_capital_quote=10_000, max_leverage=20, max_orders_per_side=20),
        )

        try:
            result = await run_suggest(req, llm_caller=caller)
        except Exception as e:
            failures.append(f"{case['name']}: engine raised: {e}")
            continue

        if not result.suggestions:
            failures.append(f"{case['name']}: no suggestions returned")
            continue

        params = result.suggestions[0].params or {}
        expected = case["expected"]
        case_failed = False

        for field in expected.get("must_include", []):
            if field not in params:
                failures.append(f"{case['name']}: missing required field {field}")
                case_failed = True

        for field, (lo, hi) in expected.get("param_ranges", {}).items():
            if field not in params:
                continue
            v = float(params[field])
            if not (lo <= v <= hi):
                failures.append(f"{case['name']}: {field}={v} outside [{lo},{hi}]")
                case_failed = True

        for field, bad in expected.get("must_exclude_values", {}).items():
            if field in params and params[field] == bad:
                failures.append(f"{case['name']}: {field} == forbidden value {bad}")
                case_failed = True

        if not case_failed:
            passes += 1

    print(f"\nEval pass rate: {passes}/{len(CASES)}")
    for f in failures:
        print(f"  ✗ {f}")
    assert passes >= threshold, f"only {passes}/{len(CASES)} passed (threshold {threshold})"
