from fastapi.testclient import TestClient
from real_time_fraud_detection_risk_analytics.api import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze_endpoint_returns_domain_result():
    response = client.post("/analyze", json={"records": [{"transaction_id":"tx-1","amount":4000,"transactions_last_hour":12,"country_match":False}]})
    assert response.status_code == 200
    assert "result" in response.json()


def test_invalid_payload_returns_422():
    response = client.post("/analyze", json={"records": "not-a-list"})
    assert response.status_code == 422
