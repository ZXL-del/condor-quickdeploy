# tests/quick_deploy/test_suggest_engine_factory.py
import os
from unittest.mock import patch

from condor.quick_deploy.suggest_engine import (
    build_pydantic_ai_caller,
    resolve_model_string,
)


def test_resolve_prefers_openai_when_key_set(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("QUICK_DEPLOY_MODEL", raising=False)
    assert resolve_model_string().startswith("openai:")


def test_resolve_prefers_anthropic_when_only_anthropic_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.delenv("QUICK_DEPLOY_MODEL", raising=False)
    assert resolve_model_string().startswith("anthropic:")


def test_explicit_override_wins(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("QUICK_DEPLOY_MODEL", "ollama:llama3.1")
    assert resolve_model_string() == "ollama:llama3.1"


def test_factory_returns_callable(monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_MODEL", "openai:gpt-4o-mini")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    caller = build_pydantic_ai_caller()
    assert callable(caller)
