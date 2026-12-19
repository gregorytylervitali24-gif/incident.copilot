import os
import json
import time
from collections import deque
from datetime import datetime, timezone
import numpy as np
import redis
import httpx
from sklearn.ensemble import IsolationForest
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/observability")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_API_URL = os.getenv("LLM_API_URL", "https://api.groq.com/openai/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")

STREAM_NAME = "logs_stream"
GROUP_NAME = "anomaly_group"
CONSUMER_NAME = "anomaly_worker_1"

SEVERITY_MAP = {"INFO": 0, "WARN": 1, "ERROR": 2, "CRITICAL": 3}

Base = declarative_base()


class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    service = Column(String, index=True)
    severity = Column(String)
    avg_latency_ms = Column(Float)
    error_count = Column(Integer)
    summary = Column(Text)
    created_at = Column(DateTime, index=True)


engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    for _ in range(10):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as e:
            print(f"Waiting for Postgres... ({e})", flush=True)
            time.sleep(2)
    raise RuntimeError("Could not connect to Postgres")


def init_redis():
    r = redis.from_url(REDIS_URL, decode_responses=True)
    try:
        r.xgroup_create(STREAM_NAME, GROUP_NAME, id="0", mkstream=True)
    except redis.exceptions.ResponseError as e:
        if "BUSYGROUP" not in str(e):
            raise
    return r


def generate_summary(service: str, recent_logs: list[dict]) -> str:
    error_lines = [
        f"[{l['severity']}] {l['service']} ({l['latency_ms']}ms): {l['message']}"
        for l in recent_logs[-20:]
    ]
    log_blob = "\n".join(error_lines)

    if not LLM_API_KEY or LLM_API_KEY == "your_api_key_here":
        return (
            f"Automated alert: Spike detected in {service} "
            f"({len([l for l in recent_logs if l['severity'] in ('ERROR', 'CRITICAL')])} errors in window). "
            f"Set LLM_API_KEY in .env for AI root-cause analysis (openai/gpt-oss-120b)."
        )

    prompt = (
        f"You are an SRE incident copilot. Analyze these recent logs for '{service}' "
        "and provide a concise 2-3 sentence root-cause hypothesis and recommended immediate fix. Respond in plain text with no Markdown or asterisks.\n\n"
        f"{log_blob}"
    )
    try:
        resp = httpx.post(
            LLM_API_URL,
            headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": LLM_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 600,
                "temperature": 0.2,
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        content = (resp.json()["choices"][0]["message"].get("content") or "").strip()
        return content or f"Anomaly detected in {service}, but LLM returned an empty response."
    except Exception as e:
        return f"Anomaly detected in {service}, but LLM summary failed: {e}"


def main():
    init_db()
    r = init_redis()
    print("Anomaly worker listening on Redis Stream...", flush=True)

    window = deque(maxlen=150)
    recent_anomalies = deque(maxlen=20)
    last_incident_ts = 0.0

    while True:
        entries = r.xreadgroup(GROUP_NAME, CONSUMER_NAME, {STREAM_NAME: ">"}, count=50, block=1000)
        if not entries:
            continue

        msg_ids = []
        new_logs = []
        for _, messages in entries:
            for msg_id, fields in messages:
                data = json.loads(fields["data"])
                window.append(data)
                new_logs.append(data)
                msg_ids.append(msg_id)

        r.xack(STREAM_NAME, GROUP_NAME, *msg_ids)

        if len(window) < 30:
            continue

        X = np.array([[l["latency_ms"], SEVERITY_MAP.get(l["severity"], 0)] for l in window])
        model = IsolationForest(contamination=0.1, random_state=42)
        preds = model.fit_predict(X)

        for log, p in zip(new_logs, preds[-len(new_logs):]):
            if p == -1 or (log["severity"] in ("ERROR", "CRITICAL") and log["latency_ms"] > 500):
                recent_anomalies.append(log)

        now = time.time()
        if len(recent_anomalies) >= 3 and (now - last_incident_ts) > 15:
            anomalies = list(recent_anomalies)
            recent_anomalies.clear()

            top_service = max(set(a["service"] for a in anomalies), key=lambda s: sum(1 for a in anomalies if a["service"] == s))
            avg_lat = float(np.mean([a["latency_ms"] for a in anomalies]))
            err_count = sum(1 for a in anomalies if a["severity"] in ("ERROR", "CRITICAL"))

            if err_count == 0 and avg_lat < 200:
                continue
            last_incident_ts = now

            summary = generate_summary(top_service, list(window))
            with SessionLocal() as session:
                session.add(
                    Incident(
                        service=top_service,
                        severity="CRITICAL" if err_count >= 2 else "WARN",
                        avg_latency_ms=round(avg_lat, 2),
                        error_count=err_count,
                        summary=summary,
                        created_at=datetime.now(timezone.utc),
                    )
                )
                session.commit()
            print(f"[INCIDENT CREATED] {top_service} | avg={avg_lat:.1f}ms | errors={err_count}", flush=True)


if __name__ == "__main__":
    main()
