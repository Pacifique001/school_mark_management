# TTC SAVE Academic Marks Management & Report System

**School Code:** 221311 · **Academic Year:** 2026/2027 · **Target:** Years 1–3  
Teacher Training College in Rwanda (TTC SAVE).

---

## 1. Architecture Overview

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, Alembic, Argon2id, PyJWT, WeasyPrint, openpyxl.
- **Frontend:** React 18, TypeScript (strict), Vite, Tailwind CSS, shadcn/ui, TanStack Query & Table, React Hook Form, Zod.
- **Engine:** Pure Python package (`ttc_engine`) with `Decimal` arithmetic, zero web or database imports, fully unit-tested with golden and negative tests.
- **Database:** PostgreSQL 16 modular schemas (`iam`, `acad`, `people`, `assess`, `result`, `report`, `ops`).
- **Jobs:** PostgreSQL-backed queue (`ops.jobs`, `FOR UPDATE SKIP LOCKED`).
- **Infrastructure:** Docker Compose, Nginx reverse proxy with security headers, automated backups.

---

## 2. Quickstart

```bash
# 1. Start all services
docker compose up -d --build

# 2. Run migrations
docker compose exec api alembic upgrade head

# 3. Seed roles, permissions, and academic structure
docker compose exec api python -m app.cli.seed_dev

# 4. Create initial administrator
docker compose exec api python -m app.cli.create_admin --email admin@ttcsave.rw --password ChangeMeSecure123!
```

Access:
- Frontend SPA: http://localhost
- API Documentation (Swagger): http://localhost/docs

---

## 3. Running Test Suites

```bash
# Calculation Engine Tests (Golden & Negative Tests)
cd engine && pytest -v

# Backend API & RBAC Tests
cd backend && pytest -v

# Frontend Component Tests
cd frontend && npm test
```

For detailed specifications and operational runbooks, see the `docs/` directory.
