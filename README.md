# Transaction Fraud Risk Rules & Review API

A deterministic transaction-risk baseline that scores explicit transaction signals and returns reason codes for manual review.

## Implemented

- Validate unique transaction IDs and non-negative finite transaction amounts.
- Score high/elevated amount, transaction velocity, and country mismatch signals.
- Return bounded risk scores and explainable reason codes.
- Expose the rule engine through FastAPI and test its HTTP contract.

The current implementation is a rule-based baseline. Kafka, PySpark streaming, trained scikit-learn models, PostgreSQL persistence, and Docker deployment are not implemented and are not claimed.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
```

## Run the API

```bash
uvicorn real_time_fraud_detection_risk_analytics.api:app --reload
```

Open http://127.0.0.1:8000/docs.

## Risk-use limitations

Thresholds are illustrative and have not been calibrated on labeled fraud outcomes. A rule score is not a fraud probability. Do not block or approve live payments using this demo. Production use requires labeled data, false-positive/false-negative analysis, model governance, human escalation, monitoring, and regulatory review.

## License

MIT