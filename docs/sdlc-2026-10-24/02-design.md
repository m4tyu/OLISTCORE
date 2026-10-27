# Architecture and design

Reviewed: October 24, 2026 (Asia/Manila). Code baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`. This is a retrospective description of existing code, plus an explicitly proposed workflow for future changes. It does not prove that every SDLC phase occurred before implementation.

## 1. Components and data flow

| Component | Input → output | Responsibility |
| -- | -- | -- |
| `olist_cleaner.py` | Six CSVs → prepared records + quarantine | Parse, normalize, resolve identity, validate/reconcile |
| SQLAlchemy loader | Accepted records → six core tables | One transaction; advisory import lock; insert-only conflicts |
| FastAPI | HTTP → validated requests → procedures/query | Authentication, ownership, request bounds |
| psycopg connection pool | Application operations → PostgreSQL transactions | Reuse connections; commit/rollback at context exit |
| PostgreSQL | Constraints/procedures/triggers → durable records | Referential integrity, checkout, cancellation, audit |
| Analyst SQL | Validated records → profiles/monthly seller aggregates | Avoid join multiplication |
| Operations scripts | Database → logical archive → empty restore target | Backup validation, checksum, restoration |

A transaction commits all included changes together or rolls them back. An advisory lock is an application-chosen PostgreSQL coordination lock. The loader lock serializes imports; it does not serialize ordinary checkout.

```mermaid
flowchart LR
  CSV[Six raw CSV files] --> P[Python prepare and validate]
  P --> Q[Quarantine JSONL and summary JSON]
  P --> T[Accepted rows: one load transaction]
  T --> DB[(PostgreSQL)]
  C[HTTP client] --> A[JWT and request validation]
  A --> API[FastAPI and connection pool]
  API --> DB
  DB --> R[Profile and seller analytics SQL]
  DB --> B[Logical backup archive]
  B --> E[New empty restore database]
```

Mermaid is a text diagram notation. If this block does not render in Linear, use the Miro recreation guide in page 07.

## 2. Identity and money

A Universally Unique Identifier (UUID) identifies internal buyers and source orders/entities. Source `customer_id` becomes `orders.customer_token`; it is not a JWT credential. Source `customer_unique_id` becomes `users.user_unique_id`. Ingestion generates internal buyer UUIDs, then reuses persisted UUIDs by source identity on reruns. UUID values from separate fresh preparations are not deterministic.

Decimal represents base-10 amounts without binary floating-point drift. NUMERIC(10,2) stores up to ten total digits and two fractional digits. Accepted monetary values are finite, nonnegative, and at most 99,999,999.99. Checkout aggregates must also fit the SQL numeric variables.

## 3. HTTP contracts

JavaScript Object Notation (JSON) is the request/response format. JSON Web Token (JWT) is a signed token carrying identity claims. HS256 verifies tokens using a shared HMAC-SHA256 secret.

| Method / path | Inputs and access | Success |
| -- | -- | -- |
| GET `/` | Public | Redirect to `/docs` |
| GET `/health` | Public liveness | 200; healthy service payload |
| GET `/ready` | Public database probe | 200 ready; 503 unavailable |
| POST `/api/v1/orders/checkout` | Bearer JWT; user_id must match subject; customer_token; aware estimate; items; payments | 201; order_id, total_amount, status COMMITTED |
| POST `/api/v1/orders/{order_id}/cancel` | Owner JWT; reason trimmed to 1–500 characters | 200; canceled status and message |
| GET `/api/v1/buyers/{source_id}/profile` | Owner JWT; source ID length 1–64 | 200; geography, spend, order history |

JWT requires `sub` as a buyer UUID, `exp`, issuer and audience. Defaults: issuer `olistcore`, audience `olistcore-api`. Local demonstration tokens expire after 15 minutes.

| Request constraint | Value |
| -- | -- |
| Items / payments per checkout | 1–1000 / 1–100 |
| Sequence and installments | 1–32767; unique sequence within each array |
| Payment methods | credit_card, boleto, voucher, debit_card, not_defined |
| Dates | Timezone-aware at API boundary |
| Extra request fields | Rejected |
| Body limit | 1 MiB = 1,048,576 bytes; larger requests return 413 |

## 4. Transaction sequence

1. Verify JWT and buyer identity.
2. Validate payload before SQL.
3. Checkout validates references, structures and amounts.
4. Require sum(price + freight_value) = sum(payment_value).
5. Insert order, items, allocations and pending demonstration liabilities.
6. Trigger the initial status event.
7. Commit when the connection context exits successfully.

`COMMITTED` is procedure output, not a separate commit executed inside the procedure. The stored order status begins as `created`.

Cancellation locks the order row. It allows created, approved, invoiced, or processing → canceled. It records reason/actor/time and voids only pending liabilities. It rejects shipped, delivered, unavailable, and repeated cancellation. Settled liabilities remain unchanged. No supplied API settles liabilities or issues refunds.

## 5. Errors

SQLSTATE is PostgreSQL's structured error code.

| Condition | HTTP status |
| -- | -- |
| Missing/invalid/expired bearer | 401 |
| Checkout subject mismatch | 403 |
| Unknown reference / invalid database field / forbidden cancellation | 400 |
| Missing or unowned order/profile | 404 |
| Duplicate record | 409 |
| Request-model error or allocation mismatch | 422 |
| Body too large | 413 |
| Pool unavailable / readiness failure / unconfigured authentication | 503 |
| Unexpected database failure | 500 with generic message |

## 6. Roles and trust boundaries

Role-Based Access Control (RBAC) assigns permissions through database roles.

| Group role | Read | Write capability |
| -- | -- | -- |
| olist_app_role | Eight business tables | Approved checkout/cancel procedures |
| olist_ingest_role | Eight business tables | INSERT on six core tables |
| olist_analyst_role | Eight business tables | None |
| Migration owner | Privileged deployment access | Schema/role changes |

Group roles use NOLOGIN. Separate LOGIN accounts receive memberships. SECURITY DEFINER procedures execute with owner privileges and a fixed search_path. HTTP ownership checks protect API callers; database group permissions do not create per-buyer row-level security. A holder of API database credentials must remain trusted.

The API has no external identity provider, key rotation, registration, payment processor, rate limiter, or production TLS configuration. Quarantine contains source records. Access controls and retention need deployment review: \[TODO: verify\].

## Design and Architecture process flow — October 27 expansion

This flow connects the phase's inputs, decisions, outputs and rework paths. Human review gates are a proposed operating guide, not evidence of historical automated approvals.

```mermaid
flowchart TD
  A[Accepted scope and data policy] --> B[Conceptual entities and relationships]
  B --> C[Logical grains keys and cardinalities]
  C --> D[Review normalization and lineage]
  D --> E[Physical PostgreSQL model]
  E --> F[Component boundaries API and role contracts]
  F --> G[Transaction failure and recovery behavior]
  G --> H{Design matches acceptance and implementation?}
  H -- No --> I[Revise model contract or scope]
  I --> C
  H -- Yes --> J[Design decisions and validation plan]
  J --> K[Ready for implementation review]
```

Read [09 — Phase Flows](https://linear.app/matthewspace/document/09-planning-design-and-architecture-and-implementation-flows-24962e268dea) for the stage table, acceptance gates and failure handling. Use [08 — Milestone and Issue Breakdown](https://linear.app/matthewspace/document/08-project-refresh-milestones-and-issue-breakdown-7a226991f341) to open the corresponding parent and child issues. Existing setup commands and expected results remain the executable reference.
