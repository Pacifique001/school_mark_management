# TTC SAVE — Operations Runbook & Local Developer Guide

**School Code:** 221311 · **Academic Year:** 2026/2027

---

## 1. System Requirements & Prerequisites

- **Docker & Docker Compose:** Docker Desktop 24+ with Compose v2+
- **Python:** Python 3.11 or 3.12 (standard packages: `pip`, `venv`)
- **Node.js:** Node.js v20+ or v24+ with `npm`
- **PostgreSQL Client (Optional):** `psql` 16

---

## 2. Quickstart with Docker Compose

1. **Clone & Navigate:**
   ```bash
   cd ttc-save
   ```

2. **Environment Configuration:**
   Copy the example environment configuration:
   ```bash
   cp .env.example .env
   ```
   Verify keys: `POSTGRES_PASSWORD`, `SECRET_KEY`, `ALGORITHM`, `DATABASE_URL`.

3. **Start All Services:**
   ```bash
   docker compose up -d --build
   ```
   Services launched:
   - `postgres`: Port `5432` (PostgreSQL 16)
   - `api`: Port `8000` (FastAPI Modular Monolith)
   - `worker`: Background task consumer (`ops.jobs`)
   - `web`: Port `5173` (React Vite SPA)
   - `nginx`: Port `80` / `443` (Reverse proxy with security headers)

4. **Verify Health:**
   ```bash
   curl http://localhost:8000/api/v1/health
   ```

---

## 3. Database Initialization & Seeding

1. **Run Alembic Migrations:**
   ```bash
   docker compose exec api alembic upgrade head
   ```

2. **Seed Initial Roles, Permissions & Academic Structure:**
   ```bash
   docker compose exec api python -m app.cli.seed_dev
   ```

3. **Create Default Administrator Account:**
   ```bash
   docker compose exec api python -m app.cli.create_admin --email admin@ttcsave.rw --password ChangeMeSecure123!
   ```

---

## 4. Local Development Without Docker

### 4.1 Backend
```bash
cd backend
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

pip install -e .
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 4.2 Calculation Engine (`ttc_engine`)
```bash
cd engine
pip install -e .
pytest tests/
```

### 4.3 Frontend
```bash
cd frontend
npm install
npm run dev
```

---

## 5. Running Test Suites

- **Run Engine Unit & Golden Tests:**
  ```bash
  cd engine && pytest -v
  ```
- **Run Backend API & Permission Tests:**
  ```bash
  cd backend && pytest -v
  ```
- **Run Frontend Component & Table Tests:**
  ```bash
  cd frontend && npm test
  ```
- **Run End-to-End Tests (Playwright):**
  ```bash
  cd e2e && npx playwright test
  ```

---

## 6. Troubleshooting Common Issues

- **Port 5432 in use:** Change `POSTGRES_PORT` in `.env` or stop local PostgreSQL service.
- **Permission Denied on WeasyPrint:** Verify `cairo`, `pango`, and `gdk-pixbuf` libraries in Docker container.
- **Migrations Conflict:** Inspect `alembic heads` and run `alembic merge`.
