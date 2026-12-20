from fastapi.testclient import TestClient

from app.main import app

IMG = [[0.0] * 32 for _ in range(32)]


def test_diagnose_returns_full_report_contract():
    with TestClient(app) as client:
        r = client.post("/api/v1/diagnose", json={"signal_id": "s1", "gasf_image": IMG, "equipment_id": "pump-1"})
    assert r.status_code == 200
    body = r.json()
    assert body["trace_id"].startswith("sentineliq_")
    assert body["classifier_output"]["model_version"] == "siamese_v1"
    assert body["diagnosis_agent"]["sources_cited"]
    assert body["verification_agent"]["verification_passed"] is True
    assert body["escalation_agent"]["urgency_level"] in {"low", "medium", "high"}
    assert body["llm_provider"] == "mock"


def test_history_accumulates_per_equipment():
    with TestClient(app) as client:
        for i in range(4):
            client.post("/api/v1/diagnose", json={"signal_id": f"s{i}", "gasf_image": IMG, "equipment_id": "pump-2"})
        history = client.app.state.runtime.history.get("pump-2")
    assert len(history) == 4


def test_knowledge_search_endpoint():
    with TestClient(app) as client:
        r = client.get("/api/v1/knowledge/search", params={"q": "BPFO bague extérieure", "k": 2})
    assert r.status_code == 200 and len(r.json()) == 2


def test_health_reports_components():
    with TestClient(app) as client:
        body = client.get("/api/v1/health").json()
    assert body["status"] == "ok" and body["knowledge_chunks"] >= 20 and body["tracing_enabled"] is False
