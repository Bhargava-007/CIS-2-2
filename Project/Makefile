.PHONY: up down dev-backend dev-frontend migrate seed test lint typecheck check e2e

up:
	docker compose up -d db --wait

down:
	docker compose down

dev-backend:
	uv run --directory backend uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	pnpm --dir frontend dev

migrate:
	uv run --directory backend alembic upgrade head

seed:
	uv run --directory backend python -m seed.seed

lint:
	python scripts/run_checks.py lint

typecheck:
	python scripts/run_checks.py typecheck

test:
	python scripts/run_checks.py test

check:
	python scripts/run_checks.py check

e2e:
	pnpm --dir frontend e2e
