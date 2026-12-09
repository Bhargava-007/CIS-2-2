# Gavel

Gavel is a cloud-ready online auction and bidding management system where sellers list items, registered bidders compete in real time, auctions extend automatically to prevent last-second sniping, and the highest bidder wins cleanly at close. Built with Python 3.12, FastAPI, PostgreSQL 16, React, and TypeScript, it is designed around strict database-level concurrency invariants so simultaneous bids on the same lot never corrupt prices or double-award winners.

![Gavel Catalogue](docs/screenshots/browse.png)

![Gavel Auction Detail](docs/screenshots/auction-detail.png)

## Features

- **Editorial Auction Catalogue**: Filter by status (live/ended/all), category, and search query; sort by ending soonest, newest, or price; server-time-synced countdowns.
- **Concurrency-Safe Bidding**: Atomic bid placement, quick-increment controls, live 2-second state polling (pauses when tab is hidden), and instant price-change highlight.
- **Anti-Sniping & Automatic Closing**: Bids in the final 2 minutes extend the closing time by 2 minutes; auctions close both lazily on read/bid and periodically via an advisory-locked background sweeper.
- **Listing Management**: Authenticated sellers upload JPEG/PNG/WebP photographs (up to 5 MB), review before publishing, and edit/cancel before the first bid.
- **Activity Tracking**: Masked bidder history (`"Aarav K."`), personal bid status (`winning`, `outbid`, `won`, `lost`), and seller listings overview.
- **Cloud-Ready Foundations**: 12-factor env configuration, stateless app instances, `ObjectStorage` abstraction (`LocalDiskStorage` now, S3 in Phase 2), structured JSON logs with request IDs, and `/health` + `/ready` probes.

## Architecture

```mermaid
flowchart LR
  Browser["Browser (React + TanStack Query)"]
  Nginx["nginx (SPA + /api proxy)"]
  API["FastAPI + Uvicorn (Stateless App)"]
  Sweeper["Background Sweeper Thread"]
  DB["PostgreSQL 16"]
  Storage["ObjectStorage (Local / S3)"]

  Browser -->|"HTTP / Cookies + 2s Poll"| Nginx
  Nginx -->|"Static Assets"| Browser
  Nginx -->|"/api/v1 & /uploads"| API
  API -->|"SELECT ... FOR UPDATE + now()"| DB
  Sweeper -->|"pg_try_advisory_lock"| DB
  API -->|"Images"| Storage
```

See [docs/architecture.md](docs/architecture.md) and [docs/decisions/](docs/decisions/README.md) for Architecture Decision Records.

## How Concurrent Bids Are Kept Correct

1. **Single Transaction + Row Lock**: `POST /api/v1/auctions/{id}/bids` opens one database transaction and locks the target row with `SELECT ... FOR UPDATE`, serializing simultaneous bids for the same item without blocking other lots.
2. **Database Clock (`now()`)**: All timing checks (auction expiry, anti-sniping window, and closing) use PostgreSQL's `now()` rather than application server wall-clock time.
3. **Database Constraints**: `CHECK` constraints (`current_price >= start_price`, positive amounts) and `UNIQUE (auction_id, amount)` on `bids` enforce invariants at the storage engine level.
4. **Advisory-Locked Sweeper**: Multiple app instances can run the 15-second background sweeper safely because each pass acquires `pg_try_advisory_lock` before closing due auctions, and closing is idempotent.

## Tech Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.x (sync, `psycopg` 3), Alembic, Pydantic v2, Argon2 (`argon2-cffi`), PyJWT, Pillow, `uv`, `ruff`, `mypy --strict`, `pytest`.
- **Frontend**: React 19, TypeScript (strict), Vite, Tailwind CSS v4, Radix UI primitives, TanStack Query, React Router, `react-hook-form` + `zod`, `pnpm`, `eslint`, `prettier`, `vitest`, Playwright.
- **Database & Packaging**: PostgreSQL 16, Docker, Docker Compose, nginx, GitHub Actions.

## Quick Start

### Option A: Full Stack with Docker Compose

```bash
# Build and start PostgreSQL, FastAPI backend (runs migrations automatically), and nginx frontend
docker compose up --build -d --wait

# Populate 8 demo users and 24 realistic INR catalogue lots (idempotent)
docker compose --profile seed up --abort-on-container-exit seed
```

Open `http://localhost` in your browser (API docs at `http://localhost:8000/docs`).
Demo accounts use password `gavel-demo-password-123` (e.g., `aarav@gavel.local`).

### Option B: Local Development

```bash
cp .env.example .env
make up
make migrate
make seed
make dev-backend
make dev-frontend
```

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/        # Thin FastAPI routers (auth, auctions, bids, uploads, health)
│   │   ├── core/          # Config, DB, security, rate limiting, errors, JSON logging
│   │   ├── models/        # SQLAlchemy 2.x models (User, Auction, Bid)
│   │   ├── schemas/       # Pydantic v2 request/response schemas
│   │   ├── services/      # Business logic and transactional bidding engine
│   │   ├── storage/       # ObjectStorage protocol + LocalDiskStorage
│   │   └── workers/       # Advisory-locked background auction sweeper
│   ├── alembic/           # Database migrations
│   ├── scripts/           # bid_storm.py concurrent load verification CLI
│   ├── seed/              # Idempotent seed script with Pillow placeholders
│   └── tests/             # Unit, integration, sweeper, and 50-thread concurrency tests
├── frontend/
│   ├── e2e/               # Playwright end-to-end smoke tests
│   └── src/
│       ├── components/    # AppShell, ErrorBoundary, AuctionCard, custom Radix UI primitives
│       ├── lib/           # Typed API client, auth hooks, INR & countdown formatters
│       ├── pages/         # Browse, AuctionDetail, CreateListing, Activity, Login, Register
│       └── styles/        # Design tokens and Tailwind v4 configuration
├── docs/                  # Architecture, ADRs, API reference, screenshots, PROGRESS.md
├── infra/                 # AWS deployment infrastructure (Phase 2)
├── docker-compose.yml
└── Makefile
```

## Testing

```bash
# Run linters, typecheckers, backend pytest (against Postgres), and frontend vitest
make check

# Run Playwright end-to-end smoke tests (with backend + frontend running)
make e2e

# Fire 50 concurrent bids against any running Gavel API
uv run --directory backend python scripts/bid_storm.py --base-url http://localhost:8000
```

## Roadmap: AWS Deployment (Phase 2)

- **Networking**: VPC with public subnets (ALB) and private subnets (EC2 Auto Scaling Group, RDS).
- **Compute & Load Balancing**: Application Load Balancer health-checking `/ready`, routing `/` to S3/CloudFront or nginx and `/api/*` to stateless FastAPI instances in an ASG.
- **Database**: Amazon RDS for PostgreSQL 16 (Multi-AZ) with Secrets Manager credentials.
- **Storage**: `S3Storage` implementation of `ObjectStorage` issuing presigned PUT URLs directly to Amazon S3.
- **Observability**: Structured JSON logs shipped to CloudWatch Logs with request IDs and latency/error alarms.
