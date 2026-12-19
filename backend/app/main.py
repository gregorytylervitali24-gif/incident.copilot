import os
import json
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import redis.asyncio as redis
from sqlalchemy import create_engine, text

app = FastAPI(title="Incident Copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True)
engine = create_engine(os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/observability"))

STREAM_NAME = "logs_stream"


class LogEvent(BaseModel):
    service: str
    severity: str
    latency_ms: float
    message: str
    timestamp: str | None = None


@app.post("/api/v1/logs", status_code=202)
async def ingest_log(event: LogEvent):
    payload = event.model_dump()
    if not payload["timestamp"]:
        payload["timestamp"] = datetime.now(timezone.utc).isoformat()

    await r.xadd(STREAM_NAME, {"data": json.dumps(payload)}, maxlen=50000)
    return {"status": "queued"}


@app.get("/api/v1/logs")
def get_logs(service: str | None = None, severity: str | None = None, limit: int = 50):
    query = "SELECT id, service, severity, latency_ms, message, timestamp FROM logs WHERE 1=1"
    params = {"limit": limit}
    if service:
        query += " AND service = :service"
        params["service"] = service
    if severity:
        query += " AND severity = :severity"
        params["severity"] = severity
    query += " ORDER BY id DESC LIMIT :limit"

    with engine.connect() as conn:
        rows = conn.execute(text(query), params).mappings().all()
    return [dict(row) for row in rows]


@app.get("/api/v1/incidents")
def get_incidents(limit: int = 20):
    query = """
        SELECT id, service, severity, avg_latency_ms, error_count, summary, created_at
        FROM incidents
        ORDER BY id DESC
        LIMIT :limit
    """
    with engine.connect() as conn:
        rows = conn.execute(text(query), {"limit": limit}).mappings().all()
    return [dict(row) for row in rows]


@app.get("/health")
async def health():
    return {"status": "ok"}
