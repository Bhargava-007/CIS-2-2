.PHONY: up down dev-backend dev-frontend migrate seed test lint typecheck check e2e

up:
	docker compose up -d db --wait

down:
	docker compose down

dev-backend:
	cd backend && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && pnpm dev

migrate:
	cd backend && uv run alembic upgrade head

seed:
	cd backend && uv run python -m seed.seed

lint:
	cd backend && uv run ruff check . && uv run ruff format --check .
	cd frontend && pnpm lint

typecheck:
	cd backend && uv run mypy app
	cd frontend && pnpm typecheck

test:
	cd backend && uv run pytest
	cd frontend && pnpm test

check: lint typecheck test

e2e:
	cd frontend && pnpm e2e
