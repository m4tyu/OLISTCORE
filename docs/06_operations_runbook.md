# 06 - Local deployment, verification and recovery

Updated: 2026-10-23. Run commands from the repository root using PowerShell and Python 3.12+. PostgreSQL 16 client tools must be installed/on PATH for the PowerShell backup scripts. Docker includes these tools inside its container.

## Safe configuration

Copy .env.example to .env only for a new setup; do not overwrite working secrets. Generate a strong bootstrap password and a JWT secret with at least 32 random characters. The local review disabled DEBUG but retained existing database credentials to avoid breaking an existing server. Rotate the old sample password as a separate coordinated operation; changing Compose environment variables does not rotate passwords in an existing volume.

Docker's POSTGRES_ADMIN_USER is the bootstrap administrator. POSTGRES_USER is the API login and should be a member of olist_app_role. Use separate login credentials for API, ingestion, analyst and migration ownership. No real secrets belong in Git, documentation, issue attachments or shell transcripts.

## Fresh installation

1. `python -m venv venv`; `.\venv\Scripts\Activate.ps1`.
2. `python -m pip install -r requirements-lock.txt` (tested development lock), or requirements.txt for runtime-only resolution.
3. Configure .env, then `docker compose up -d postgres`.
4. Set ADMIN_DATABASE_URL to a psycopg connection URI/conninfo for the migration owner; run `python scripts/migrate.py`.
5. Provision LOGIN users locally and grant membership in olist_app_role, olist_ingest_role and olist_analyst_role as appropriate. Set their passwords interactively; group roles are deliberately NOLOGIN. The backup/restore operator requires object access and appropriate restore privileges.
6. Set INGEST_DATABASE_URL for the ingestion login, run a dry-run, inspect quarantine, then load.
7. Set the API login in .env, set JWT_SECRET, run `python scripts/serve.py`. This launcher uses a Windows selector loop for psycopg compatibility; use --port to select another localhost port.

## Existing database upgrade

Back up first. Verify existing 001/002 tables and procedure signatures against the current baseline. Stop write traffic during schema deployment. For an untracked legacy database, run `python scripts/migrate.py --adopt-existing` once after this verification. This records checksums for 001/002 without replaying them, then applies forward migrations atomically. The flag is an operator assertion, not schema-diff validation. Already tracked migrations are checksum-checked and skipped. A mismatch aborts; do not edit an applied migration or reset the volume to bypass it.

Migration 003 replaces order child cascades with RESTRICT, retains order headers through a delete guard, adds order_status_events and order_liabilities, removes the obsolete checkout overload, aligns cancellation SQLSTATEs and installs role grants. Migration 004 adds profile-history indexing and baseline audit events for existing orders. Migration 005 rejects numeric NaN and restricts direct audit writes. The table schema_migrations tracks versions/checksums. The supplied scripts were tested on fresh databases; adopting an unknown legacy schema still requires operator verification.

## API contract changes

Use `Authorization: Bearer <JWT>`. HS256 tokens require sub=buyer UUID, exp, iss=olistcore and aud=olistcore-api (issuer/audience configurable). This demo verifies signed tokens; it is not a registration/login or key-rotation service. `python scripts/dev_token.py <buyer-uuid>` issues a 15-minute LOCAL demonstration token using the configured secret. Production needs a trusted issuer and secret management.

POST /api/v1/orders/checkout requires user_id matching the authenticated subject, customer_token, aware estimated_delivery_date, items and payments. Money accepts decimal strings, up to 10 total digits and 2 decimal places; zero-value allocations are allowed consistently with SQL. Duplicate sequences, unsupported payment methods, out-of-range SMALLINTs and oversized arrays are rejected. Request bodies are bounded to 1 MiB.

POST /api/v1/orders/{uuid}/cancel requires `{ "reason": "Buyer requested cancellation" }`. The buyer must own the order. SQL callers may still call the legacy one-argument procedure as the migration owner; its audit reason explicitly says unspecified legacy caller. Runtime roles cannot use that shortcut. Allowed states: created, approved, invoiced, processing. Rejections use SQLSTATE 22023; missing orders use P0002. Cancellation preserves allocations, records a timestamp/reason/actor and voids pending liabilities only. Settled liabilities are not refunded; refunds/chargebacks are not implemented.

GET /api/v1/buyers/{source-id}/profile returns only the authenticated buyer's history in one query. Lifetime spend is defined as allocated payments excluding canceled/unavailable orders, not a bank-settlement ledger. /health is liveness; /ready checks PostgreSQL and returns 503 when unavailable. Unexpected database messages are not exposed to clients.

## Verification and measurements

`python -m pytest -q` runs unit/API tests and skips database tests unless TEST_DATABASE_URL names a disposable database. Run integration tests against an EMPTY disposable database whose admin may create group roles. Never point tests at the working database. Existing transaction SQL remains usable with `psql -v ON_ERROR_STOP=1 -f tests/verify_transactions.sql`.

Set BENCHMARK_DATABASE_URL and run `python scripts/benchmark.py --source-id <canonical-source-id> --runs 100`. Save plans and counts with hardware, cache, concurrent workload and database settings. Measurements are Execution Time from EXPLAIN ANALYZE, not end-to-end HTTP latency. The script reports measured SQL p95 and does not manufacture an unindexed baseline. Current acceptance is [performance v2.0](13_performance_requirements_revision.md): NFR-02 SQL p95 <=400 ms; NFR-07 direct authenticated HTTP p95 <=1,000 ms at concurrency 1 and <=1,500 ms at concurrency 4. SQL benchmarks do not establish HTTP latency. Use the paired SQL and authenticated HTTP commands in that decision record; preserve raw failures and test context. NFR-01 lookup latency remains <=10 ms. Local results do not establish a production SLA.

## Backup, restore and scheduling

Set up a protected PostgreSQL pg_service.conf entry named olist_backup and a pgpass file for the scheduling account. Run `pwsh -File scripts/backup.ps1` and confirm a custom-format dump plus SHA256 sidecar. Dumps are written as .partial then renamed after pg_restore --list validation; the default retention is seven days. Keep encrypted off-machine copies and monitor failures. Database dumps do not include cluster-level LOGIN roles/passwords; provision them separately. These scripts implement logical snapshots, not WAL/PITR or differential backups.

After manually verifying backups and the account's PostgreSQL tools/secrets, run `pwsh -File scripts/register_backup_task.ps1` to register 30-minute backups. The shorter interval allows margin under the one-hour RPO target. This review did NOT register an unattended task against the working database. Monitor LastTaskResult, archive freshness and available storage. Sleeping/offline hosts and missed runs can violate RPO.

For a drill, create a NEW EMPTY database, provision required group roles, set RESTORE_DATABASE_URL, then run `pwsh -File scripts/restore.ps1 -Archive <dump>`. The script rejects nonempty public-schema targets and restores in one transaction with --exit-on-error, --no-owner and --no-privileges. Reapply role grants with `psql -v ON_ERROR_STOP=1 -f scripts/grants.sql` after restore. Measure the full drill from database provisioning through readiness and verification, not only pg_restore. Compare row counts, balance sums, constraints, audit events and application readiness before cutover. A successful timed local drill is evidence for that environment only.

## Rollback and remaining deployment work

Do not reverse audit/retention migrations by dropping financial history. Roll back application deployment only with a compatible database contract, or restore a verified backup into a separate database and cut over deliberately. Production upgrade, credential rotation, issuer configuration, scheduler registration, off-site retention, WAL policy and representative loaded-workload SLA testing remain deployment tasks.


## Credential separation clarification (2026-10-24)

Compose uses POSTGRES_ADMIN_PASSWORD for its bootstrap administrator; the API uses POSTGRES_USER and POSTGRES_PASSWORD. ADMIN_DATABASE_URL and INGEST_DATABASE_URL remain independent. Changing environment values does not rotate existing PostgreSQL role passwords. The existing local administrator value was preserved before configuring the API login.
