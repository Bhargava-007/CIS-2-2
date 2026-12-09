# Changelog

All notable changes to Gavel are documented in this file.

## [1.0.0] - 2026-12-09
### Added
- Production safety validation refusing startup in `production`/`staging` with default/short `JWT_SECRET_KEY` or `COOKIE_SECURE=false`.
- Independent Playwright e2e tests for register, login, image upload listing, live 2s polling outbid flow, and ended-auction views.
- Sequential bidding mode and p50/p95 latency + rejection-reason reporting in `backend/scripts/bid_storm.py`.

### Fixed
- Seed user emails updated to `@example.com` for `EmailStr` validation compatibility.
- Search placeholder and tab focus padding refined for 390px mobile viewports.

## [0.9.0] - 2026-12-09
### Added
- Multi-stage non-root Dockerfiles for backend (`uvicorn`) and frontend (`nginx` with `/api` proxy).
- Full-stack `docker-compose.yml` with automatic migrations and optional `seed` profile.
- GitHub Actions CI workflow (lint, typecheck, Postgres-backed tests, Docker image builds).
- Architecture documentation, 5 ADRs, UI screenshots, and full `README.md`.

## [0.8.0] - 2026-12-09
### Changed
- Accessibility and subtraction polish pass achieving 100/100 Lighthouse Accessibility on Browse and Auction detail.

## [0.7.0] - 2026-12-09
### Added
- Frontend pages: Browse, Auction detail (with 2s polling and server-synced countdown), Ended view, Create listing, My activity, Login/Register, and 404/Error views.
- Playwright end-to-end smoke test suite.

## [0.6.0] - 2026-12-09
### Added
- React + TypeScript + Vite + Tailwind v4 frontend foundation with editorial design tokens, self-hosted fonts, custom Radix UI primitives, and `/styleguide`.

## [0.5.0] - 2026-12-09
### Added
- Idempotent seed script (`backend/seed/seed.py`) generating 8 users, 24 INR catalogue lots, bid histories, and Pillow placeholder images.
- API reference in `docs/api.md`.

## [0.4.0] - 2026-12-09
### Added
- Transactional bidding engine (`SELECT ... FOR UPDATE`, DB `now()`, anti-sniping), lazy closing, advisory-locked sweeper, polling `/state` endpoint, 50-thread concurrency tests, and `bid_storm.py`.

## [0.3.0] - 2026-12-09
### Added
- Auction CRUD, filtering/sorting/pagination, `ObjectStorage` abstraction with `LocalDiskStorage`, and validated image uploads.

## [0.2.0] - 2026-12-09
### Added
- Argon2 registration/login, `httpOnly` JWT cookie sessions, and per-IP auth rate limiting.

## [0.1.0] - 2026-12-09
### Added
- FastAPI app factory, 12-factor settings, structured JSON logging, error envelopes, SQLAlchemy 2.x models, and initial Alembic migration.
