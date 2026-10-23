# OlistCore technical specification

Updated 2026-10-23. Canonical implementation: migrations/001-005. Supersedes the archived pre-review specification.

## Topology and responsibilities

Raw CSV -> Python validation/identity/reconciliation -> durable quarantine + one PostgreSQL load transaction. FastAPI -> signed buyer authentication -> validated request -> pooled PostgreSQL transaction -> stored procedure. Analysts execute read-only queries through olist_analyst_role. Migration owners deploy checksummed forward SQL. Local PostgreSQL binds to localhost; production network/TLS policy is deployment-specific.

## Model and normalization

users has generated UUID user_id and unique source user_unique_id. orders retains original UUID customer_token and references users. sellers/products are independent master entities. order_items is identified by (order_id,order_item_id); order_payments by (order_id,payment_sequential). Their sequence counters are independent of installment counts.

Product and seller attributes depend transitively on non-key product_id/seller_id in a flattened line relation; those identifiers are not subsets of the line's composite key, so they are not partial-key dependencies. Separating masters removes these transitive dependencies. A composite primary-key index orders index entries, not physical heap rows. See schema.dbml for columns, references and index names.

Money columns are NUMERIC(10,2); Python uses Decimal. SMALLINT sequence/installment range is 1-32767. TIMESTAMPTZ represents instants; input timezone interpretation is an explicit ingestion policy. Nullable product attributes preserve unknowns. Enumerated status CHECKs validate values; cancellation procedure logic validates permitted transitions. No general fulfillment-transition API is supplied.

## Transaction contracts

sp_place_order inputs: UUID user, UUID original customer token, TIMESTAMPTZ estimate, JSONB items, JSONB payments; outputs: UUID order, NUMERIC total, VARCHAR status. Empty/invalid structures, missing fields, invalid numeric bounds/precision and unknown references reject the transaction. Exact item-plus-freight allocation must equal payments. Successful checkout writes the header, lines, payments and pending liabilities atomically. The COMMITTED output describes successful procedure execution; final durability occurs when the outer connection context commits.

sp_cancel_order(UUID,TEXT,UUID) locks the order row, checks optional actor ownership and reason, enforces allowed states, changes status, creates an audit event and voids only pending liabilities. The privileged one-argument wrapper remains for legacy SQL callers. SQLSTATE 22023 denotes policy/argument rejections; P0002 denotes missing order. Repeated cancellation is rejected, not silently successful.

order_status_events records old/new status, clock timestamp, reason, buyer actor when known, and database session actor. Historical baseline events do not reconstruct unknown transitions. order_liabilities is a pending-obligation demonstration, not a settlement/refund/chargeback ledger. Cancellation leaves order_payments intact. Order deletion is guarded and child/order references use RESTRICT.

## Security

JWT HS256 with fixed algorithm, issuer/audience/expiry requirements binds HTTP calls to a buyer UUID. API checkout checks subject identity; profile SQL and cancellation enforce ownership. Tokens are issued externally in production; the local helper is for demonstrations. Request models reject extra fields, duplicate sequences, unsupported methods, naive datetimes and out-of-range money; arrays and request bytes are bounded. Unexpected DB messages stay off HTTP responses.

olist_app_role can read core data and execute approved SECURITY DEFINER procedures with a fixed search_path; it cannot directly mutate allocations. olist_ingest_role inserts accepted historical data and reads references; olist_analyst_role reads only. Group roles are NOLOGIN. Provision separate LOGIN memberships/passwords outside source control. Migration owners remain privileged; role policies do not constrain superusers. Quarantine reports contain raw data and require local access controls.

## Query and performance contracts

queries/customer_profile.sql retrieves one source buyer's orders/statuses and lifetime allocated spend without multiplying split payments. The authenticated profile route additionally constrains user_id in that same query. queries/seller_analytics.sql joins orders, per-order/seller items, sellers and preaggregated payments; GMV excludes freight and canceled/unavailable orders, and groups by UTC purchase month. Allocated freight is not claimed to be net freight margin.

Indexes include master/child primary keys, source identity uniqueness, FK lookup indexes and orders(user_id,purchase_timestamp DESC,order_id). Benchmark repeated EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) results before changing/removing indexes. No assumption that every analytical workload benefits from an index, or that a single plan establishes P95, is valid.

## Operations and acceptance boundary

See 05_python_ingestion.md for rejected/normalized data policy and 06_operations_runbook.md for fresh/legacy migrations, configuration, readiness, backups and recovery. READ COMMITTED/MVCC and row locking support concurrency; zero lock waits or deadlocks are not guaranteed. Logical snapshots and restore tools are supplied; WAL/PITR, off-site copies and unattended deployment require operational setup. Dated test outcomes and local measurements belong in the changelog, not unsupported architectural claims.
