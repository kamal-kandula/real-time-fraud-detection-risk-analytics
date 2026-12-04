from real_time_fraud_detection_risk_analytics.streaming import score_batch


def test_stream_batch_uses_explainable_rules_without_model_artifact(monkeypatch):
    monkeypatch.delenv("FRAUD_MODEL_PATH", raising=False)
    rows = [{
        "transaction_id": "tx-stream-1",
        "amount": 3500,
        "transactions_last_hour": 12,
        "country_match": False,
    }]
    result = score_batch(rows)
    assert result[0]["decision"] == "review"
    assert result[0]["reason_codes"] == ["high_amount", "high_velocity", "country_mismatch"]
