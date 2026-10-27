# Planning

Reviewed: October 24, 2026 (Asia/Manila). Code baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`. This is a retrospective description of existing code, plus an explicitly proposed workflow for future changes. It does not prove that every SDLC phase occurred before implementation.

## 1. Problem and objective

Source files use transaction-level customer tokens and do not enforce cross-file references. A buyer may have multiple source customer tokens. Split payments can multiply report totals if joined directly to item rows.

The project creates canonical buyer identities and validated relational snapshots. It supports transactional demonstrations and reproducible analytics. Source business context is a public dataset, not evidence of a commercial platform operated by the author.

## 2. Stakeholders and success

| Stakeholder | Need | Evidence |
| -- | -- | -- |
| Recruiter | Understand Data Engineering relevance quickly | Scope, actual scale, contribution disclosure |
| Employer | Inspect design and verify claims | SQL/Python code, tests, plans, recovery artifacts |
| Owner | Reproduce and explain the system | Setup, contracts, maintenance and final guide |

## 3. Requirements traceability

A functional requirement (FR) describes behavior. A non-functional requirement (NFR) describes a quality constraint.

| Requirement | Existing implementation | Evidence / acceptance |
| -- | -- | -- |
| FR-01 Atomic multi-item checkout | `sp_place_order`, pooled connection transaction | `test_failure_of_second_item_is_atomic`; full database run must be repeated per release |
| FR-02 Split payments and installments | Independent payment sequence; exact item + freight reconciliation | Split-payment SQL test; Decimal/schema constraints |
| FR-03 Seller reporting | UTC monthly GMV, order count, allocated freight | `queries/seller_analytics.sql`; net freight margin and transit-time aggregation are absent |
| FR-04 Canonical identity | Source identity → internal UUID; authorized profile query | Cleaner tests; rerun test; profile tests |
| FR-05 Cancellation and audit | Row lock, retained allocations, event trigger, void pending liabilities | Cancellation-state, actor, retention and settled-liability tests |
| NFR-01 Lookup P95 ≤10 ms | Profile-history index and benchmark | Historical profile 0.632 ms; database execution only |
| NFR-02 Analytics P95 ≤200 ms | Deduplicated payment keys and aggregate query | Historical 367.715 ms; target unmet |
| NFR-03 Exact money | Python Decimal and PostgreSQL NUMERIC(10,2) | Precision/nonfinite tests; no rounding to force reconciliation |
| NFR-04 No orphan references | Foreign keys and RESTRICT deletion rules | Migrations, invalid-reference and retention tests |
| NFR-05 Transaction isolation | PostgreSQL default READ COMMITTED; row locks | Two-session locking/no-dirty-read test; deployment setting \[TODO: verify\] |
| NFR-06 Recovery | Logical backup/restore scripts | Local drill 12.534 s; operational RPO/RTO \[TODO: verify\] |

P95 is the 95th percentile of samples. Gross Merchandise Value (GMV) here means item prices for eligible orders; it excludes freight and canceled/unavailable orders. Recovery Point Objective (RPO) is tolerated data loss in time. Recovery Time Objective (RTO) is tolerated service-restoration time. Targets are RPO ≤1 hour and RTO ≤10 minutes.

## 4. Scope

| Present | Boundary |
| -- | -- |
| Six-file ingestion, validation, normalization, quarantine | In-memory preparation; no distributed processing or scheduler |
| Eight business tables plus migration tracking | Six core target tables, two supporting business tables, one operational table |
| Checkout, cancellation, buyer profile | No registration/login service or general fulfillment transition endpoint |
| Seller analytical SQL and benchmark | No dashboard or streaming pipeline |
| Logical backups, empty-target restore, optional task registration | No write-ahead-log recovery, point-in-time recovery, or offsite storage implementation |
| GitHub Actions workflow | Configuration exists; remote execution \[TODO: verify\] |

Write-Ahead Log (WAL) records database changes for recovery. Point-in-Time Recovery (PITR) restores to a chosen instant using a base backup and log records. Neither is supplied here.

## 5. Decisions and limitations

| Decision observed in code | Benefit | Tradeoff |
| -- | -- | -- |
| Reject an entire order when any financial child fails | Avoid partial financial snapshots | Fewer accepted orders; quarantine review needed |
| Insert-only existing snapshots | Preserve rerun consistency | Source corrections require a separate reviewed process |
| Choose one lexicographically minimal coherent address tuple | Deterministic geography | Does not represent latest residence |
| Retain order headers and payment allocations | Preserve audit context | Retention/privacy requirements \[TODO: verify\] |
| Exact amount equality | Detect source discrepancies | Historical mismatches are excluded |

## 6. Proposed planning gate

1. Identify the affected requirement and source files.
2. Write one observable acceptance condition.
3. List data-loss, money, identity, schema and permission impacts.
4. Specify a test and rollback approach before changing code.
5. Save implementation evidence before marking the work complete.

No invented sprint history, delivery estimates, staffing, sign-offs, or completed Linear issues are included.

## Planning process flow — October 27 expansion

This flow connects the phase's inputs, decisions, outputs and rework paths. Human review gates are a proposed operating guide, not evidence of historical automated approvals.

```mermaid
flowchart TD
  A[Portfolio objective and stakeholders] --> B[Review source contracts and current code]
  B --> C[Define problem scope and exclusions]
  C --> D[Map requirements to artifacts]
  D --> E[Define metric semantics and acceptance]
  E --> F[Review data security recovery and change risks]
  F --> G{Scope and acceptance clear?}
  G -- No --> H[Resolve gaps and record decisions]
  H --> C
  G -- Yes --> I[Create parent and child issues]
  I --> J[Ready for design review]
```

Read [09 — Phase Flows](https://linear.app/matthewspace/document/09-planning-design-and-architecture-and-implementation-flows-24962e268dea) for the stage table, acceptance gates and failure handling. Use [08 — Milestone and Issue Breakdown](https://linear.app/matthewspace/document/08-project-refresh-milestones-and-issue-breakdown-7a226991f341) to open the corresponding parent and child issues. Existing setup commands and expected results remain the executable reference.
