# Execution and verification
Reviewed: October 24, 2026. Baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`.

## 1. Existing execution path
1. Prepare all six input files as strings.
2. Parse and normalize identity, geography, dates and money.
3. Reject invalid records and propagate whole-order quarantine.
4. Write quarantine JSONL and summary JSON before attempting loading.
5. Load accepted records in a single transaction.
6. Persist loaded counts or database_failed status.
7. Verify database/API contracts and measure representative queries.

JSON Lines (JSONL) stores one JSON object per line. A run UUID groups quarantine events and summary. Event counts are not unique-record counts.

## 2. Test coverage
| Layer | Source | What it checks |
|---|---|---|
| Transformation | tests/test_cleaner.py | Identity, exact money, geography, invalid references/dates, complete quarantine, audit survival |
| HTTP/model unit tests | tests/test_api.py | JWT rejection/ownership, payload limits, procedure arguments, error redaction, authorized profile query, pool cleanup |
| Real PostgreSQL integration | tests/test_postgres.py | Migrations, atomicity, split allocations, cancellation states, audit, privileges, idempotent imports, actual HTTP/database flow, locking |
| Legacy SQL verification | tests/verify_transactions.sql | Additional transaction examples; not standalone concurrency proof |
| Continuous Integration (CI) | .github/workflows/tests.yml | PostgreSQL 16 service, Python 3.12, pip check, pytest and JUnit upload |

CI runs automated checks on changes. The workflow is configured for push and pull_request. No successful remote run is asserted.

## 3. Historical evidence: October 23, 2026
These values come from stored artifacts, not a new full load in this documentation session.

| Entity | Source rows | Accepted target rows |
|---|---:|---:|
| customers → users | 99,441 | 96,096 canonical users |
| sellers | 3,095 | 3,095 |
| products | 32,951 | 32,951 |
| orders | 99,441 | 98,067 |
| order items | 112,650 | 111,129 |
| order payments | 103,886 | 102,429 |

The order acceptance rate is approximately 98.62% (98,067 / 99,441); 1,374 orders were excluded. Customer-to-user reduction represents identity consolidation, not rejection rate. Accepted masters may have no surviving orders.

| Measurement | Recorded result | Boundary |
|---|---:|---|
| Full insertion | 110.424 s | Historical local load |
| Immediate rerun | Zero inserted rows in all six tables | Insert-only behavior |
| Normalization events | 1,844 | Events, not distinct rows |
| Rejection events | 4,352 | Includes parent/child propagation |
| Test suite | 54 passed; 0 failures/errors/skips | Stored tests.xml |
| Profile execution P95 | 0.632 ms, 100 samples | EXPLAIN ANALYZE database timing |
| Seller query before/after P95 | 545.986 / 367.715 ms | Already-indexed schema; 100 samples each |
| Create + restore + verify | 12.534 s | Local logical drill; existing cluster roles |
| Restored financial mismatches | 0 | Artifact reports all nine table counts matched |

EXPLAIN ANALYZE executes SQL and reports its actual plan/timing. BUFFERS adds buffer-access statistics. Query timings exclude HTTP/network latency. The analytics change reduced recorded P95 by approximately 32.65%; it still misses the 200 ms target.

Historical environment: Windows 11, Intel Family 6 Model 154 CPU identifier, PostgreSQL 16.15, work_mem 4 MB; repeated local cache conditions. No deliberate cold-cache reset. Some measurement series could overlap an ingestion rerun or separate recovery drill. No unindexed >3000 ms baseline was established.

## 4. Reproducible evidence inventory
| File under docs/verification/2026-10-23 | Supports |
|---|---|
| full_ingestion.json | Source/accepted/inserted counts, reasons, elapsed time |
| full_rerun.json | Zero-insert rerun |
| benchmarks.json | Profile/query plans and samples |
| analytics_comparison.json | Before/after analytics samples and environment |
| recovery.json | Timings, archive checksum, counts, financial verification |
| tests.xml | JUnit per-test results; 54 total |

## 5. Current review verification
- Dependency check: `python -m pip check` returned “No broken requirements found.”
- Targeted current run: **24 passed, 1 deprecation warning**. Includes all cleaner tests plus request numeric bounds and duplicate sequences. Artifact: `output/documentation-unit-tests-2026-10-24.xml`.
- Full suite could not finish in this sandbox: HTTP TestClient stalled while Python created its local socket pair. It was stopped. This is an environment limitation, not a verified application failure; cause outside the captured stack is [TODO: verify].
- The initial targeted attempt hit an unwritable sandbox temporary directory. Rerunning with a unique workspace `--basetemp` succeeded.
- Current database integration, full-dataset loading, API startup and recovery were not rerun. Historical results remain explicitly dated.

A skipped integration test is not passing database evidence. Use a new empty disposable database for integration; the fixtures can create roles and write/commit data. See page 05 for commands.

## 6. Acceptance and unresolved work
| Area | Decision |
|---|---|
| Correctness mechanisms | Present and covered by historical tests |
| Profile ≤10 ms | Positive local database evidence; loaded service acceptance [TODO: verify] |
| Seller analytics ≤200 ms | Not accepted; historical P95 367.715 ms |
| FR-03 net freight margin / transit aggregation | Not implemented |
| Production RPO ≤1 h | [TODO: verify]; optional task script does not prove execution |
| Production RTO ≤10 min | [TODO: verify]; local drill excludes new-host/cutover time |
| Remote CI | [TODO: verify] |

## 7. Proposed execution checklist for each change
1. Link the requirement, files, and acceptance condition.
2. Change code and review affected constraints/permissions.
3. Run relevant unit and database tests.
4. Preserve dated results and environment details.
5. Review changed query plans or recovery steps when relevant.
6. Update setup, schema reference, and source-based claims.
7. Mark delivery complete only when evidence supports it.
