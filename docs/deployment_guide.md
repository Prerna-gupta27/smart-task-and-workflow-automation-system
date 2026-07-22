# STWAS — Deployment Guide

## Prerequisites

| Tool | Version |
|---|---|
| Python | 3.11+ |
| Docker | 24+ |
| Docker Compose | 2.x |
| Git | Any |

---

## 1. Local Development Setup

### Clone and configure environment

```bash
git clone <repo-url>
cd stwas
cp .env.example .env
# Edit .env with your Supabase credentials and Redis URL
```

### Install dependencies

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### Configure Supabase

1. Go to [https://supabase.com](https://supabase.com) → Create a new project
2. Go to **Settings → Database** → copy the **Connection String** (URI format)
3. Replace `postgresql://` with `postgresql+asyncpg://` in the URI
4. Paste as `DATABASE_URL` in your `.env`
5. Copy your **Supabase URL** and **anon key** to `.env`

### Run database migrations

```bash
alembic upgrade head
```

### Start local Redis

```bash
docker run -d -p 6379:6379 redis:7-alpine
```

### Start the API

```bash
uvicorn app.main:app --reload --port 8000
```

### Start Celery worker (separate terminal)

```bash
celery -A app.celery_app worker --loglevel=info
```

### Start Celery beat scheduler (separate terminal)

```bash
celery -A app.celery_app beat --loglevel=info
```

### Access Swagger Docs

```
http://localhost:8000/docs
```

---

## 2. Docker Deployment

### Build and run all services

```bash
# From the project root (stwas/)
docker-compose -f docker/docker-compose.yml up --build -d
```

### Verify services are running

```bash
docker-compose -f docker/docker-compose.yml ps
```

### View logs

```bash
docker-compose -f docker/docker-compose.yml logs -f api
docker-compose -f docker/docker-compose.yml logs -f celery-worker
```

### Run migrations inside container

```bash
docker-compose -f docker/docker-compose.yml exec api alembic upgrade head
```

### Stop all services

```bash
docker-compose -f docker/docker-compose.yml down
```

---

## 3. Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| DATABASE_URL | ✅ | asyncpg PostgreSQL connection string |
| SUPABASE_URL | ✅ | Supabase project URL |
| SUPABASE_KEY | ✅ | Supabase service role key |
| JWT_SECRET_KEY | ✅ | Min 32-char secret for JWT signing |
| REDIS_URL | ✅ | Redis connection URL |
| CELERY_BROKER_URL | ✅ | Redis URL for Celery broker |
| CELERY_RESULT_BACKEND | ✅ | Redis URL for Celery results |
| SMTP_HOST | ⚪ | SMTP server host (e.g., smtp.gmail.com) |
| SMTP_PORT | ⚪ | SMTP port (587 for TLS) |
| SMTP_USERNAME | ⚪ | SMTP email address |
| SMTP_PASSWORD | ⚪ | SMTP app password |
| EMAIL_FROM | ⚪ | Sender email address |

---

## 4. Running Tests

```bash
# Install test extras if needed
pip install pytest pytest-asyncio pytest-cov httpx aiosqlite

# Run all tests
pytest tests/ -v

# With coverage report
pytest tests/ -v --cov=app --cov-report=html

# Open coverage report
# Windows:
start htmlcov/index.html
```

---

## 5. API Documentation

Once running, access interactive docs at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

## 6. Architecture Overview

```
Client (Browser / Postman)
        │
        ▼
┌───────────────┐
│  FastAPI API  │  ← Port 8000
│  (Uvicorn)    │
└───────┬───────┘
        │
   ┌────┴────┐
   │         │
   ▼         ▼
┌──────┐  ┌───────────┐
│ DB   │  │  Redis    │
│Supa  │  │  Cache    │
│base  │  │  + Broker │
└──────┘  └─────┬─────┘
                │
          ┌─────┴──────┐
          │            │
          ▼            ▼
    ┌──────────┐  ┌──────────┐
    │  Celery  │  │  Celery  │
    │  Worker  │  │   Beat   │
    └──────────┘  └──────────┘
```
