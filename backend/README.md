# NetGuard-Lite Backend (Domain 1 & Domain 3)

**NetGuard-Lite** is a low-cost edge-based network security and Quality of Service (QoS) monitoring system designed for college computer laboratories and institutional networks.

This directory houses the central **FastAPI** backend and **PostgreSQL/SQLAlchemy** database service that integrates network traffic capture (e.g. via SPAN port mirror), QoS telemetry, machine learning anomaly detection (Isolation Forest), and the React.js dashboard.

---

## Features

- **Traffic & Flow Ingestion**:
  - Ingest individual or high-throughput batch flow records (`/api/v1/traffic/ingest`).
  - Protocol breakdown and volume calculations (`/api/v1/traffic/protocol-distribution`).
- **QoS & Performance Monitoring**:
  - Telemetry for throughput (Mbps), bandwidth utilization (%), latency (ms), packet loss (%), and jitter (ms).
  - Real-time network health evaluation (`EXCELLENT`, `GOOD`, `DEGRADED`, `POOR`).
  - Historical time-series query optimized for frontend charts.
- **Machine Learning Anomaly Detection**:
  - Ingests anomaly scores and feature snapshots (Isolation Forest) from edge monitoring nodes.
- **Security Alert Lifecycle**:
  - Auto-generated or custom security alerts categorized by severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
  - Interactive triage endpoints (`NEW` -> `ACKNOWLEDGED` -> `RESOLVED`).
- **Interactive Dashboard Aggregation**:
  - Consolidated `/api/v1/dashboard/summary` endpoint giving the React frontend all KPI cards in one call.
- **Automatic Documentation**:
  - Swagger UI available at `/docs`
  - ReDoc available at `/redoc`

---

## Quickstart

### 1. Prerequisites
- Python 3.10+
- Optional: PostgreSQL 14+ (or use the built-in SQLite development default)

### 2. Setup Virtual Environment & Dependencies
```powershell
# Navigate to the backend directory
cd backend

# Create virtual environment (if not already created)
python -m venv venv

# Activate virtual environment
# Windows:
..\venv\Scripts\Activate.ps1
# Linux / macOS:
source ../venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `.env.example` to `.env`:
```powershell
cp .env.example .env
```
To configure PostgreSQL, set `DATABASE_URL` in `.env`:
```env
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/netguard_db
```
*(If left unset or set to `sqlite:///./netguard.db`, it will run on SQLite with zero setup required).*

### 4. Seed Realistic Demo Data
Populate the database with sample lab traffic, QoS time-series, ML anomaly detections, and security alerts:
```powershell
python scripts/seed_demo_data.py
```

### 5. Run Backend Server
```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Access Swagger UI at: **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**

---

## Running Automated Tests

Run the complete test suite with Pytest:
```powershell
pytest tests -v
```

---

## API Endpoints Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | System health and API discovery |
| `GET` | `/api/v1/dashboard/summary` | Consolidated metrics for React dashboard |
| `POST` | `/api/v1/traffic/ingest` | Ingest single traffic record |
| `POST` | `/api/v1/traffic/ingest/bulk` | Batch ingest traffic records |
| `GET` | `/api/v1/traffic` | Paginated traffic logs with filtering |
| `GET` | `/api/v1/traffic/protocol-distribution` | Protocol breakdown for pie/bar charts |
| `POST` | `/api/v1/qos/metrics` | Ingest QoS performance metrics |
| `GET` | `/api/v1/qos/current` | Real-time QoS snapshot & health status |
| `GET` | `/api/v1/qos/history` | Historical time-series for Recharts |
| `POST` | `/api/v1/anomalies` | Ingest ML anomaly detection results |
| `GET` | `/api/v1/anomalies` | Paginated list of detected anomalies |
| `POST` | `/api/v1/alerts` | Create new security alert |
| `GET` | `/api/v1/alerts` | Filterable security alerts feed |
| `GET` | `/api/v1/alerts/stats` | Alert counts by severity & status |
| `GET` | `/api/v1/alerts/{id}` | Alert details |
| `PATCH`| `/api/v1/alerts/{id}` | Update status (`ACKNOWLEDGED`, `RESOLVED`) |
