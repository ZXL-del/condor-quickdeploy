# tests/quick_deploy/test_deploy_rollback.py
import pytest
from unittest.mock import AsyncMock
from fastapi.testclient import TestClient

from condor.web.app import create_app


@pytest.fixture
def app_with_fakes(monkeypatch):
    from config_manager import get_config_manager
    from condor.web.routes import quick_deploy as qd_routes
    from condor.web.models import WebUser

    cm = get_config_manager()
    monkeypatch.setattr(cm, "has_server_access", lambda uid, name: True)

    create_calls = []
    delete_calls = []
    deploy_calls = []

    class FakeControllers:
        async def create_or_update_controller_config(self, config_id, body):
            create_calls.append((config_id, body))
            return {"created": True}

        async def delete_controller_config(self, config_id):
            delete_calls.append(config_id)
            return {"deleted": True}

    class FakeClient:
        controllers = FakeControllers()

    async def _get_client(name):
        return FakeClient()
    monkeypatch.setattr(cm, "get_client", _get_client)

    # Patch deploy_bot to fail
    async def failing_deploy_bot(**kwargs):
        deploy_calls.append(kwargs)
        raise RuntimeError("Hummingbot API down")

    import mcp_servers.hummingbot_api.tools.controllers as ctrls_mod
    monkeypatch.setattr(ctrls_mod, "deploy_bot", failing_deploy_bot)

    app = create_app()
    app.dependency_overrides[qd_routes.get_current_user] = lambda: WebUser(
        id=1, username="t", role="admin",
    )
    return TestClient(app), create_calls, delete_calls


def test_deploy_failure_rolls_back_config(app_with_fakes):
    client, create_calls, delete_calls = app_with_fakes
    resp = client.post(
        "/api/v1/servers/main/quick-deploy/deploy",
        json={
            "server": "main",
            "controller_type": "market_making",
            "controller_name": "pmm_dynamic",
            "params": {"buy_spread": 0.0012},
        },
    )
    assert resp.status_code == 502
    assert len(create_calls) == 1
    assert len(delete_calls) == 1
    created_id = create_calls[0][0]
    assert delete_calls[0] == created_id
