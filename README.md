# Customer Data Pipeline

A containerised data pipeline with three services:

- **Flask Mock Server** (port 5000) — serves 22 fake customer records from a JSON file
- **FastAPI Pipeline Service** (port 8000) — ingests data from Flask into PostgreSQL using `dlt`
- **PostgreSQL** (port 5432) — persistent data store

---

## Prerequisites

- Docker Desktop (running)
- Docker Compose v2+

---

## Quick Start

```bash
# 1. Clone / unzip the project
cd project-root

# 2. Start all three services
docker-compose up -d --build

# 3. Verify all containers are healthy
docker-compose ps
```

Wait ~15 seconds for services to fully start before running the commands below.

---

## Testing the API

### Flask Mock Server

```bash
# Health check
curl http://localhost:5000/api/health

# List customers (paginated)
curl "http://localhost:5000/api/customers?page=1&limit=5"

# Single customer
curl http://localhost:5000/api/customers/CUST001

# 404 example
curl http://localhost:5000/api/customers/DOESNOTEXIST
```

### FastAPI Pipeline Service

```bash
# Health check
curl http://localhost:8000/api/health

# Trigger ingestion (POST)
curl -X POST http://localhost:8000/api/ingest

# List customers from DB (paginated)
curl "http://localhost:8000/api/customers?page=1&limit=5"

# Single customer from DB
curl http://localhost:8000/api/customers/CUST001
```

### Interactive API Docs

FastAPI auto-generates Swagger UI:

```
http://localhost:8000/docs
```

---

## Project Structure

```
project-root/
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── app.py               # Flask REST API
│   ├── data/
│   │   └── customers.json   # 22 customer records
│   ├── Dockerfile
│   └── requirements.txt
└── pipeline-service/
    ├── main.py              # FastAPI app & endpoints
    ├── database.py          # SQLAlchemy engine & session
    ├── models/
    │   └── customer.py      # Customer ORM model
    ├── services/
    │   └── ingestion.py     # dlt pipeline logic
    ├── Dockerfile
    └── requirements.txt
```

---

## Data Flow

```
Flask /api/customers (paginated JSON)
        │
        ▼
FastAPI POST /api/ingest
        │  (fetches all pages, yields records via dlt resource)
        ▼
dlt pipeline → upsert (merge on customer_id)
        │
        ▼
PostgreSQL  customers table
        │
        ▼
FastAPI GET /api/customers  /api/customers/{id}
```

---

## Stopping Services

```bash
docker-compose down          # Stop containers
docker-compose down -v       # Stop containers + remove volumes (clears DB)
```

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| `dlt` with `write_disposition="merge"` | Upserts on `customer_id` — safe to run `/ingest` multiple times |
| `healthcheck` on every service | Prevents race conditions at startup |
| `pgdata` volume | Persists database data across container restarts |
| Gunicorn for Flask | Production-grade WSGI server |
| Uvicorn for FastAPI | Async ASGI server |
