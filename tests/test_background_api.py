from fastapi.testclient import TestClient

import app.main as main


client = TestClient(main.app)
SESSION_ID = "demo-3f9fcf6f-2da6-47f2-9dc2-d7bba61523ef"
TOKEN = "t" * 48


def test_background_tick_requires_token(monkeypatch):
    monkeypatch.setenv("DEMO_SESSION_ID", SESSION_ID)
    monkeypatch.setenv("DEMO_WORKER_TOKEN", TOKEN)
    response = client.post("/background/tick", json={})
    assert response.status_code == 401


def test_background_tick_accepts_token_and_confirms_demo(monkeypatch):
    monkeypatch.setenv("DEMO_SESSION_ID", SESSION_ID)
    monkeypatch.setenv("DEMO_WORKER_TOKEN", TOKEN)
    monkeypatch.setattr(
        main,
        "simular",
        lambda request: {
            "modo": "DEMO",
            "operaciones_reales": False,
            "sesion_id": request.sesion_id,
        },
    )
    response = client.post(
        "/background/tick",
        headers={"Authorization": "Bearer " + TOKEN},
        json={},
    )
    assert response.status_code == 200
    assert response.json()["modo"] == "DEMO"
    assert response.json()["operaciones_reales"] is False
    assert response.json()["sesion_id"] == SESSION_ID
    assert main.BACKGROUND_LAST_TICK_UTC is not None


def test_background_status_is_safe_when_worker_not_configured(monkeypatch):
    monkeypatch.delenv("DEMO_SESSION_ID", raising=False)
    monkeypatch.delenv("DEMO_WORKER_TOKEN", raising=False)
    response = client.get("/background/status")
    assert response.status_code == 200
    assert response.json()["configurado"] is False
    assert response.json()["operaciones_reales"] is False
