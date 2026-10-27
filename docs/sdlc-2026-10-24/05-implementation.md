# Local implementation

Reviewed: October 24, 2026. Run these blocks from the repository root in PowerShell. Use a **fresh checkout/new database volume** for steps 2–6. This guide has source-verified commands; the complete fresh setup was not rerun during documentation. Expected results below are acceptance checks, not a claim of execution.

The repository download URL and dataset acquisition rights/source are \[TODO: verify\]. Obtain the existing repository and the six files listed in page 03 before starting. No fictitious clone URL is supplied.

## 1. Check prerequisites and install Python dependencies

Prerequisites: Docker Desktop running, Python 3.12+, Git, and PowerShell. Installations of these host tools are \[TODO: verify\] for the reader's machine.

```powershell
Set-Location -LiteralPath (Read-Host 'Absolute path to your fresh OLISTCORE checkout')
python --version
docker compose version
git rev-parse HEAD
python -m venv venv
& .\venv\Scripts\python.exe -m pip install -r requirements-lock.txt
& .\venv\Scripts\python.exe -m pip check
```

Expected: Python 3.12 or newer; Docker Compose version; a commit SHA; installed locked dependencies; “No broken requirements found.” Network access or cached wheels are required. Commands invoke the environment Python directly and do not require activation-policy changes.

## 2. Generate fresh local configuration

The following documentation-only bootstrap snippet creates random local credentials. It is not a new runtime feature. It refuses to overwrite an existing .env. Keep that file private; do not attach it to Linear.

```powershell
@'
from pathlib import Path
from dotenv import dotenv_values, set_key
import secrets
p = Path(".env")
if p.exists():
    raise SystemExit("STOP: .env exists; use the existing-database procedure.")
p.write_text(Path(".env.example").read_text(encoding="utf-8"), encoding="utf-8")
for key in ("POSTGRES_ADMIN_PASSWORD", "POSTGRES_PASSWORD", "JWT_SECRET"):
    set_key(str(p), key, secrets.token_urlsafe(48))
set_key(str(p), "OLIST_INGEST_PASSWORD", secrets.token_urlsafe(48))
set_key(str(p), "POSTGRES_PORT", "55432")
print("Fresh .env created; secrets not displayed; PostgreSQL port 55432.")
'@ | & .\venv\Scripts\python.exe -
docker compose up -d postgres
docker compose ps
```

Expected: .env created and postgres healthy after startup. Port 55432 reduces collision with a typical 5432 installation; it does not guarantee availability. Compose uses a fixed container name `olist_db`. If that name or this checkout's existing volume is already in use, stop and follow the existing-database path; changing .env does not rotate an existing role password. Do not remove a volume to fix migration/configuration problems.

## 3. Configure migration connection and apply schema

This stores local connection strings in the ignored .env so existing helpers can load them. Production secret management is \[TODO: verify\].

```powershell
@'
from dotenv import dotenv_values, set_key
from psycopg.conninfo import make_conninfo
c = dotenv_values(".env")
dsn = make_conninfo(host=c["POSTGRES_HOST"], port=c["POSTGRES_PORT"],
    dbname=c["POSTGRES_DB"], user=c["POSTGRES_ADMIN_USER"],
    password=c["POSTGRES_ADMIN_PASSWORD"])
set_key(".env", "ADMIN_DATABASE_URL", dsn)
print("Migration connection configured without displaying credentials.")
'@ | & .\venv\Scripts\python.exe -
& .\venv\Scripts\python.exe scripts/migrate.py
& .\venv\Scripts\python.exe scripts/migrate.py
```

Expected first run: Applied 001_init_schema.sql through 005_financial_and_audit_guards.sql. Second run: no Applied lines and exit code 0. All migration work uses a transaction; changed checksums cause an error.

## 4. Provision separate local LOGIN accounts

Run after migrations created the group roles. The snippet refuses to reuse existing login names. It uses PostgreSQL SQL composition to quote credentials and identifiers.

```powershell
@'
import psycopg
from psycopg import sql
from dotenv import dotenv_values, set_key
from sqlalchemy import URL
c = dotenv_values(".env")
accounts = [
    (c["POSTGRES_USER"], c["POSTGRES_PASSWORD"], "olist_app_role"),
    ("olist_ingest", c["OLIST_INGEST_PASSWORD"], "olist_ingest_role"),
    ("olist_analyst", None, "olist_analyst_role"),
]
with psycopg.connect(c["ADMIN_DATABASE_URL"]) as conn:
    for name, password, group in accounts:
        if conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (name,)).fetchone():
            raise RuntimeError(f"STOP: existing login {name}; review its ownership and credentials.")
        if password is None:
            import secrets
            password = secrets.token_urlsafe(48)
            set_key(".env", "OLIST_ANALYST_PASSWORD", password)
        conn.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
            sql.Identifier(name), sql.Literal(password)))
        conn.execute(sql.SQL("GRANT {} TO {}").format(
            sql.Identifier(group), sql.Identifier(name)))
uri = URL.create("postgresql+psycopg", username="olist_ingest",
    password=c["OLIST_INGEST_PASSWORD"], host=c["POSTGRES_HOST"],
    port=int(c["POSTGRES_PORT"]), database=c["POSTGRES_DB"]).render_as_string(hide_password=False)
set_key(".env", "INGEST_DATABASE_URL", uri)
print("API, ingestion and analyst accounts provisioned; ingestion configured.")
'@ | & .\venv\Scripts\python.exe -
```

Expected: three LOGIN accounts with separate group memberships. No credential values printed. API configuration already uses POSTGRES_USER/POSTGRES_PASSWORD. Group roles themselves remain NOLOGIN.

## 5. Validate inputs, inspect quarantine, then load

If the six CSVs are already in data/raw, skip the copy block. Otherwise copy them from an existing local source folder:

```powershell
$csvSource = Read-Host 'Absolute folder containing the six Olist CSVs'
New-Item -ItemType Directory -Force data/raw | Out-Null
@(
 'olist_customers_dataset.csv',
 'olist_orders_dataset.csv',
 'olist_order_items_dataset.csv',
 'olist_order_payments_dataset.csv',
 'olist_products_dataset.csv',
 'olist_sellers_dataset.csv'
) | ForEach-Object {
    Copy-Item -LiteralPath (Join-Path $csvSource $_) -Destination data/raw -ErrorAction Stop
}
Get-ChildItem data/raw/olist_*_dataset.csv | Select-Object Name
& .\venv\Scripts\python.exe olist_cleaner.py --dry-run
```

Expected: six required filenames exist; dry-run prints JSON with status validated and writes data/quarantine/<run_id>/summary.json plus quarantine.jsonl. Counts depend on input files.

```powershell
$reviewRun = Get-ChildItem data/quarantine -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-Content -LiteralPath (Join-Path $reviewRun.FullName 'summary.json')
Get-Content -LiteralPath (Join-Path $reviewRun.FullName 'quarantine.jsonl') -TotalCount 3
```

Expected: counts/reasons and sample events when present. These files contain source records; review locally. Confirm timezone policy and rejection reasons before continuing.

```powershell
& .\venv\Scripts\python.exe olist_cleaner.py
& .\venv\Scripts\python.exe olist_cleaner.py
```

Expected first run: status loaded and inserted_counts. Expected unchanged rerun: all six inserted_counts equal 0. The October 23 sample counts are historical comparisons, not mandatory outputs for different input files.

## 6. Start API and verify readiness

```powershell
& .\venv\Scripts\python.exe scripts/serve.py --port 8000
```

Expected: server listening on [http://127.0.0.1:8000](<http://127.0.0.1:8000>). Keep this terminal running. Use Ctrl+C to stop it.

In a second PowerShell terminal:

```powershell
Set-Location -LiteralPath (Read-Host 'Absolute path to the same checkout')
Invoke-RestMethod http://127.0.0.1:8000/health | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/ready | ConvertTo-Json
Start-Process http://127.0.0.1:8000/docs
```

Expected: healthy service JSON, then {"status":"ready"}; interactive API documentation opens. Liveness alone does not prove database access.

## 7. Copy-paste authenticated demonstration

This reads existing master IDs from the local database. It creates a demonstration order and then cancels it. Run only on your local demonstration database.

```powershell
$demo = @'
import json, psycopg
from dotenv import dotenv_values
c = dotenv_values(".env")
with psycopg.connect(c["ADMIN_DATABASE_URL"]) as conn:
    buyer = conn.execute("SELECT user_id,user_unique_id FROM users WHERE user_unique_id IS NOT NULL ORDER BY user_unique_id LIMIT 1").fetchone()
    product = conn.execute("SELECT product_id FROM products ORDER BY product_id LIMIT 1").fetchone()
    seller = conn.execute("SELECT seller_id FROM sellers ORDER BY seller_id LIMIT 1").fetchone()
    if not all((buyer, product, seller)):
        raise SystemExit("Load accepted masters before this demo.")
    print(json.dumps(dict(buyer=str(buyer[0]), source=buyer[1], product=str(product[0]), seller=str(seller[0]))))
'@ | & .\venv\Scripts\python.exe -
$ids = $demo | ConvertFrom-Json
$token = & .\venv\Scripts\python.exe scripts/dev_token.py $ids.buyer
$headers = @{ Authorization = "Bearer $token" }
$body = @{
    user_id = $ids.buyer
    customer_token = [guid]::NewGuid().ToString()
    estimated_delivery_date = [DateTimeOffset]::UtcNow.AddDays(7).ToString('o')
    items = @(@{ order_item_id=1; product_id=$ids.product; seller_id=$ids.seller; price='10.10'; freight_value='0.20' })
    payments = @(@{ payment_sequential=1; payment_type='credit_card'; payment_installments=1; payment_value='10.30' })
} | ConvertTo-Json -Depth 6
$order = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/orders/checkout -Headers $headers -ContentType 'application/json' -Body $body
$order | ConvertTo-Json
$profileUrl = 'http://127.0.0.1:8000/api/v1/buyers/' + [uri]::EscapeDataString($ids.source) + '/profile'
Invoke-RestMethod -Uri $profileUrl -Headers $headers | ConvertTo-Json -Depth 6
Invoke-RestMethod -Method Post -Uri ("http://127.0.0.1:8000/api/v1/orders/" + $order.order_id + "/cancel") -Headers $headers -ContentType 'application/json' -Body '{"reason":"Local portfolio demonstration"}' | ConvertTo-Json
```

Expected: checkout returns UUID, total_amount 10.30, status COMMITTED; profile returns the same authenticated buyer; cancellation returns status canceled. The database order status begins created, then changes to canceled. Do not paste the generated token into documentation.

## 8. Run tests and inspect schema

```powershell
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
$unitTemp = Join-Path (Get-Location) ('tmp/tests-' + [guid]::NewGuid().ToString('N'))
& .\venv\Scripts\python.exe -m pytest -q --basetemp=$unitTemp
```

Expected: unit/API tests execute; database integration tests skip because TEST_DATABASE_URL is unset. Full HTTP tests stalled in this review's sandbox; run them in a normal development terminal and record the result \[TODO: verify\].

For the subset verified during documentation:

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$unitTemp = Join-Path (Get-Location) ('tmp/tests-' + [guid]::NewGuid().ToString('N'))
& .\venv\Scripts\python.exe -m pytest tests/test_cleaner.py tests/test_api.py::test_database_bounds tests/test_api.py::test_duplicate_sequences -q --basetemp=$unitTemp
```

Expected on the reviewed baseline: 24 passed, one upstream deprecation warning.

For integration, create a new uniquely named disposable database using the existing local admin connection. It must not be the working database:

```powershell
$env:TEST_DATABASE_URL = @'
import uuid, psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from dotenv import dotenv_values
c = dotenv_values(".env")
name = "olist_test_" + uuid.uuid4().hex
with psycopg.connect(c["ADMIN_DATABASE_URL"], autocommit=True) as conn:
    conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
params = conninfo_to_dict(c["ADMIN_DATABASE_URL"])
params["dbname"] = name
print(make_conninfo(**params))
'@ | & .\venv\Scripts\python.exe -
$integrationTemp = Join-Path (Get-Location) ('tmp/tests-' + [guid]::NewGuid().ToString('N'))
& .\venv\Scripts\python.exe -m pytest tests/test_postgres.py -q --basetemp=$integrationTemp
Remove-Item Env:TEST_DATABASE_URL
```

Expected: migrations apply to a new database; integration tests pass without skips. Current review did not execute this block. The new test database remains for inspection; remove it deliberately after verification.

```powershell
$env:INGEST_DATABASE_URL = & .\venv\Scripts\python.exe -c "from dotenv import dotenv_values; print(dotenv_values('.env')['INGEST_DATABASE_URL'])"
& .\venv\Scripts\python.exe scripts/export_dbml.py
Test-Path docs/schema.dbml
```

Expected: True and refreshed nine-table DBML. The exporter reads a shell variable; unlike some helpers, it does not load .env itself.

## 9. Existing database path

Do not run the fresh credential-generation/provisioning blocks against an existing server. Verify backup and baseline first. Existing adoption compatibility is \[TODO: verify\] for the actual database.

After manual comparison confirms legacy 001/002 objects match:

```powershell
$env:ADMIN_DATABASE_URL = Read-Host 'Migration-owner PostgreSQL connection string'
& .\venv\Scripts\python.exe scripts/migrate.py --adopt-existing
```

Expected: Adopted 001/002 only when untracked, then forward migrations apply. This flag asserts operator verification; it does not perform a schema diff. For an already tracked database, use scripts/migrate.py without the flag. Update credentials through a coordinated database-role change; Compose settings do not rotate existing passwords.

## Implementation process flow — October 27 expansion

This flow connects the phase's inputs, decisions, outputs and rework paths. Human review gates are a proposed operating guide, not evidence of historical automated approvals.

```mermaid
flowchart TD
  A[Reviewed change and acceptance] --> B[Prepare dependencies and isolated environment]
  B --> C[Validate relevant tests on disposable database]
  C --> D{Verification passes?}
  D -- No --> X[Fix or investigate and preserve evidence]
  X --> C
  D -- Yes --> E{Existing target database?}
  E -- Yes --> F[Verify backup baseline and compatibility]
  E -- No --> G[Confirm fresh target configuration]
  F --> M[Run checksummed forward migrations]
  G --> M
  M --> R[Provision separate login memberships]
  R --> DR[Dry-run source validation]
  DR --> Q{Quarantine and source policy reviewed?}
  Q -- No --> P[Resolve data or policy issue]
  P --> DR
  Q -- Yes --> L[Load accepted snapshots transactionally]
  L --> API[Start API with limited credentials]
  API --> SM[Readiness and authenticated smoke checks]
  SM --> OK{Acceptance evidence complete?}
  OK -- No --> H[Investigate using compatible rollback or separate restore]
  OK -- Yes --> DOC[Record evidence and update documentation]
  DOC --> OP[Monitor and maintain]
```

Read [09 — Phase Flows](https://linear.app/matthewspace/document/09-planning-design-and-architecture-and-implementation-flows-24962e268dea) for the stage table, acceptance gates and failure handling. Use [08 — Milestone and Issue Breakdown](https://linear.app/matthewspace/document/08-project-refresh-milestones-and-issue-breakdown-7a226991f341) to open the corresponding parent and child issues. Existing setup commands and expected results remain the executable reference.
