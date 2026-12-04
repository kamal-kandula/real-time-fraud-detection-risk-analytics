"""Optional supervised transaction fraud classifier."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import math


FEATURES = ["amount", "transactions_last_hour", "country_match"]


def train_fraud_model(records: list[dict[str, Any]], output_path: str | Path) -> dict[str, Any]:
    try:
        import joblib
        import pandas as pd
        from sklearn.compose import ColumnTransformer
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError as exc:
        raise RuntimeError("Model training requires pip install -e '.[ml]'") from exc
    if len(records) < 30:
        raise ValueError("at least 30 labeled transactions are required")
    required = set(FEATURES + ["is_fraud"])
    if any(not isinstance(row, dict) or not required.issubset(row) for row in records):
        raise ValueError(f"each record must include {sorted(required)}")
    frame = pd.DataFrame(records)
    labels = frame["is_fraud"].astype(int)
    if labels.nunique() != 2 or labels.value_counts().min() < 5:
        raise ValueError("training requires at least five examples in each class")
    features = frame[FEATURES].copy()
    features["country_match"] = features["country_match"].astype(int)
    for column in FEATURES:
        features[column] = pd.to_numeric(features[column], errors="coerce")
    if features.isna().any().any() or not all(math.isfinite(float(x)) for x in features.to_numpy().ravel()):
        raise ValueError("all model features must be finite numeric values")
    x_train, x_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=42, stratify=labels
    )
    pipeline = Pipeline([
        ("scale", StandardScaler()),
        ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
    ])
    pipeline.fit(x_train, y_train)
    probabilities = pipeline.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    metrics = {
        "roc_auc": round(float(roc_auc_score(y_test, probabilities)), 4),
        "average_precision": round(float(average_precision_score(y_test, probabilities)), 4),
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, destination)
    return {"model_path": str(destination), "train_rows": len(x_train), "test_rows": len(x_test), "metrics": metrics,
            "limitations": ["Metrics are a single stratified holdout estimate.", "Do not use as the sole basis for blocking transactions."]}
