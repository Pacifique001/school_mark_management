.PHONY: help up down restart logs build migrate seed test-engine test-backend test lint

help:
	@echo "TTC SAVE System Commands:"
	@echo "  make up            - Start all services with Docker Compose"
	@echo "  make down          - Stop all services"
	@echo "  make restart       - Restart services"
	@echo "  make logs          - Tail logs"
	@echo "  make build         - Build container images"
	@echo "  make migrate       - Run Alembic migrations"
	@echo "  make seed          - Seed initial academic and role data"
	@echo "  make test-engine   - Run calculation engine tests"
	@echo "  make test-backend  - Run backend API tests"
	@echo "  make test          - Run all test suites"
	@echo "  make lint          - Lint code with ruff"

up:
	docker compose up -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

build:
	docker compose build

migrate:
	docker compose exec api alembic upgrade head

seed:
	docker compose exec api python -m app.cli.seed_dev

test-engine:
	cd engine && pytest -v

test-backend:
	cd backend && pytest -v

test: test-engine test-backend

lint:
	ruff check backend engine
