# Incident Copilot

![CI](https://github.com/gregorytylervitali24-gif/incident.copilot/actions/workflows/ci.yml/badge.svg)

An automated observability and incident triage platform that ingests real-time telemetry via Redis Streams, detects anomalies using Scikit-learn (`IsolationForest`), persists incidents in PostgreSQL, and generates root-cause summaries via the Groq API—all surfaced in a React dashboard.

## Architecture

```mermaid
flowchart LR
    A[Service Telemetry / Logs] --> B[FastAPI Ingestion API]
    B --> C[Redis Streams]
    C --> D[Anomaly Detector<br/>IsolationForest]
    D --> E[PostgreSQL]
    D --> F[Groq API<br/>AI Triage & RCA]
    F --> E
    E --> G[FastAPI Query API]
    G --> H[React Dashboard]
```

## Key Features

* **Real-Time Ingestion Pipeline:** Decoupled event streaming using FastAPI and Redis Streams for reliable telemetry processing.
* **ML Anomaly Detection:** Automated outlier detection powered by Scikit-learn's `IsolationForest` to flag abnormal behavior before alerts pile up.
* **AI-Assisted Triage:** Uses the Groq API to synthesize incident context into concise, actionable root-cause summaries.
* **Persistent Incident History:** Stores metrics, anomaly scores, and generated incident reports in PostgreSQL.
* **Observability Dashboard:** React frontend for monitoring incoming anomalies and reviewing triage summaries.
* **Containerized & CI-Verified:** Multi-service Docker Compose setup with automated GitHub Actions CI checks on every push to `main`.

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend API** | FastAPI (Python) |
| **Streaming / Queue** | Redis Streams |
| **Anomaly Detection** | Scikit-learn (`IsolationForest`) |
| **AI Triage** | Groq API |
| **Database** | PostgreSQL |
| **Frontend** | React |
| **Infrastructure** | Docker, Docker Compose |
| **CI/CD** | GitHub Actions |

## Quickstart

### Prerequisites
* Docker & Docker Compose
* A Groq API key

### Run Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/gregorytylervitali24-gif/incident.copilot.git
   cd incident.copilot
   ```

2. **Configure environment variables:**
   Create a `.env` file in the root directory and add your credentials:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   POSTGRES_USER=postgres
   POSTGRES_PASSWORD=postgres
   POSTGRES_DB=incident_copilot
   REDIS_URL=redis://redis:6379
   ```

3. **Start all services:**
   ```bash
   docker compose up --build
   ```

4. **Access the platform:**
   Check your `docker-compose.yml` port mappings for the React dashboard and FastAPI docs (`/docs`).

## CI/CD

Every push to `main` triggers the GitHub Actions workflow (`.github/workflows/ci.yml`) to validate the codebase automatically.

## License

MIT
