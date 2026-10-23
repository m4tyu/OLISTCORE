# Business Requirements Document (BRD)
**Project Name:** OlistCore  
**System Domain:** Multi-Vendor E-Commerce Relational Engine  
**Target Engine:** PostgreSQL 16+  
**Status:** Approved (Phase 1 Baseline)

---

## 1. Executive Summary & Problem Background
The current retail platform infrastructure processes over 100,000 multi-vendor commercial orders recorded across flat CSV files. The legacy setup exhibits three critical operational deficiencies:
* **Reporting Latency & Lockup:** Unindexed marketplace reporting motivates the performance targets below; no measured >8-second baseline is asserted.
* **Data Inconsistency & Orphan Risk:** No foreign key enforcement exists between customer orders, multiple line items, and varied split-payment records.
* **Identifier Duplication:** Customers are duplicated per transaction due to per-order tokenization (`customer_id` vs canonical `customer_unique_id`), preventing unified customer lifetime value calculations.

**Business Objective:** Architect a normalized, high-integrity relational engine (OLTP) that eliminates data anomalies and establishes sub-second reporting performance SLAs for analytical queries.

---

## 2. Functional Requirements (FR)
The relational engine must strictly fulfill the following transactional and business operations:

* **FR-01 (Atomic Multi-Item Order Processing):** Commit order headers and multi-vendor line items within an atomic boundary (`BEGIN ... COMMIT`). A single failure rolls back the entire order.
* **FR-02 (Split-Payment & Installment Support):** Support 1-to-N payment records (e.g., credit card installment + voucher) per order. Total allocated payments must match total item price plus freight charges.
* **FR-03 (Seller GMV & Lifecycle Aggregation):** Deliver performant aggregations for Gross Merchandise Value (GMV), net freight margins, and order fulfillment transit times per seller without locking operational tables.
* **FR-04 (Canonical Customer Identity Resolution):** Decouple per-transaction order tokens into a unified user entity, enabling single-query lookups for complete purchase histories.
* **FR-05 (Order Cancellation & State Transition Auditing):** Manage state transitions from `created` to `canceled`, voiding payment liabilities while preserving historical transactional ledgers (no hard physical deletes).

---

## 3. Non-Functional Requirements (NFR & SLAs)
Technical performance, data durability, and integrity benchmarks:

* **NFR-01 (OLTP Point-Lookup SLA):** Single-row index lookups (order status or customer profile) must resolve in **$\le$ 10ms** at $P_{95}$.
* **NFR-02 (Analytical Reporting SLA):** 4-way joins across 100k+ rows (`orders`, `order_items`, `order_payments`, `sellers`) must execute in **$\le$ 200ms** after index tuning.
* **NFR-03 (Financial Precision):** Zero floating-point rounding drift by mandating `NUMERIC(10, 2)` across all monetary columns (`price`, `freight_value`, `payment_value`).
* **NFR-04 (Referential Integrity):** Zero tolerance for orphaned records via strict foreign key constraints (`ON DELETE RESTRICT` for order/financial references; order headers retained and cancellation used instead of deletion).
* **NFR-05 (ACID Concurrency):** Multi-statement transactions execute under `READ COMMITTED` isolation via PostgreSQL's native MVCC.
* **NFR-06 (Disaster Recovery Targets):** Recovery Point Objective (RPO) $\le$ 1 hour; Recovery Time Objective (RTO) $\le$ 10 minutes via automated logical dump scripts.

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
