from fastapi.testclient import TestClient

from app.main import app

VALID_IMAGE = [[0.0] * 32 for _ in range(32)]


def test_classify_returns_valid_response_contract():
    payload = {"signal_id": "test_signal_001", "gasf_image": VALID_IMAGE}

    with TestClient(app) as client:
        response = client.post("/api/v1/classify", json=payload)

    assert response.status_code == 200
    body = response.json()

    # Vérifie que le contrat JSON de la section 4 du cahier des charges
    # est bien respecté, champ par champ.
    assert body["signal_id"] == "test_signal_001"
    assert body["predicted_class"] in [
        "healthy", "inner_race_fault", "outer_race_fault", "ball_fault"
    ]
    assert set(body["distances_to_classes"].keys()) == {
        "healthy", "inner_race_fault", "outer_race_fault", "ball_fault"
    }
    assert 0.0 <= body["confidence"] <= 1.0
    assert isinstance(body["ambiguous"], bool)
    assert body["trace_id"].startswith("sentineliq_")
    assert body["model_version"]


def test_classify_rejects_malformed_image_shape():
    payload = {"signal_id": "test_signal_002", "gasf_image": [[0.0, 0.0]]}  # pas 32x32

    with TestClient(app) as client:
        response = client.post("/api/v1/classify", json=payload)

    assert response.status_code == 422  # Validation Pydantic, pas de crash 500
