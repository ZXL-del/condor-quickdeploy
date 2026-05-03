"""Quick-deploy suggestion engine.

Orchestrates: build prompt → call LLM (injected) → validate → clamp → audit.
The LLM caller is a callable so tests can inject a fake. Production wiring
in `condor/web/routes/quick_deploy.py` builds the real caller using
condor.acp.pydantic_ai_client.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Optional

from condor.quick_deploy.audit import audit_log_suggest
from condor.quick_deploy.clamps import apply_clamps
from condor.quick_deploy.prompts import (
    build_snapshot_prompt,
    build_system_prompt,
    build_user_intent_prompt,
)
from condor.quick_deploy.risk_caps import RiskCaps
from condor.quick_deploy.snapshot import snapshot_hash


log = logging.getLogger(__name__)

# A LLM caller takes a prompt + optional schema and returns a dict (async).
# Production caller validates against the schema; fakes ignore it.
LLMCaller = Callable[..., Awaitable[dict[str, Any]]]


@dataclass
class SuggestionRequest:
    connector: str
    pair: str
    snapshot: Any
    capital_quote: float
    mode: str
    controller_type: Optional[str]
    controller_name: Optional[str]
    caps: RiskCaps
    user_id: int = 0


@dataclass
class ClampedSuggestion:
    controller_type: str
    controller_name: str
    score: float
    regime_match: str
    reasoning: str
    params: dict[str, Any]
    clamped_fields: list[str] = field(default_factory=list)


@dataclass
class SuggestionResult:
    suggestions: list[ClampedSuggestion]
    snapshot_hash: str


def _build_prompt(req: SuggestionRequest) -> str:
    parts = [
        build_system_prompt(),
        "",
        build_snapshot_prompt(connector=req.connector, pair=req.pair, snapshot=req.snapshot),
        "",
        build_user_intent_prompt(
            capital_quote=req.capital_quote,
            mode=req.mode,
            controller_type=req.controller_type,
            controller_name=req.controller_name,
            caps=req.caps,
        ),
    ]
    return "\n".join(parts)


def _validate_response(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Reject malformed payloads. Raises ValueError on failure."""
    if not isinstance(payload, dict):
        raise ValueError("LLM payload must be an object")
    raw = payload.get("suggestions")
    if not isinstance(raw, list) or not raw:
        raise ValueError("payload.suggestions must be a non-empty list")
    out = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("suggestion must be an object")
        for k in ("controller_type", "controller_name", "score", "reasoning"):
            if k not in item:
                raise ValueError(f"suggestion missing required field: {k}")
        out.append(item)
    return out


async def run_suggest(req: SuggestionRequest, llm_caller: LLMCaller) -> SuggestionResult:
    prompt = _build_prompt(req)

    # One retry on validation failure
    last_err: Optional[Exception] = None
    raw_suggestions: list[dict[str, Any]] = []
    for attempt in range(2):
        try:
            payload = await llm_caller(prompt)
            raw_suggestions = _validate_response(payload)
            break
        except (ValueError, TypeError) as e:
            last_err = e
            log.warning("LLM response invalid (attempt %d): %s", attempt + 1, e)
            prompt = (
                f"{prompt}\n\n"
                f"YOUR PREVIOUS RESPONSE WAS INVALID: {e}\n"
                "Try again. Output JSON only."
            )
    else:
        raise ValueError(f"invalid LLM response after retry: {last_err}")

    sh = snapshot_hash(
        connector=req.connector, pair=req.pair,
        mid_price=getattr(req.snapshot, "mid_price", 0.0),
        generated_at=getattr(req.snapshot, "generated_at", 0.0),
    )

    clamped: list[ClampedSuggestion] = []
    for raw in raw_suggestions:
        params = raw.get("params") or {}
        ctype = raw["controller_type"]
        cname = raw["controller_name"]

        if params:
            cresult = apply_clamps(
                params=params, caps=req.caps, snapshot=req.snapshot,
                controller_type=ctype, controller_name=cname,
            )
            params = cresult.params
            clamped_fields = cresult.clamped_fields
        else:
            clamped_fields = []

        suggestion = ClampedSuggestion(
            controller_type=ctype,
            controller_name=cname,
            score=float(raw.get("score", 0.0)),
            regime_match=str(raw.get("regime_match", "")),
            reasoning=str(raw["reasoning"])[:280],
            params=params,
            clamped_fields=clamped_fields,
        )
        clamped.append(suggestion)

        audit_log_suggest(
            user_id=req.user_id,
            snapshot_hash=sh,
            controller_type=ctype,
            controller_name=cname,
            params=params,
            reasoning=suggestion.reasoning,
            clamped_fields=clamped_fields,
        )

    return SuggestionResult(suggestions=clamped, snapshot_hash=sh)


# ---------------------------------------------------------------------------
# Production LLM wiring (Task 9)
# ---------------------------------------------------------------------------

import json
import os


DEFAULT_OPENAI_MODEL = "openai:gpt-4o-mini"
DEFAULT_ANTHROPIC_MODEL = "anthropic:claude-sonnet-4-6"
DEFAULT_LOCAL_MODEL = "ollama:llama3.1"


def resolve_model_string() -> str:
    """Pick a pydantic-ai model string from env. Explicit override wins."""
    override = os.environ.get("QUICK_DEPLOY_MODEL", "").strip()
    if override:
        return override
    if os.environ.get("OPENAI_API_KEY"):
        return DEFAULT_OPENAI_MODEL
    if os.environ.get("ANTHROPIC_API_KEY"):
        return DEFAULT_ANTHROPIC_MODEL
    return DEFAULT_LOCAL_MODEL


def build_pydantic_ai_caller() -> LLMCaller:
    """Return an async caller that runs a pydantic-ai Agent and parses JSON.

    The agent has no MCP tools — this is one-shot structured output, not
    autonomous agent execution. Output enforcement is JSON-only via prompt.
    """
    from pydantic_ai import Agent

    model_string = resolve_model_string()
    log.info("Quick Deploy LLM model: %s", model_string)
    agent = Agent(
        model=model_string,
        system_prompt=(
            "You output a single JSON object with key 'suggestions'. "
            "Each suggestion has: controller_type, controller_name, score (0..1), "
            "regime_match, reasoning (≤280 chars), params (object). No prose, no markdown."
        ),
        retries=0,  # we handle retries in run_suggest
    )

    async def _caller(prompt: str, *, schema: dict | None = None) -> dict[str, Any]:
        result = await agent.run(prompt)
        text = (result.output if hasattr(result, "output") else str(result)).strip()
        # Strip ```json fences if model wraps the output
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"LLM did not return valid JSON: {e}: {text[:200]}")

    return _caller


_CACHED_CALLER: Optional[LLMCaller] = None


def get_pydantic_ai_caller() -> LLMCaller:
    """Memoized accessor — builds the caller once per process."""
    global _CACHED_CALLER
    if _CACHED_CALLER is None:
        _CACHED_CALLER = build_pydantic_ai_caller()
    return _CACHED_CALLER
