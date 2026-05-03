"""Append-only jsonl audit log for Quick Deploy."""

from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any


log = logging.getLogger(__name__)

DEFAULT_AUDIT_PATH = Path(__file__).resolve().parent / "audit.jsonl"


def _audit_path() -> Path:
    raw = os.environ.get("QUICK_DEPLOY_AUDIT_PATH")
    if raw:
        return Path(raw)
    return DEFAULT_AUDIT_PATH


def _append(record: dict[str, Any]) -> None:
    path = _audit_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, separators=(",", ":")) + "\n")
    except Exception:
        # Audit failures must not break the request path.
        log.exception("Failed to write audit record")


def audit_log_suggest(
    *,
    user_id: int,
    snapshot_hash: str,
    controller_type: str,
    controller_name: str,
    params: dict[str, Any],
    reasoning: str,
    clamped_fields: list[str],
) -> None:
    _append({
        "event": "suggest",
        "timestamp": time.time(),
        "user_id": user_id,
        "snapshot_hash": snapshot_hash,
        "controller_type": controller_type,
        "controller_name": controller_name,
        "params": params,
        "reasoning": reasoning,
        "clamped_fields": clamped_fields,
    })


def audit_log_deploy(
    *,
    user_id: int,
    controller_type: str,
    controller_name: str,
    params: dict[str, Any],
    deploy_response: dict[str, Any],
) -> None:
    _append({
        "event": "deploy",
        "timestamp": time.time(),
        "user_id": user_id,
        "controller_type": controller_type,
        "controller_name": controller_name,
        "params": params,
        "deploy_response": deploy_response,
    })
