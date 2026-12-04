import pytest

from real_time_fraud_detection_risk_analytics import core


def test_high_risk_transaction_is_flagged_with_reasons():
    result = core.analyze([{
        "transaction_id": "tx-1",
        "amount": 3500,
        "transactions_last_hour": 12,
        "country_match": False,
    }])[0]
    assert result["decision"] == "review"
    assert result["risk_score"] == 1.0
    assert result["reason_codes"] == ["high_amount", "high_velocity", "country_mismatch"]


def test_low_risk_transaction_is_allowed():
    result = core.analyze([{"transaction_id": "tx-2", "amount": 25}])[0]
    assert result["decision"] == "allow"
    assert result["risk_score"] == 0.0


@pytest.mark.parametrize("amount", [-1, float("nan"), float("inf"), "bad"])
def test_invalid_amount_is_rejected(amount):
    with pytest.raises(ValueError):
        core.analyze([{"transaction_id": "tx", "amount": amount}])


def test_duplicate_transaction_ids_are_rejected():
    row = {"transaction_id": "tx", "amount": 10}
    assert any("duplicated" in error for error in core.validate_records([row, row]))


def test_negative_velocity_is_rejected():
    assert any("non-negative" in error for error in core.validate_records([
        {"transaction_id": "tx", "transactions_last_hour": -1}
    ]))


def test_non_object_rows_are_rejected():
    assert core.validate_records(["bad"]) == ["record[0] must be an object"]
