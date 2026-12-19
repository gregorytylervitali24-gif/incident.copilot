import os
import json
import time
from datetime import datetime
import redis
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/observability")
STREAM_NAME = "logs_stream"
GROUP_NAME = "storage_group"
CONSUMER_NAME = "storage_worker_1"

Base = declarative_base()


class LogEntry(Base):
    __tablename__ = "logs"
    id = Column(Integer, primary_key=True, index=True)
    service = Column(String, index=True)
    severity = Column(String, index=True)
    latency_ms = Column(Float)
    message = Column(String)
    timestamp = Column(DateTime, index=True)


engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    for _ in range(10):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as e:
            print(f"Waiting for Postgres... ({e})")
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


def main():
    init_db()
    r = init_redis()
    print("Storage worker listening on Redis Stream...")

    while True:
        entries = r.xreadgroup(GROUP_NAME, CONSUMER_NAME, {STREAM_NAME: ">"}, count=100, block=1000)
        if not entries:
            continue

        batch = []
        msg_ids = []
        for _, messages in entries:
            for msg_id, fields in messages:
                data = json.loads(fields["data"])
                batch.append(
                    LogEntry(
                        service=data["service"],
                        severity=data["severity"],
                        latency_ms=data["latency_ms"],
                        message=data["message"],
                        timestamp=datetime.fromisoformat(data["timestamp"]),
                    )
                )
                msg_ids.append(msg_id)

        with SessionLocal() as session:
            session.add_all(batch)
            session.commit()

        r.xack(STREAM_NAME, GROUP_NAME, *msg_ids)
        print(f"Inserted {len(batch)} logs into Postgres.")


if __name__ == "__main__":
    main()
