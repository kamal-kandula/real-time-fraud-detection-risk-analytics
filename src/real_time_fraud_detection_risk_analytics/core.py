"""Deterministic domain logic; external infrastructure is kept behind adapters."""
from typing import Any

def validate_records(records: list[dict[str, Any]]) -> list[str]:
    if not isinstance(records,list): return ["records must be a list"]
    return [f"record[{i}] must be an object" for i,r in enumerate(records) if not isinstance(r,dict)]

def analyze(records):
    out=[]
    for r in records:
        amount=float(r.get("amount",0)); velocity=int(r.get("transactions_last_hour",0)); match=bool(r.get("country_match",True)); score=0; reasons=[]
        if amount>=3000: score+=.45; reasons.append("high_amount")
        elif amount>=1000: score+=.25; reasons.append("elevated_amount")
        if velocity>=10: score+=.35; reasons.append("high_velocity")
        elif velocity>=5: score+=.18; reasons.append("elevated_velocity")
        if not match: score+=.25; reasons.append("country_mismatch")
        out.append({"transaction_id":r.get("transaction_id"),"risk_score":round(min(score,1),4),"decision":"review" if score>=.5 else "allow","reason_codes":reasons})
    return out
