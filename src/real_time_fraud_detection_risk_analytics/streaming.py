"""Spark Structured Streaming pipeline consuming Kafka and persisting risk alerts."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any



def score_batch(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    model_path = os.environ.get("FRAUD_MODEL_PATH")
    if model_path:
        try:
            import joblib
            import pandas as pd
        except ImportError as exc:
            raise RuntimeError("Model inference requires pip install -e '.[ml]'") from exc
        model = joblib.load(model_path)
        frame = pd.DataFrame([{
            "amount": float(row.get("amount", 0)),
            "transactions_last_hour": int(row.get("transactions_last_hour", 0)),
            "country_match": int(bool(row.get("country_match", True))),
        } for row in rows])
        scores = model.predict_proba(frame)[:, 1]
        return [{**row, "risk_score": float(score),
                 "decision": "review" if score >= float(os.environ.get("FRAUD_THRESHOLD", "0.5")) else "allow",
                 "reason_codes": ["model_score"]} for row, score in zip(rows, scores)]

    from .core import analyze
    return analyze(rows)


def persist_mongodb(scored: list[dict[str, Any]]) -> None:
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is required for MongoDB persistence")
    from pymongo import MongoClient, UpdateOne
    client = MongoClient(uri)
    collection = client[os.environ.get("MONGODB_DATABASE", "fraud")][os.environ.get("MONGODB_COLLECTION", "alerts")]
    operations = [
        UpdateOne({"transaction_id": row["transaction_id"]}, {"$set": row}, upsert=True)
        for row in scored
    ]
    if operations:
        collection.bulk_write(operations, ordered=False)
    client.close()


def persist_postgres(scored: list[dict[str, Any]]) -> None:
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL is required for PostgreSQL persistence")
    import psycopg
    with psycopg.connect(dsn) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS fraud_alerts (
                transaction_id TEXT PRIMARY KEY,
                risk_score DOUBLE PRECISION NOT NULL,
                decision TEXT NOT NULL,
                reason_codes JSONB NOT NULL,
                scored_at TIMESTAMPTZ NOT NULL
            )
        """)
        connection.executemany("""
            INSERT INTO fraud_alerts (transaction_id, risk_score, decision, reason_codes, scored_at)
            VALUES (%s, %s, %s, %s::jsonb, %s)
            ON CONFLICT (transaction_id) DO UPDATE SET
                risk_score=EXCLUDED.risk_score, decision=EXCLUDED.decision,
                reason_codes=EXCLUDED.reason_codes, scored_at=EXCLUDED.scored_at
        """, [
            (row["transaction_id"], row["risk_score"], row["decision"],
             json.dumps(row.get("reason_codes", [])), datetime.now(timezone.utc))
            for row in scored
        ])


def main() -> None:
    try:
        from pyspark.sql import SparkSession, functions as F, types as T
    except ImportError as exc:
        raise RuntimeError("Streaming requires pip install -e '.[streaming]'") from exc
    schema = T.StructType([
        T.StructField("transaction_id", T.StringType(), False),
        T.StructField("amount", T.DoubleType(), True),
        T.StructField("transactions_last_hour", T.IntegerType(), True),
        T.StructField("country_match", T.BooleanType(), True),
        T.StructField("account_id", T.StringType(), True),
    ])
    spark = SparkSession.builder.appName("kafka-fraud-risk-stream").getOrCreate()
    source = spark.readStream.format("kafka") \
        .option("kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP_SERVERS"]) \
        .option("subscribe", os.environ.get("KAFKA_TOPIC", "transactions")) \
        .option("startingOffsets", os.environ.get("KAFKA_STARTING_OFFSETS", "latest")) \
        .load()
    parsed = source.select(F.from_json(F.col("value").cast("string"), schema).alias("event")).select("event.*")

    def process_batch(batch_df, batch_id: int):
        records = [row.asDict(recursive=True) for row in batch_df.collect()]
        if not records:
            return
        from .core import validate_records
        errors = validate_records(records)
        if errors:
            raise ValueError("Invalid Kafka batch: " + "; ".join(errors))
        scored = score_batch(records)
        persist_mongodb(scored)
        persist_postgres(scored)

    query = (
        parsed.writeStream.foreachBatch(process_batch)
        .option("checkpointLocation", os.environ.get("SPARK_CHECKPOINT_PATH", "/tmp/fraud-checkpoint"))
        .start()
    )
    query.awaitTermination()


if __name__ == "__main__":
    main()
