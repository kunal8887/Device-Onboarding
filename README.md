# Bulk Device Onboarding & Validation Platform

A production-ready, full-stack application for bulk onboarding and validation of network devices via CSV uploads. Features asynchronous processing, real-time progress streaming, and event-driven architecture.

---

## Executive Summary

This platform enables network operations teams to onboard thousands of devices simultaneously by uploading CSV files. The system validates each record against configurable business rules (MAC address format, IPv4 validity, required fields, uniqueness constraints), processes files asynchronously using Celery workers, persists valid devices to MySQL, and publishes onboarding events to Apache Kafka. A React frontend provides real-time progress monitoring via Server-Sent Events (SSE).

---

## High-Level Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌──────────────┐
│   React SPA     │────▶│   Nginx      │────▶│   FastAPI    │
│   (Vite/TS)     │     │   (Reverse   │     │   (REST API) │
│                 │◀────│    Proxy)    │◀────│              │
│   EventSource   │     └──────────────┘     └──────┬───────┘
│   (SSE)         │                                  │
└─────────────────┘                                  │
                                              ┌──────▼───────┐
                                              │    Redis      │
                                              │  (Broker +    │
                                              │   Pub/Sub)    │
                                              └──────┬───────┘
                                                     │
                                              ┌──────▼───────┐
                                              │  Celery       │
                                              │  Worker       │
                                              └──────┬───────┘
                                                     │
                                    ┌────────────────┼────────────────┐
                                    │                │                │
                             ┌──────▼──────┐  ┌──────▼──────┐  ┌─────▼──────┐
                             │   MySQL 8   │  │    Redis    │  │   Kafka    │
                             │  (Storage)  │  │  (Progress) │  │  (Events)  │
                             └─────────────┘  └─────────────┘  └────────────┘
```

## Architecture Diagram

```mermaid
graph TB
    subgraph Frontend
        A["React SPA<br/>(Vite + TypeScript)"]
    end

    subgraph Proxy
        B["Nginx<br/>(Reverse Proxy)"]
    end

    subgraph Backend
        C["FastAPI<br/>(REST API + SSE)"]
        D["Celery Worker<br/>(CSV Processor)"]
    end

    subgraph Infrastructure
        E["MySQL 8<br/>(Persistent Storage)"]
        F["Redis 7<br/>(Broker + Pub/Sub)"]
        G["Kafka KRaft<br/>(Event Streaming)"]
    end

    A -->|HTTP/SSE| B
    B -->|Proxy| C
    C -->|Enqueue| F
    F -->|Dequeue| D
    D -->|Read/Write| E
    D -->|Progress| F
    D -->|Events| G
    C -->|Subscribe| F
    C -->|Query| E
    F -->|SSE| C
```

---

## Technology Stack

| Layer | Technology | Version |
|---|---|---|
| Frontend | React + TypeScript | 18.3 |
| Build Tool | Vite | 5.3 |
| Backend | FastAPI | 0.111 |
| ORM | SQLAlchemy | 2.0 |
| Migrations | Alembic | 1.13 |
| Database | MySQL | 8.0 |
| Task Queue | Celery | 5.4 |
| Message Broker | Redis | 7-alpine |
| Event Streaming | Apache Kafka (KRaft) | 3.7 |
| Containerization | Docker + Docker Compose | Latest |
| Testing | PyTest | 8.2 |

---

## Setup Instructions

### Prerequisites

```bash
# Docker Desktop
docker --version          # 20.10+
docker compose version    # 2.0+

# Python (for local development)
python --version          # 3.11+

# Node.js (for local development)
node -v                   # 18+
npm -v                    # 9+

# Git
git --version
```

### Quick Start

```bash
# 1. Clone the repository
git clone <repository-url>
cd device-onboarding-platform

# 2. Start all services
docker compose up --build

# 3. Access the application
# Frontend:  http://localhost:3000
# API:       http://localhost:8000
# API Docs:  http://localhost:8000/docs
# ReDoc:     http://localhost:8000/redoc
```

### Local Development (Without Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Celery Worker
celery -A app.workers.celery_app worker --loglevel=info

# Frontend
cd frontend
npm install
npm run dev
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `MYSQL_ROOT_PASSWORD` | `rootpassword` | MySQL root password |
| `MYSQL_DATABASE` | `device_onboarding` | MySQL database name |
| `DATABASE_URL` | `mysql+pymysql://...` | SQLAlchemy database URL |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `CELERY_BROKER_URL` | `redis://redis:6379/0` | Celery broker URL |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/1` | Celery result backend URL |
| `KAFKA_BOOTSTRAP_SERVERS` | `kafka:9092` | Kafka bootstrap servers |
| `UPLOAD_DIR` | `/app/uploads` | Upload directory path |

---

## API Endpoints

| Method | Endpoint | Description | Status |
|---|---|---|---|
| `POST` | `/api/imports` | Upload CSV file | 202 |
| `GET` | `/api/imports` | List all imports | 200 |
| `GET` | `/api/imports/{task_id}` | Get import details | 200 |
| `GET` | `/api/imports/{task_id}/errors` | Get validation errors | 200 |
| `GET` | `/api/imports/{task_id}/events` | SSE progress stream | 200 |
| `GET` | `/health` | Health check | 200 |

Full OpenAPI documentation available at `/docs` when the API is running.

---

## CSV Format

```csv
device_id,serial_number,mac_address,device_type,manufacturer,firmware_version,ip_address,location,purchase_date
DEV-001,SN-001,AA:BB:CC:DD:EE:01,router,Cisco,15.7.3,192.168.1.1,Building A,2024-01-15
```

### Validation Rules

| Field | Required | Validation |
|---|---|---|
| `device_id` | ✅ | Non-empty, unique |
| `serial_number` | ✅ | Non-empty, unique |
| `mac_address` | ✅ | Format: `XX:XX:XX:XX:XX:XX` |
| `device_type` | ✅ | Non-empty |
| `manufacturer` | ❌ | Optional string |
| `firmware_version` | ❌ | Optional string |
| `ip_address` | ❌ | Valid IPv4 if provided |
| `location` | ❌ | Optional string |
| `purchase_date` | ❌ | Format: `YYYY-MM-DD` |

---

## Kafka Events

**Topic:** `device-onboarding-events`

**Event Contract:**
```json
{
  "event_type": "DEVICE_ONBOARDED",
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "device_id": "DEV-001",
  "serial_number": "SN-001",
  "timestamp": "2024-01-15T10:30:00.000000+00:00"
}
```

Events are published **only after successful database commit** to ensure data consistency.

---

## Database Schema

### devices
| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT |
| device_id | VARCHAR(100) | UNIQUE, NOT NULL |
| serial_number | VARCHAR(100) | UNIQUE, NOT NULL |
| mac_address | VARCHAR(17) | NOT NULL |
| device_type | VARCHAR(100) | NOT NULL |
| manufacturer | VARCHAR(255) | NULLABLE |
| firmware_version | VARCHAR(100) | NULLABLE |
| ip_address | VARCHAR(45) | NULLABLE |
| location | VARCHAR(255) | NULLABLE |
| purchase_date | DATE | NULLABLE |
| created_at | DATETIME | NOT NULL |
| updated_at | DATETIME | NOT NULL |

### import_tasks
| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT |
| task_id | VARCHAR(255) | UNIQUE, NOT NULL |
| file_name | VARCHAR(255) | NULLABLE |
| total_records | INTEGER | NOT NULL, DEFAULT 0 |
| processed_records | INTEGER | NOT NULL, DEFAULT 0 |
| successful_records | INTEGER | NOT NULL, DEFAULT 0 |
| failed_records | INTEGER | NOT NULL, DEFAULT 0 |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'PENDING' |
| started_at | DATETIME | NULLABLE |
| completed_at | DATETIME | NULLABLE |
| error_summary | TEXT | NULLABLE |
| created_at | DATETIME | NOT NULL |
| updated_at | DATETIME | NOT NULL |

### import_errors
| Column | Type | Constraints |
|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT |
| import_task_id | BIGINT | FK → import_tasks.id, CASCADE |
| row_number | INTEGER | NOT NULL |
| device_id | VARCHAR(100) | NULLABLE |
| error_message | TEXT | NOT NULL |
| created_at | DATETIME | NOT NULL |

---

## Database Migrations

```bash
# Run migrations (automatic on docker compose up)
alembic upgrade head

# Downgrade
alembic downgrade -1

# Generate new migration
alembic revision --autogenerate -m "description"
```

---

## Testing

```bash
cd backend

# Run all tests
pytest -v

# Run with coverage
pytest --cov=app --cov-report=html -v

# Run specific test files
pytest tests/test_validators.py -v
pytest tests/test_csv_validator.py -v
pytest tests/test_repositories.py -v
pytest tests/test_api.py -v
pytest tests/test_kafka_producer.py -v
pytest tests/test_services.py -v
```

---

## Repository Structure

```
device-onboarding-platform/
├── docker-compose.yml
├── .env
├── .gitignore
├── sample_devices.csv
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── health.py
│   │   │   └── imports.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   └── logging.py
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── events/
│   │   │   ├── __init__.py
│   │   │   └── kafka_producer.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── device.py
│   │   │   ├── import_error.py
│   │   │   └── import_task.py
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── device_repository.py
│   │   │   ├── import_error_repository.py
│   │   │   └── import_task_repository.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── device.py
│   │   │   ├── import_error.py
│   │   │   └── import_task.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── csv_validator.py
│   │   │   ├── device_service.py
│   │   │   └── import_service.py
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   └── validators.py
│   │   └── workers/
│   │       ├── __init__.py
│   │       ├── celery_app.py
│   │       └── csv_processor.py
│   ├── migrations/
│   │   ├── __init__.py
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       ├── __init__.py
│   │       └── 001_initial_tables.py
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_api.py
│       ├── test_csv_validator.py
│       ├── test_kafka_producer.py
│       ├── test_repositories.py
│       ├── test_services.py
│       └── test_validators.py
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── vite-env.d.ts
│       ├── api/
│       │   ├── client.ts
│       │   └── imports.ts
│       ├── components/
│       │   ├── ErrorTable.tsx
│       │   ├── FileDropzone.tsx
│       │   ├── ImportTable.tsx
│       │   ├── MetricsCard.tsx
│       │   ├── ProgressBar.tsx
│       │   ├── StatusBadge.tsx
│       │   └── Toast.tsx
│       ├── hooks/
│       │   ├── useImports.ts
│       │   └── useSSE.ts
│       ├── layouts/
│       │   └── MainLayout.tsx
│       ├── pages/
│       │   ├── Dashboard.tsx
│       │   ├── ImportDetails.tsx
│       │   └── Upload.tsx
│       ├── services/
│       │   └── eventSource.ts
│       └── styles/
│           └── index.css
```

---

## Engineering Assumptions

1. **`device_id` is globally unique** — enforced at both application and database level
2. **`serial_number` is globally unique** — enforced at both application and database level
3. **MAC address uniqueness is NOT enforced** — multiple devices may share MAC addresses (e.g., after re-imaging)
4. **IPv6 is intentionally unsupported** — only IPv4 validation is performed
5. **CSV files may exceed 10,000 rows** — batch processing with configurable batch size (default 100)
6. **Batch inserts improve performance** — valid records are inserted in configurable batches
7. **SSE selected over polling** — for real-time progress without overhead of repeated requests
8. **Kafka events are emitted post-commit** — ensures data consistency between database and event stream
9. **Invalid rows do not block valid rows** — each row is independently validated and processed
10. **Import progress is persisted continuously** — ImportTask record updated every batch for crash recovery

---

## Design Decisions

### Why SSE over WebSockets?
Server-Sent Events are simpler, unidirectional (server→client), HTTP-native, and auto-reconnect. Perfect for progress streaming where the client only needs to receive updates.

### Why Celery over Background Tasks?
Celery provides persistent task queues, retry mechanisms, concurrency control, and horizontal scaling. FastAPI's background tasks are in-process and don't survive restarts.

### Why Kafka KRaft?
KRaft mode eliminates ZooKeeper dependency, simplifying the infrastructure. Auto-topic creation is enabled for ease of use.

### Why Redis for both Broker and Pub/Sub?
Redis serves double duty: Celery task broker and SSE progress pub/sub channel. This minimizes infrastructure while providing low-latency progress updates.

### Why Batch Inserts?
Processing 10,000+ rows individually would be prohibitively slow. Batch inserts (default 100) provide a 10-50x speedup with proper duplicate detection.

---

## Troubleshooting

### Services fail to start
```bash
# Check service logs
docker compose logs fastapi
docker compose logs celery-worker
docker compose logs kafka

# Rebuild from scratch
docker compose down -v
docker compose up --build
```

### Kafka health check fails
Kafka may take 30-60 seconds to initialize in KRaft mode. The health check has a 45-second start period configured.

### Database connection refused
Ensure MySQL is healthy before the API starts. The `depends_on` condition in docker-compose handles this, but MySQL may need additional startup time.

### Upload fails with "Invalid file type"
Ensure the file has a `.csv` extension. The API checks both the extension and content type.

---

## Future Enhancements

- **Authentication & Authorization** — Role-based access control for multi-tenant deployments
- **CSV Template Download** — Provide downloadable CSV templates from the UI
- **Export Results** — Export processing results as CSV/PDF reports
- **Webhook Notifications** — Send completion webhooks to external systems
- **File Size Validation** — Server-side file size limit enforcement
- **Duplicate Detection Across Imports** — Cross-import duplicate checking with merge policies
- **Kafka Consumer Dashboard** — Monitor consumed events in real-time
- **Horizontal Worker Scaling** — Auto-scale Celery workers based on queue depth
- **Data Retention Policies** — Auto-archive or delete old import records

---

## VIDEO DEMONSTRATION 

https://drive.google.com/file/d/1EuPzr7AsEyfFVPZkQqW9hLGS8DU41HtG/view?usp=sharing

## License

MIT License

Copyright (c) 2024 Device Onboarding Platform
