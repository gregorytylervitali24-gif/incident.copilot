from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
import sys
import os

sys.path.insert(0, os.path.abspath("backend"))
from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_ingest_log_queued():
    with patch("app.main.r.xadd", new_callable=AsyncMock) as mock_xadd:
        res = client.post(
            "/api/v1/logs",
            json={
                "service": "auth-service",
                "severity": "INFO",
                "latency_ms": 42.5,
                "message": "User login succeeded",
            },
        )
        assert res.status_code == 202
        assert res.json() == {"status": "queued"}
        mock_xadd.assert_awaited_once()
