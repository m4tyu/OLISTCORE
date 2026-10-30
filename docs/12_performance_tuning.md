# Performance optimization - October 30, 2026

Requirement revision v2.0 (October 30, 2026): [current acceptance and rationale](13_performance_requirements_revision.md) supersedes the former blocking <=200 ms limit. This report and its measurements remain the historical record of the optimization pass under the earlier target.

## Outcome

This pass reduces Overview and full-history seller SQL latency while preserving every baseline output row. The full-history seller <=200 ms requirement remains OPEN. It was not reached in the authoritative 100-pair run. No business records or credentials were changed, and no schema/index migration remains to apply.

## What changed and why

The Overview query previously materialized tens of thousands of selected orders and item lines, read those intermediates repeatedly, and sorted joined rows to count distinct monthly orders. The new query aggregates order counts separately from item amounts. GROUPING SETS computes total/month/status counts and total/month/category/state money groups from a smaller number of source passes. Only small aggregated results are materialized. Orders with no items still count as eligible orders; multi-item/multi-seller orders do not multiply marketplace order counts. Financial results remain exact NUMERIC sums converted to integer centavos by the API.

Seller analytics now deduplicates payment order IDs with DISTINCT ON(order_id) ORDER BY order_id. The existing payment primary key supplies ordered keys for streaming deduplication, avoiding the previous large payment hash aggregate. Multiple payment rows still count as one paid order. The four-table workload and monthly seller output scope are preserved, including canceled/unavailable exclusions and exact freight/GMV allocation.

Authenticated analytics transactions use ANALYTICS_WORK_MEM_MB, default 16, validated from 4 through 32. set_config(..., true) scopes the setting to the transaction; returning a pooled connection restores the previous value. Global work_mem stays 4MB. This is a per-sort/hash-operation setting, not a whole-query or process memory cap. PostgreSQL hash_mem_multiplier and concurrent/parallel operations can increase actual usage; account for pool concurrency when sizing a deployment. The legacy benchmark and reconciliation scripts explicitly use/report the same memory policy.

A covering index was trialed on order_items. It did not justify its storage/write overhead in the measured workload and was removed, along with its uncommitted migration record. Existing indexes and the five established migrations remain intact. That experiment changed only the trial index/catalog metadata; persistent marketplace rows were untouched.

## Beginner explanation / Tagalog

Dati, maraming intermediate rows ang paulit-ulit na binabasa at sini-sort. Kapag kulang ang working memory, nagsusulat ang query sa temporary files. Ngayon, hiwalay ang order counting at money aggregation, at mas kaunti ang intermediates. Ang 16MB ay pansamantalang allowance sa bawat sort/hash operation habang tumatakbo ang analytics transaction. Hindi nito binabago ang permanenteng memory configuration ng database.

Sa seller query, isang order lang ang binibilang kahit dalawa o higit pa ang payment rows. Pinapanatili natin iyon habang gumagamit ng ordered payment keys para mas magaan ang deduplication. Mas mabilis ang results sa paired test, at pareho pa rin ang lahat ng amounts at counts.

Ang p95 ay oras na hindi nilampasan ng 95% ng measured runs. Hindi ito average at hindi rin guarantee para sa lahat ng future requests.

## Authoritative SQL comparison

100 runs per variant, three warmups per variant, same live dataset and connection, alternating before/after execution order to reduce machine-load bias. Before uses the captured original SQL at 4MB; after uses the shipped SQL at 16MB. The measured improvement includes both the query change and transaction memory policy. These are warm-cache EXPLAIN ANALYZE SQL execution times, not full API latency.

| Workload | Paired SQL p95 before -> after |
|---|---|
| Overview (Jan-Aug 2018) | 388.827 ms -> 221.875 ms (42.94% lower) |
| Seller analytics (full history) | 369.777 ms -> 321.406 ms (13.08% lower) |

All 108 Overview output rows and all 16,243 full-history seller rows matched their original queries exactly. In the final recorded plans, Overview temporary writes fell from 1,995 blocks to zero, and seller temporary writes fell from 860 blocks to zero. At PostgreSQL's 8KB block size those before-plan writes are approximately 15.6MB and 6.7MB, respectively; these are per recorded execution, not totals across all runs.

Overview p95 also remains above 200ms in the paired run. The NFR-02 <=200ms acceptance criterion applies to the full-history four-table seller workload and remains unfulfilled. Earlier sequential runs and the supplementary 20-run reconciliation have different p95 values due to local load; use paired.json for the primary comparison rather than selecting a favorable run.

## Authenticated HTTP measurements

600 measured requests, plus warmups, to a temporary loopback FastAPI instance with a separate QA signing secret. Every measured request returned HTTP 200 and actual PostgreSQL provenance. Each endpoint had 100 requests at concurrency 1 and 100 at concurrency 4. Timings include request/response handling, authentication, pool access, all endpoint queries, serialization, response reading and client JSON decoding. They exclude dashboard proxy/browser rendering. These are post-change measurements; no before-HTTP speedup percentage is claimed.

| Endpoint and simultaneous requests | Measured result |
|---|---|
| overview, concurrency 1 | p95 564.9 ms; 100/100 HTTP 200 |
| overview, concurrency 4 | p95 1100.6 ms; 100/100 HTTP 200 |
| sellers, concurrency 1 | p95 215.4 ms; 100/100 HTTP 200 |
| sellers, concurrency 4 | p95 639.0 ms; 100/100 HTTP 200 |
| cohorts, concurrency 1 | p95 349.6 ms; 100/100 HTTP 200 |
| cohorts, concurrency 4 | p95 395.3 ms; 100/100 HTTP 200 |

The Overview response executes several queries and serializes seller data, so its full HTTP latency exceeds the single Overview aggregation statement. Four simultaneous requests increase resource competition; throughput and p95 must be assessed separately. These local results do not establish production capacity or a universal sub-second HTTP guarantee.

## Correctness and resource checks

- 77 Python unit/API/server tests passed; 31 JavaScript tests passed.
- Five opt-in real-PostgreSQL tests passed using session-only temporary tables, including split payments, multiple seller/item lines, missing paid sides, canceled orders, empty months, UTC boundaries and a transaction-local memory reset check.
- Independent Python calculations matched current PostgreSQL Overview KPIs, each observed monthly/category/state value, aggregate seller GMV and prior-period KPIs.
- Authenticated analytics retain role separation, repeatable-read read-only transactions, parameterized dates, no-store responses and five-second statement timeouts.
- The existing 20 disposable-database transaction/migration cases were not rerun because their implementation was unchanged. One pre-existing Starlette/httpx TestClient deprecation warning remains.

## Run and reproduce

Restart the API to load the updated SQL and transaction setting:

```powershell
.\venv\Scripts\python.exe scripts/serve.py
```

In the existing dashboard, connect with a valid analyst token and click Refresh actual data. The UI uses a small in-memory cache, so refresh is needed to issue a fresh request. No ingestion rerun or migration is required. Existing .env files can omit ANALYTICS_WORK_MEM_MB to use the default; do not replace your .env with the example file.

```powershell
node --test frontend/tests/*.test.mjs
.\venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:ANALYTICS_SQL_TESTS='1'
.\venv\Scripts\python.exe -m pytest tests/test_analytics_sql.py -q
.\venv\Scripts\python.exe scripts/benchmark_analytics_sql.py --paired --runs 100 --output output/performance/paired.json
.\venv\Scripts\python.exe scripts/verify_overview.py --runs 20
```

For trusted local HTTP testing against your configured API (the token is generated in memory and not printed/saved):

```powershell
.\venv\Scripts\python.exe scripts/benchmark_analytics_http.py --port 8000 --runs 100 --concurrency 1 4 --mint-local-token
```

Production callers should supply a legitimately issued analyst token through ANALYST_BENCHMARK_TOKEN. The local minting option is for this repository's development workflow only. The scripts restrict their destination to loopback and accept bounded concurrency. A failed status is reported and makes the HTTP benchmark exit unsuccessfully.

## Change manifest and evidence

queries/dashboard_overview.sql: grouped financial/count aggregation with the existing response contract. queries/seller_analytics.sql: streaming payment deduplication over the existing primary key. app/config.py, app/routers/analytics.py and .env.example: bounded transaction memory setting. scripts/benchmark.py, verify_overview.py and verify_analytics.py: consistent explicit benchmark context. scripts/benchmark_analytics_sql.py: captured-baseline equivalence and alternating comparisons. scripts/benchmark_analytics_http.py: authenticated HTTP latency/throughput/status measurement. tests/test_analytics.py and test_analytics_sql.py: setting bounds, reset behavior and full-history accounting regressions.

Evidence folder: docs/verification/2026-10-30/performance. paired.json is the primary SQL comparison with plans and raw timing arrays. before.json records the initial sequential baseline; the two *-before.sql files preserve the original queries for reproducibility. http.json records post-change HTTP results. reconciliation.json and summary.json record correctness and summarized measurements. No JWTs/passwords or raw buyer records are included. The PDF is for manual Linear attachment; nothing was posted to Linear.

Next work: further CPU/join profiling of the full-history seller workload, explicit freshness requirements before considering reporting rollups, and deployment-specific memory/concurrency sizing. The <=200ms seller target must be remeasured and met before it can be marked complete.
