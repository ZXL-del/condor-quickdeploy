import json
from pathlib import Path

import pytest

from condor.quick_deploy.audit import audit_log_suggest, audit_log_deploy


def test_audit_suggest_writes_jsonl(tmp_path, monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    audit_log_suggest(
        user_id=42,
        snapshot_hash="abc123",
        controller_type="market_making",
        controller_name="pmm_dynamic",
        params={"buy_spread": 0.0012},
        reasoning="range regime, tight spread",
        clamped_fields=["leverage"],
    )
    lines = (tmp_path / "audit.jsonl").read_text().strip().splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["event"] == "suggest"
    assert record["user_id"] == 42
    assert record["controller_name"] == "pmm_dynamic"
    assert record["clamped_fields"] == ["leverage"]
    assert "timestamp" in record


def test_audit_deploy_writes_jsonl(tmp_path, monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    audit_log_deploy(
        user_id=42,
        controller_type="market_making",
        controller_name="pmm_dynamic",
        params={"buy_spread": 0.0012},
        deploy_response={"bot_name": "quick_123"},
    )
    record = json.loads((tmp_path / "audit.jsonl").read_text().strip())
    assert record["event"] == "deploy"
    assert record["deploy_response"]["bot_name"] == "quick_123"
