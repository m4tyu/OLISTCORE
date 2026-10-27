# Maintenance and operations
Reviewed: October 24, 2026. Baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`. Procedures below describe existing tools. Scheduled operation, production credentials and host configuration are [TODO: verify].

## 1. Operational checks
| Area | Existing signal | Proposed owner action |
|---|---|---|
| API process | /health | Confirm process response |
| Database access | /ready | Investigate 503, credentials, pool or server |
| Ingestion | summary.json status and counts | Investigate database_failed or unexpected rejection changes |
| Quarantine | JSONL reason/severity/run_id | Review data policy; never rewrite amounts just to pass |
| Migration history | schema_migrations checksums | Never edit an already applied SQL file |
| Query performance | Benchmark JSON plans/samples | Compare same workload/environment |
| Backups | Completed .dump and SHA256 sidecar | Verify freshness, validation and recoverability |
| Windows task | Task status and LastTaskResult | Investigate failure or missed schedules |

No monitoring dashboard or alert delivery service appears in code. Actual operational ownership/frequency is [TODO: verify].

## 2. Backup
Prerequisites: PostgreSQL 16 client tools on PATH; PowerShell 7; sufficient database permissions/storage. Configure a protected PostgreSQL service/pgpass entry for the scheduling account if using the default service=olist_backup. That host configuration is [TODO: verify].

For a manual local backup, enter a connection string instead of depending on that service:
```powershell
Get-Command pg_dump,pg_restore,psql,pwsh
$env:BACKUP_DATABASE_URL = Read-Host 'Backup PostgreSQL connection string'
pwsh -NoProfile -File scripts/backup.ps1
Get-ChildItem backups/olistcore-*.dump* | Sort-Object LastWriteTime -Descending | Select-Object -First 2 Name,Length
```

Expected: tool paths; a completed .dump archive and .dump.sha256 file. The script writes .partial first, checks pg_restore --list, renames, hashes and retains seven days by default. Manual execution was not rerun here.

SHA-256 is a cryptographic checksum for detecting byte changes. A valid archive listing/checksum does not prove that the database is logically correct or fully recoverable.

## 3. Restore drill
Use a NEW EMPTY disposable database. Cluster LOGIN roles/passwords are not included in logical dumps. Provision required group roles first when moving to another cluster; see migrations and scripts/grants.sql.

```powershell
$env:RESTORE_DATABASE_URL = Read-Host 'NEW EMPTY restore-target PostgreSQL connection string'
$restoreArchive = Read-Host 'Absolute path to a validated .dump archive'
pwsh -NoProfile -File scripts/restore.ps1 -Archive $restoreArchive
psql --dbname=$env:RESTORE_DATABASE_URL -v ON_ERROR_STOP=1 -f scripts/grants.sql
psql --dbname=$env:RESTORE_DATABASE_URL -v ON_ERROR_STOP=1 -c "SELECT count(*) AS migration_count FROM schema_migrations;"
psql --dbname=$env:RESTORE_DATABASE_URL -v ON_ERROR_STOP=1 -c "WITH i AS (SELECT order_id,sum(price+freight_value) total FROM order_items GROUP BY order_id),p AS (SELECT order_id,sum(payment_value) total FROM order_payments GROUP BY order_id) SELECT count(*) AS bad_orders FROM orders o LEFT JOIN i USING(order_id) LEFT JOIN p USING(order_id) WHERE i.total IS NULL OR p.total IS NULL OR i.total<>p.total;"
```

Expected: “Restore complete in ... seconds”; grants apply; migration_count 5 on this baseline; bad_orders 0 for the validated historical dataset. The restore script checks public-schema table emptiness, verifies a sidecar when present, and uses one transaction with --exit-on-error, --no-owner and --no-privileges. It does not check for every possible non-table object.

Before any cutover compare all nine table counts against the source, inspect constraints/audit, configure a local API instance for the restored database, and verify /ready and representative operations. Measure the entire recovery process, including provisioning and cutover. These environment-specific checks are [TODO: verify]; the 12.534-second historical drill excludes a new-host build and service cutover.

## 4. Optional Windows schedule
Run only after manual backup/restore validation and after pg_service/pgpass works under the intended scheduling account:
```powershell
pwsh -NoProfile -File scripts/register_backup_task.ps1
Get-ScheduledTask -TaskName OlistCore-Backup | Select-Object TaskName,State
Get-ScheduledTaskInfo -TaskName OlistCore-Backup | Select-Object LastRunTime,LastTaskResult,NextRunTime
```

Expected: registered task, a next-run time, and LastTaskResult 0 after a successful execution. The script configures a 30-minute repetition interval. LastTaskResult before the first run is not success evidence.

This review did not register the task. The 30-minute setting provides potential margin toward a one-hour RPO; sleeping hosts, failed runs and unverified archives can invalidate it. Off-machine encryption/storage, alerts and restore drills are deployment work [TODO: verify].

## 5. Benchmark
Use the migrated, loaded demonstration database; benchmarks execute real SQL repeatedly.

```powershell
$env:BENCHMARK_DATABASE_URL = Read-Host 'Benchmark PostgreSQL connection string'
$benchmarkSource = Read-Host 'Existing users.user_unique_id'
& .\venv\Scripts\python.exe scripts/benchmark.py --source-id $benchmarkSource --runs 100 --output output/benchmarks/current.json
Test-Path output/benchmarks/current.json
```

Expected: JSON summaries with runs, p95_ms, min_ms and max_ms for profile and seller analytics; True. Validate that the buyer exists so a missing-buyer plan does not masquerade as a representative profile workload. Record CPU, memory, server settings, counts, cache and concurrent activity beside the report. The script records only part of this context.

## 6. Change, deployment and rollback guide
This is a proposed workflow around existing tools, not a completed release history.

| Step | Required artifact / result |
|---|---|
| Plan | Requirement, scope and acceptance condition |
| Design | Schema/API/data-policy impact and permission review |
| Execute | Code plus focused tests |
| Verify | Test outputs; plan/recovery evidence if affected |
| Prepare release | Verified backup; compatible API callers; secrets/roles ready |
| Deploy | New forward migration; checksum verification |
| Smoke check | /ready; authorized representative operation |
| Maintain | Dated changelog, updated DBML/runbook, evidence review |

Rollback application code only against a compatible schema. For incompatible changes restore a verified backup into a separate database and plan cutover. No automated down-migration or cutover script is supplied. Do not drop audit/financial history as a shortcut.

## 7. Risk and gap register
| Risk / gap | Evidence | Next verification |
|---|---|---|
| Source timezone correctness | Configurable Sao_Paulo default | Confirm dataset policy |
| Analytical target unmet | P95 367.715 ms | Profile query plans under agreed workload |
| FR-03 scope mismatch | Margin/transit aggregates absent | Decide whether to narrow requirement or implement later |
| Snapshot corrections | Existing records skipped | Define reviewed correction process |
| Identity issuance/rotation | Local JWT helper only | Define trusted issuer and key management |
| Backup scheduling/offsite | Scripts supplied | Verify actual task account, freshness, copies and drills |
| Credential hygiene | A sample-looking credential block exists in README | [TODO: verify] whether active; remove exposure and rotate affected credentials separately; values deliberately omitted here |
| HTTP test environment | Socket-pair creation stalled in sandbox | Repeat full suite in normal dev terminal |
| Deprecated test client | One upstream warning | Verify supported dependency/test-client change separately |
| Contribution ownership | Runtime code has no AI integration | Confirm human/AI contribution disclosure |

Resolving these gaps may require implementation work. They are not represented as existing features.
