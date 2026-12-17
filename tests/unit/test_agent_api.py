from fastapi import HTTPException
from fastapi.testclient import TestClient

from finsight.api import routes, services
from finsight.api.main import app
from finsight.api.schemas import AgentRunRequest


def test_agent_run_routes_create_fetch_and_cancel(monkeypatch):
    snapshot = {
        "run_id": "run-1", "workflow": "research", "query": "Revenue?", "status": "queued",
        "trace": [], "evidence": [], "calculations": [], "answer": "", "error": None,
        "created_at": 1.0, "updated_at": 1.0,
    }
    monkeypatch.setattr(services, "start_agent_run", lambda payload, key: snapshot)
    monkeypatch.setattr(services, "get_agent_run", lambda run_id: snapshot if run_id == "run-1" else None)
    monkeypatch.setattr(services, "cancel_agent_run", lambda run_id: snapshot if run_id == "run-1" else None)
    req = AgentRunRequest(workflow="research", query="Revenue?")
    assert routes.create_agent_run(req, "idem-1").run_id == "run-1"
    assert routes.read_agent_run("run-1").status == "queued"
    assert routes.stop_agent_run("run-1").run_id == "run-1"
    for action in (routes.read_agent_run, routes.stop_agent_run):
        try:
            action("missing")
        except HTTPException as exc:
            assert exc.status_code == 404
        else:
            raise AssertionError("missing run must return 404")


def test_agent_run_route_translates_invalid_tool_permission(monkeypatch):
    monkeypatch.setattr(services, "start_agent_run", lambda *_: (_ for _ in ()).throw(PermissionError("not authorized")))
    request = AgentRunRequest(workflow="research", query="x")
    try:
        routes.create_agent_run(request, "idem")
    except HTTPException as exc:
        assert exc.status_code == 422
    else:
        raise AssertionError("permission error must be a client error")


def test_agent_api_http_contract(monkeypatch):
    snapshot = {
        "run_id": "http-run", "workflow": "research", "query": "What is revenue?",
        "status": "queued", "trace": [], "evidence": [], "calculations": [],
        "answer": "", "error": None, "created_at": 1, "updated_at": 1,
    }
    monkeypatch.setattr(services, "start_agent_run", lambda payload, key: snapshot)
    monkeypatch.setattr(services, "get_agent_run", lambda run_id: snapshot)
    with TestClient(app) as client:
        created = client.post("/api/v1/agents/runs", headers={"Idempotency-Key": "http-test"}, json={
            "workflow": "research", "query": "What is revenue?",
        })
        assert created.status_code == 202
        assert created.json()["run_id"] == "http-run"
        assert client.get("/api/v1/agents/runs/http-run").json()["status"] == "queued"
