# Performance requirements v2.0 - October 30, 2026

## Decision and approval

The project owner explicitly approved revising the performance requirements to reasonable portfolio-specific targets. This changes acceptance policy and documentation, not the application, database, query results or historical measurements. Effective date: October 30, 2026. Current authority: docs/01_business_requirements.md and docs/performance_policy.json.

## Rationale

OLISTCORE is a local portfolio demonstration of correct data ingestion, modeling, secured access and interactive analytics. The current reference dataset contains approximately 98,000 loaded orders and over 100,000 item/payment records. A reporting query aggregates substantial portions of that data, while a point lookup accesses a narrow identity/history path. They need separate budgets.

A 400 ms p95 analytical SQL budget is a practical engineering allowance for this local interactive reporting workload. The complete API has additional authentication, pool access, other queries, serialization and response handling, so it receives its own one-second serial and 1.5-second four-request concurrency budgets. These are explicit product decisions, not an industry standard or proof of production capacity. They allow a useful local dashboard while retaining measurable limits, correctness and reproducible evidence.

The targets are chosen for the local demo's human-driven use and tested concurrency of one/four in-flight requests. They must be revalidated for new hardware, larger datasets, different queries or higher concurrency. This revision is not intended to declare arbitrary future workloads acceptable.

## Approved targets

| Requirement / scope | Current acceptance budget |
|---|---|
| NFR-01 point/profile SQL lookup | p95 <=10 ms, unchanged; not reassessed here |
| NFR-02 Overview SQL, Jan-Aug 2018 | p95 <=400 ms |
| NFR-02 full-history four-table seller SQL | p95 <=400 ms |
| NFR-07 each named analytics API, concurrency 1 | p95 <=1,000 ms |
| NFR-07 each named analytics API, concurrency 4 | p95 <=1,500 ms |
| Optional analytical SQL stretch goal | p95 <=200 ms; non-blocking |

The old blocking <=200 ms seller target was not achieved. It is superseded for local acceptance, not retroactively marked achieved. Earlier changelogs, raw timing files, summaries and PDFs remain dated historical evidence. NFR-03 financial precision, NFR-04 integrity, NFR-05 transactions and NFR-06 recovery targets are unchanged. This decision does not close outstanding functional scope or operational readiness.

## Reference protocol

- Local Docker PostgreSQL 16 with the loaded OLISTCORE data. Preserve row counts and state the exact SQL/version, database settings, cache state and concurrent workload. Existing SQL/HTTP evidence from October 30 is accepted as the reference dataset for this revision. Detailed hardware inventory was not fully captured in those reports; do not claim a hardware-normalized comparison. Capture hardware details in future verification.
- SQL workloads: queries/dashboard_overview.sql for inclusive UTC dates 2018-01-01 through 2018-08-31; queries/seller_analytics.sql across all loaded history with its existing payment/status semantics. SQL has one statement in flight, warm cache and 16MB transaction/session working memory as recorded. Hash memory multipliers remain part of the resource context.
- API workloads: GET /api/v1/analytics/overview, /sellers and /cohorts with start=2018-01-01 and end=2018-08-31, valid analyst authorization, actual database queries and full response consumption. Measure direct loopback FastAPI, including client JSON decoding. Browser rendering and the dashboard proxy are outside this budget and must be measured separately if later required.
- At least three warmups followed by 100 measured runs per SQL workload and per endpoint/concurrency level. Four-worker HTTP tests submit 100 total requests per endpoint, not 100 per worker. Use nearest-rank p95: sorted timings at index ceil(0.95*N)-1, comparing unrounded values to inclusive limits.
- All valid authenticated benchmark requests must return HTTP 200 with actual PostgreSQL provenance. Count/report every measured failure. Expected 401/403/422 security and invalid-input tests are separate correctness tests, not valid performance requests.
- Preserve exact business-result equivalence, allocation totals, buyer identity semantics, authorization and financial precision. Latency does not override correctness. The benchmark measures live responses; cached/stale substitutes cannot establish these API/query budgets.

## Reassessment of existing evidence

No new performance runs were executed for this requirements-only change. The existing paired 100-run SQL series and 100-request endpoint/concurrency series were reassessed using the new limits. All eight scoped local checks pass:

| Recorded workload | Saved p95 / v2.0 limit |
|---|---|
| overview | 221.875 ms / <=400 ms - PASS |
| seller | 321.406 ms / <=400 ms - PASS |
| overview_1 | 564.922 ms / <=1000 ms - PASS |
| overview_4 | 1100.565 ms / <=1500 ms - PASS |
| sellers_1 | 215.415 ms / <=1000 ms - PASS |
| sellers_4 | 638.990 ms / <=1500 ms - PASS |
| cohorts_1 | 349.603 ms / <=1000 ms - PASS |
| cohorts_4 | 395.335 ms / <=1500 ms - PASS |

Evidence: docs/verification/2026-10-30/performance/paired.json and http.json. The separate performance-requirements-v2.json records this policy reassessment; original benchmark JSON files are unchanged. SQL p95 values were also recomputed from the saved raw timing arrays. Every API series records 100/100 HTTP 200 responses. The earlier independent reconciliation and regression results remain historical evidence; tests were not rerun for this documentation-only revision.

Acceptance here means NFR-02/NFR-07 for the defined local reference workload. It does not imply all project requirements are accepted, production traffic is covered, or the original 200 ms goal was reached.

## Reproduce and maintain

Run from the existing configured project environment, with PostgreSQL available:

```powershell
.\venv\Scripts\python.exe scripts/benchmark_analytics_sql.py --paired --runs 100 --work-mem-mb 16 --output output/performance/paired.json
.\venv\Scripts\python.exe scripts/verify_overview.py --runs 20
```

The first command supplies the 100-run SQL acceptance series and exact old/new result equivalence; the second provides supplementary independent reconciliation, not a replacement for the 100-run acceptance sample.

Start the current API in another terminal, then benchmark valid local analyst requests:

```powershell
.\venv\Scripts\python.exe scripts/serve.py
```

```powershell
.\venv\Scripts\python.exe scripts/benchmark_analytics_http.py --port 8000 --runs 100 --concurrency 1 4 --mint-local-token
```

The token-mint option is for trusted local development. Use an appropriately issued token via ANALYST_BENCHMARK_TOKEN for other authorized workflows. Preserve the resulting reports, compare each unrounded p95 to its scoped limit, and verify request success/correctness before declaring acceptance. Re-run when data/query/runtime/hardware or supported concurrency changes materially.

## Tagalog explanation

Hindi natin binago ang benchmark numbers para magmukhang mabilis ang system. Ang binago natin ay ang nakasulat na target, dahil local analytics portfolio ang kasalukuyang gamit. Pasado ang saved measurements sa bagong scoped criteria, pero hindi natin sinasabing naabot ang lumang 200 ms goal o production-ready na ang buong project.

SQL execution at buong API response ay magkaibang sukatan. Puwedeng 222 ms ang isang Overview aggregation pero mas matagal ang buong request dahil may iba pang queries at response processing. Kaya hiwalay na ngayon ang requirements, test conditions at acceptance evidence.

## Files and handoff

Updated business requirements, README and operations runbook point to this policy. A versioned machine-readable policy and separate reassessment record preserve the decision. The earlier optimization report has a supersession notice; older reports and exported Linear snapshots retain their historical content. The PDF is prepared for manual Linear attachment. No Linear issues/documents were modified and no application/database changes were made.
