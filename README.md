# Real-Time Fraud Detection & Risk Analytics Platform

> Independent portfolio project · ML / Streaming

A transaction review pipeline that produces a risk score and reason codes from interpretable transaction signals.

## What is implemented

`src/real_time_fraud_detection_risk_analytics/core.py` contains the domain logic. The public functions are `validate_records` and `analyze`; their inputs are ordinary Python records so the logic can be tested without cloud credentials.

The current baseline is a rule-based scoring model. It is useful for testing event contracts and review flows; it is not a trained fraud model and should not be used for live payment decisions.

## Technology

Python Kafka PySpark Scikit-learn PostgreSQL Docker

## Run locally

Python 3.10 or newer is required. From this directory:

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m pytest -q
```

If you want to run the HTTP service, start it with the module shown in `pyproject.toml` and the package API file. The interactive API schema is available at `/docs` when the service is running.

## Repository layout

- `src/` — application and domain code
- `tests/` — deterministic tests using local inputs
- `data/` or `examples/` — small example inputs where included
- `docs/` — design, operations, and security notes
- `.github/workflows/` — automated checks

## Design notes

The domain logic is kept separate from cloud services and external providers. That makes the rules testable locally and leaves credentials, deployment topology, and managed-service choices in the infrastructure layer. Example records are synthetic. No production deployment, customer data, benchmark result, or cloud execution is claimed here.

## Next engineering steps

The next step is to connect the relevant managed service, add an integration test against that service, and record the runtime configuration used. Those steps should be completed before describing the project as deployed.

## License

MIT
