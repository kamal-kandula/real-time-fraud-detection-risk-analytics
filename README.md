# Real-Time Fraud Detection & Risk Analytics Platform

A transaction-risk project with an explainable rules baseline, an optional supervised scikit-learn classifier, and a Kafka + PySpark Structured Streaming pipeline that persists scored alerts to MongoDB and PostgreSQL.

## Implemented

- Validates transaction identifiers, amounts, velocity, and country-match flags.
- Produces deterministic rule-based risk scores and reason codes for manual review.
- Trains an optional logistic-regression classifier from caller-supplied labeled transactions and reports holdout ROC-AUC, average precision, precision, and recall.
- Exposes rule scoring and model training through FastAPI.
- Consumes transaction events from Kafka using Spark Structured Streaming.
- Scores each micro-batch using either the configured Joblib classifier or the deterministic rules baseline.
- Persists alerts with idempotent upserts to MongoDB and PostgreSQL.
- Includes a non-root Docker image for the API.

## Stack

Python, FastAPI, scikit-learn, Kafka, PySpark Structured Streaming, MongoDB, PostgreSQL, Docker.

The rule engine and API are the lightweight default. ML training and streaming integrations are optional extras and require labeled data or external services.

## Setup

Requires Python 3.10+.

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

### Rule scoring

POST /analyze

```json
{
  "records": [
    {"transaction_id":"tx-1001","amount":3500,"transactions_last_hour":12,"country_match":false}
  ]
}
```

### Train a supervised model

Install the ML extra:

```bash
python -m pip install -e ".[ml]"
```

POST /train accepts labeled records with amount, transactions_last_hour, country_match, and is_fraud. At least 30 records and five examples in each class are required. The response includes actual train/test sizes and holdout metrics. It is a baseline, not a validated production fraud model.

## Kafka + PySpark streaming

Install the streaming extra:

```bash
python -m pip install -e ".[streaming]"
```

Configure:

```bash
export KAFKA_BOOTSTRAP_SERVERS="localhost:9092"
export KAFKA_TOPIC="transactions"
export MONGODB_URI="mongodb://localhost:27017"
export DATABASE_URL="postgresql://user:password@localhost:5432/fraud"
export SPARK_CHECKPOINT_PATH="/tmp/fraud-checkpoint"
# Optional supervised inference:
export FRAUD_MODEL_PATH="artifacts/fraud_model.joblib"
export FRAUD_THRESHOLD="0.5"
```

Run the Spark consumer in an environment with a compatible Spark Kafka connector:

```bash
python -m real_time_fraud_detection_risk_analytics.streaming
```

Kafka messages must be JSON with transaction_id, amount, transactions_last_hour, country_match, and optional account_id. The streaming job validates each batch and upserts the scored result into both sinks. Configure Spark's Kafka connector version to match the cluster's Spark/Scala runtime.

## Tests

```bash
pytest -q
python -m compileall -q src tests
```

The default tests are offline and do not require Kafka, Spark, MongoDB, or PostgreSQL. Provider and streaming integration tests should be run against disposable local services before deployment.

## Risk and model limitations

- Rule thresholds are illustrative and are not calibrated on labeled fraud outcomes.
- A risk score is not a calibrated fraud probability.
- Supervised metrics are a single stratified holdout estimate; they are not proof of production performance.
- Fraud is typically class-imbalanced. Production work requires temporal validation, precision-recall analysis, threshold selection tied to loss, drift monitoring, and human escalation.
- Do not block or approve live payments using this portfolio project without independent validation, operational controls, and regulatory review.
- Example requests are synthetic; no real payment data is included.

## License

MIT
