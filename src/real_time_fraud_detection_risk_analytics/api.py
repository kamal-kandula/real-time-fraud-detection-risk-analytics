"""FastAPI service for explainable rules and optional supervised fraud training."""
from pathlib import Path, PureWindowsPath
from typing import Any
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from . import core
from .model import train_fraud_model

app = FastAPI(
    title="Real-Time Fraud Detection & Risk Analytics Platform",
    version="1.1.0",
    description="Explainable transaction risk rules and optional supervised model training.",
)

class AnalyzeRequest(BaseModel):
    records: list[dict[str, Any]]

class TrainRequest(BaseModel):
    records: list[dict[str, Any]]
    output_path: str = "artifacts/fraud_model.joblib"

@app.get("/health")
def health():
    return {"status": "ok", "service": "real_time_fraud_detection_risk_analytics"}

@app.post("/analyze")
def analyze(payload: AnalyzeRequest):
    errors = core.validate_records(payload.records)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    try:
        return {"result": core.analyze(payload.records)}
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.post("/train")
def train(payload: TrainRequest):
    normalized = payload.output_path.replace(chr(92), "/")
    if os.path.isabs(payload.output_path) or PureWindowsPath(payload.output_path).is_absolute() or ".." in normalized.split("/"):
        raise HTTPException(status_code=422, detail="output_path must be a safe relative path")
    try:
        return train_fraud_model(payload.records, payload.output_path)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
