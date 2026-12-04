"""Explainable transaction risk rules with strict, deterministic input handling."""
from __future__ import annotations

import math
from typing import Any


def validate_records(records: Any) -> list[str]:
    if not isinstance(records, list):
        return ["records must be a list"]
    errors: list[str] = []
    seen: set[str] = set()
    for index, row in enumerate(records):
        if not isinstance(row, dict):
            errors.append(f"record[{index}] must be an object")
            continue
        transaction_id = row.get("transaction_id")
        if not isinstance(transaction_id, str) or not transaction_id.strip():
            errors.append(f"record[{index}].transaction_id must be non-empty text")
        elif transaction_id in seen:
            errors.append(f"record[{index}].transaction_id is duplicated")
        else:
            seen.add(transaction_id)
        try:
            amount = float(row.get("amount", 0))
            velocity = int(row.get("transactions_last_hour", 0))
        except (TypeError, ValueError):
            errors.append(f"record[{index}] amount and transactions_last_hour must be numeric")
            continue
        if not math.isfinite(amount) or amount < 0:
            errors.append(f"record[{index}].amount must be finite and non-negative")
        if velocity < 0:
            errors.append(f"record[{index}].transactions_last_hour must be non-negative")
        if "country_match" in row and not isinstance(row["country_match"], bool):
            errors.append(f"record[{index}].country_match must be boolean")
    return errors


def analyze(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    errors = validate_records(records)
    if errors:
        raise ValueError("; ".join(errors))

    results = []
    for row in records:
        amount = float(row.get("amount", 0))
        velocity = int(row.get("transactions_last_hour", 0))
        country_match = row.get("country_match", True)
        score = 0.0
        reasons: list[str] = []

        if amount >= 3000:
            score += 0.45
            reasons.append("high_amount")
        elif amount >= 1000:
            score += 0.25
            reasons.append("elevated_amount")
        if velocity >= 10:
            score += 0.35
            reasons.append("high_velocity")
        elif velocity >= 5:
            score += 0.18
            reasons.append("elevated_velocity")
        if not country_match:
            score += 0.25
            reasons.append("country_mismatch")

        results.append({
            "transaction_id": row["transaction_id"],
            "risk_score": round(min(score, 1.0), 4),
            "decision": "review" if score >= 0.5 else "allow",
            "reason_codes": reasons,
        })
    return results
