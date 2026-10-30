# OLISTCORE

A PostgreSQL and Python portfolio project for canonical marketplace identities, validated ingestion, atomic multi-seller checkout, split payments, cancellation audit and measurable operations.

## Quick start (PowerShell, Python 3.12+, PostgreSQL 16)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
# For a NEW setup only: copy .env.example to .env and replace placeholders.
docker compose up -d postgres
# Set ADMIN_DATABASE_URL for the bootstrap/migration owner in your shell.
python scripts/migrate.py
python olist_cleaner.py --dry-run
# Set INGEST_DATABASE_URL to postgresql+psycopg://<ingestion credentials>/<database>.
python olist_cleaner.py
# Provision a limited API login and configure JWT_SECRET first.
python scripts/serve.py
```

Existing databases need the adoption/upgrade procedure in [operations](docs/06_operations_runbook.md); Docker no longer automatically applies SQL during initialization. Never delete a volume to apply a schema change. Installation requires network access unless the locked wheels are already cached.

## Dashboard preview (frontend first)

```powershell
.\venv\Scripts\python.exe scripts/serve_dashboard.py
```

Open http://127.0.0.1:5173 in your browser. This is a separate local dashboard. Sample mode and saved ingestion reports run without PostgreSQL or FastAPI. Overview, Seller Pareto and buyer cohorts can optionally query actual PostgreSQL aggregates through analyst-only API endpoints. Buyer tokens cannot grant analyst access. See [actual Overview setup and verification](docs/11_overview_postgresql.md) and [analyst analytics setup](docs/10_live_analytics.md). Stop it with Ctrl+C. Existing API routes remain on port 8000.

The Overview has date-filtered KPI cards, GMV/orders trend, top sellers and current order statuses. Seller search, seller Pareto concentration, repeat-buyer cohort heatmaps, actual ingestion-run quality summaries, metric definitions, CSV exports and load/error/empty states are included. Quality reports are saved run evidence, not a live database audit. See [analytical views](docs/09_analytical_views.md) for sources and definitions. For implementation, metric scope and integration boundaries, see [frontend preview](docs/08_frontend_preview.md).

Tests (Node.js 20+ and the existing Python environment; no npm installation required):

```powershell
node --test frontend/tests/*.test.mjs
.\venv\Scripts\python.exe -m pytest tests/test_dashboard_server.py tests/test_quality_reports.py -q
```

## Project map

- app/: authenticated FastAPI checkout, cancellation, buyer profiles and readiness.
- olist_cleaner.py: deterministic identity/address cleaning, Decimal money, whole-order quarantine and idempotent insert-only PostgreSQL loading.
- migrations/: versioned schema/procedures, audit, liabilities, role grants and profile index.
- scripts/: migration runner, benchmark, local token/server tools and Windows backup/recovery scripts.
- queries/: reproducible profile and seller analytics workloads.
- tests/: unit, API and real PostgreSQL regression tests.
- archive/: deprecated staging SQL and superseded technical specification.
- data/raw/: six required Olist CSVs; raw data and quarantine reports are ignored by Git.

## Tests

```powershell
python -m pytest -q
# Optional integration: set TEST_DATABASE_URL to an EMPTY disposable database first.
python -m pytest tests/test_postgres.py -q
```

API writes require a signed buyer JWT. Checkout now requires customer_token; cancellation requires a reason. Generate LOCAL demonstration tokens using `python scripts/dev_token.py <buyer-uuid>` after configuring JWT_SECRET. See the operations document for roles, endpoint contracts, secret handling and limitations.

## Documentation

- [Business requirements](docs/01_business_requirements.md)
- [Current technical specification](docs/02_technical_specification.md)
- [Python ingestion specification](docs/05_python_ingestion.md)
- [Deployment, verification and recovery](docs/06_operations_runbook.md)
- [Implementation changelog](docs/07_change_log_2026-10-23.md)

Performance and recovery targets are requirements, not universal guarantees. Consult the dated verification evidence in the changelog before quoting results. This project has no payment gateway, stock service, account-balance ledger, commission rules or refund/chargeback integration.

Code is MIT licensed; source dataset usage follows its own terms.

## Performance verification

See [measured SQL and authenticated HTTP results](docs/12_performance_tuning.md). Analytics use bounded transaction-local working memory; global database settings and business data are unchanged. Current [performance acceptance v2.0](docs/13_performance_requirements_revision.md) uses SQL p95 <=400 ms and direct analytics API p95 <=1,000 ms at concurrency 1 / <=1,500 ms at concurrency 4. The saved local reference checks pass these limits. The former <=200 ms SQL limit is a non-blocking stretch goal and remains historically unachieved.
