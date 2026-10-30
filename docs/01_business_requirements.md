# Business Requirements Document (BRD)
**Project Name:** OlistCore  
**System Domain:** Multi-Vendor E-Commerce Relational Engine  
**Target Engine:** PostgreSQL 16+  
**Status:** Approved Phase 1 functional baseline; local performance acceptance v2.0 approved by the project owner on October 30, 2026.

Current performance policy: [revision decision and acceptance protocol](13_performance_requirements_revision.md) and [machine-readable policy](performance_policy.json). Earlier dated reports retain the thresholds used when they were written.

---

## 1. Executive Summary & Problem Background
The current retail platform infrastructure processes over 100,000 multi-vendor commercial orders recorded across flat CSV files. The legacy setup exhibits three critical operational deficiencies:
* **Reporting Latency & Lockup:** Unindexed marketplace reporting motivates the performance targets below; no measured >8-second baseline is asserted.
* **Data Inconsistency & Orphan Risk:** No foreign key enforcement exists between customer orders, multiple line items, and varied split-payment records.
* **Identifier Duplication:** Customers are duplicated per transaction due to per-order tokenization (`customer_id` vs canonical `customer_unique_id`), preventing unified customer lifetime value calculations.

**Business Objective:** Architect a normalized, high-integrity relational engine (OLTP) that eliminates data anomalies and provides correct, responsive analytical reporting for a local portfolio dashboard: SQL p95 <=400 ms, direct authenticated API p95 <=1,000 ms at concurrency 1 and <=1,500 ms at concurrency 4 under the reference protocol below.

---

## 2. Functional Requirements (FR)
The relational engine must strictly fulfill the following transactional and business operations:

* **FR-01 (Atomic Multi-Item Order Processing):** Commit order headers and multi-vendor line items within an atomic boundary (`BEGIN ... COMMIT`). A single failure rolls back the entire order.
* **FR-02 (Split-Payment & Installment Support):** Support 1-to-N payment records (e.g., credit card installment + voucher) per order. Total allocated payments must match total item price plus freight charges.
* **FR-03 (Seller GMV & Lifecycle Aggregation):** Deliver performant aggregations for Gross Merchandise Value (GMV), net freight margins, and order fulfillment transit times per seller without locking operational tables.
* **FR-04 (Canonical Customer Identity Resolution):** Decouple per-transaction order tokens into a unified user entity, enabling single-query lookups for complete purchase histories.
* **FR-05 (Order Cancellation & State Transition Auditing):** Manage state transitions from `created` to `canceled`, voiding payment liabilities while preserving historical transactional ledgers (no hard physical deletes).

---

## 3. Non-Functional Requirements and Acceptance Targets

These are project-specific engineering targets. Performance v2.0 applies to the named local reference workloads, not every possible query or a production service-level agreement. Durability, integrity, and recovery requirements retain their existing scope.

* **NFR-01 (OLTP Point-Lookup SLA):** Single-row index lookups (order status or customer profile) must resolve in **$\le$ 10ms** at $P_{95}$.
* **NFR-02 (Local Analytical SQL Performance, v2.0):** Overview aggregation for inclusive UTC purchase dates January 1-August 31, 2018, and full-history four-table seller analytics (`orders`, `order_items`, `order_payments`, `sellers`) must each achieve **p95 <=400 ms** SQL execution time on the loaded local reference dataset. Use at least 100 measured executions after three warmups, with one query in flight and the documented 16MB analytics work_mem policy. EXPLAIN ANALYZE Execution Time defines the timing boundary. The former <=200 ms limit is retained as a non-blocking stretch goal; it was not achieved in the historical evidence.
* **NFR-03 (Financial Precision):** Zero floating-point rounding drift by mandating `NUMERIC(10, 2)` across all monetary columns (`price`, `freight_value`, `payment_value`).
* **NFR-04 (Referential Integrity):** Zero tolerance for orphaned records via strict foreign key constraints (`ON DELETE RESTRICT` for order/financial references; order headers retained and cancellation used instead of deletion).
* **NFR-05 (ACID Concurrency):** Multi-statement transactions execute under `READ COMMITTED` isolation via PostgreSQL's native MVCC.
* **NFR-06 (Disaster Recovery Targets):** Recovery Point Objective (RPO) $\le$ 1 hour; Recovery Time Objective (RTO) $\le$ 10 minutes via automated logical dump scripts.

* **NFR-07 (Local Analytics HTTP Performance, v2.0):** Each of `/api/v1/analytics/overview`, `/sellers`, and `/cohorts` for `start=2018-01-01&end=2018-08-31` must achieve **p95 <=1,000 ms at concurrency 1** and **p95 <=1,500 ms at concurrency 4**. Measure at least 100 requests per endpoint per concurrency level after three warmups. At concurrency 4 this means 100 total requests served by four workers. Valid analyst-authenticated benchmark requests must all return HTTP 200 and actual PostgreSQL provenance. Include complete response reading and client JSON decoding; exclude dashboard proxy/browser rendering. Correctness reconciliation and authorization/error-handling checks remain mandatory.

### Performance acceptance protocol and limits

Use [performance policy v2.0](performance_policy.json) and the [revision decision](13_performance_requirements_revision.md) as the detailed protocol. P95 is the nearest-rank 95th percentile of all measured runs; compare unrounded values to inclusive limits. A favorable average, a subset of successful requests, a changed business result or a stale substitute does not establish acceptance. Record row counts, query/version, database settings, cache, concurrency and failures; include hardware inventory in future runs. Data growth, SQL/runtime changes, deployment changes or a material change in concurrent workload require revalidation.

The saved October 30, 2026 paired SQL and authenticated HTTP evidence passes all eight NFR-02/NFR-07 local reference checks under v2.0. This is a reassessment of existing measurements, not a fresh benchmark or acceptance of all functional/operational requirements. Detailed original hardware inventory is incomplete, so no hardware-normalized comparison or production guarantee is claimed. NFR-01 remains <=10 ms and was not remeasured in this revision; NFR-03 through NFR-06 are unchanged.

---

## 4. Scope & Boundaries

### In-Scope
* Normalizing 6 core entities into Third Normal Form (3NF): `customers`, `orders`, `order_items`, `order_payments`, `products`, `sellers`.
* Automated data ingestion pipeline handling validation, cleaning, and type casting.
* Composite B-Tree indexing and performance validation via `EXPLAIN (ANALYZE, BUFFERS)`.
* Role-Based Access Control (RBAC: application write vs analyst read-only).
* Disaster recovery backup runbook (`pg_dump` / `pg_restore`).

### Out-of-Scope
* Graphical front-end or mobile client applications.
* Ingestion of raw GPS geolocation datasets (`olist_geolocation_dataset.csv`, ~1M rows).
* Live third-party payment gateway integration (mocked via historical dataset).
* Full-text search engine integration for free-text product reviews.

## Implementation decisions (2026-10-23)

Generated internal UUIDs preserve source identity in user_unique_id. Python ingestion is canonical; legacy staging SQL is archived. Historical unbalanced/incomplete orders are quarantined, not rewritten. Cancellation records reason/actor/time and voids pending demonstration liabilities while retaining financial allocations. Refunds, chargebacks, inventory, commissions and account balances remain undefined/out of scope. SLAs and RPO/RTO remain acceptance targets; see the dated changelog for actual evidence.
