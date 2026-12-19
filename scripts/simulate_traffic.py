import time
import random
import urllib.request
import json

URL = "http://localhost:8000/api/v1/logs"
SERVICES = ["auth-service", "payment-api", "order-service", "search-api"]


def send(payload):
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    urllib.request.urlopen(req, timeout=5).read()


print("Sending 50 normal baseline logs...")
for _ in range(50):
    send({
        "service": random.choice(SERVICES),
        "severity": "INFO",
        "latency_ms": round(random.uniform(20, 80), 2),
        "message": "Request completed successfully",
    })
    time.sleep(0.05)

print("Injecting sudden ERROR/latency spike on payment-api...")
for i in range(12):
    send({
        "service": "payment-api",
        "severity": "ERROR" if i % 2 == 0 else "CRITICAL",
        "latency_ms": round(random.uniform(950, 2400), 2),
        "message": "PostgreSQL connection pool exhausted; timeout after 2000ms",
    })
    time.sleep(0.05)

print("Done! Check incidents table in Postgres.")
