from condor.quick_deploy.risk_caps import RiskCaps, get_risk_caps


def test_defaults_when_env_unset(monkeypatch):
    monkeypatch.delenv("QUICK_DEPLOY_MAX_CAPITAL", raising=False)
    monkeypatch.delenv("QUICK_DEPLOY_MAX_LEVERAGE", raising=False)
    caps = get_risk_caps(server="any")
    assert caps.max_capital_quote == 1000.0
    assert caps.max_leverage == 5
    assert caps.max_orders_per_side == 10


def test_env_overrides_apply(monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_MAX_CAPITAL", "250")
    monkeypatch.setenv("QUICK_DEPLOY_MAX_LEVERAGE", "3")
    caps = get_risk_caps(server="any")
    assert caps.max_capital_quote == 250.0
    assert caps.max_leverage == 3


def test_hard_ceiling_caps_user_override(monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_MAX_CAPITAL", "1000000")
    caps = get_risk_caps(server="any")
    # Hard ceiling: 50_000
    assert caps.max_capital_quote == 50000.0


def test_negative_capital_floored_to_zero(monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_MAX_CAPITAL", "-500")
    caps = get_risk_caps(server="any")
    assert caps.max_capital_quote == 0.0


def test_negative_leverage_floored_to_one(monkeypatch):
    monkeypatch.setenv("QUICK_DEPLOY_MAX_LEVERAGE", "-3")
    caps = get_risk_caps(server="any")
    assert caps.max_leverage == 1
