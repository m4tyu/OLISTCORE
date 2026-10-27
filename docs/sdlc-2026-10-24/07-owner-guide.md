# Final owner guide

Reviewed: October 24, 2026. This guide explains how to use and maintain the documentation. Taglish owner notes follow the English technical references.

## 1. Paano basahin at gamitin

1. Start sa page 00 para sa one-minute explanation.
2. Gamitin ang page 01 para ipaliwanag ang business problem at scope.
3. Ipakita ang pages 02–03 para sa technical interview.
4. Gamitin ang page 04 kapag may claim tungkol sa scale, correctness o speed.
5. Sundan ang page 05 para sa live local demo.
6. Gamitin ang page 06 para sa recovery at change review.
7. Balikan ang guide na ito kapag gagawa ng visual assets o portfolio write-up.

Huwag i-present ang proposed workflow bilang historical process na siguradong nasunod. Ang documentation ay retrospective at code-backed.

## 2. Table guide

| Documentation table | How to use it |
| -- | -- |
| Stakeholder / reading paths | Match the depth to the audience |
| Requirements traceability | Explain each requirement with its implementation/test |
| Components and contracts | Follow data from source/request to database |
| Table grain/key inventory | Explain what each row means and why joins work |
| Column dictionary and DBML | Check types, nullability, keys and constraints |
| Validation policy | Explain rejected vs normalized data |
| Measurement tables | Quote dated evidence with scope limits |
| Operations/risk register | Explain what remains unverified |
| Diagram/chart specification below | Recreate visuals without inventing components |

## 3. What is ready, and what remains manual

| Asset | Ready now | Manual work |
| -- | -- | -- |
| Architecture flow | Mermaid source on page 02 | Recreate in Miro if Linear does not render |
| Entity Relationship Diagram (ERD) | Full DBML on page 03 and docs/schema.dbml | Import into dbdiagram and export visual |
| Ingestion decision flow | Mermaid source below | Draw/render in Miro |
| Checkout/cancel sequence | Text sequence below | Draw sequence/swimlane in Miro |
| Performance/acceptance charts | Exact small data tables below | Create charts with labels and dated caveats |
| SDLC loop | Phase/gate definitions | Draw cycle and link to pages |
| Screenshots | No new demo screenshot claimed | Capture local API/results with credentials hidden |

An ERD visualizes tables and their relationships. No dbdiagram or Miro board was created by this documentation task. Current UI/import support and account permissions are \[TODO: verify\]. The recipes use the supplied source/data and do not depend on an assumed menu layout.

## 4. dbdiagram recipe

1. Open your dbdiagram account and create a diagram.
2. Paste the full DBML from page 03. Alternatively, refresh docs/schema.dbml using page 05 step 8 and paste that output.
3. Confirm nine tables: users, sellers, products, orders, order_items, order_payments, order_status_events, order_liabilities, schema_migrations.
4. Check eight FK relationships. Verify the composite liability/payment link uses both columns.
5. Arrange users → orders in the center; items/products/sellers on one side; payments/liabilities on the other; events beneath orders. Keep schema_migrations separate.
6. Add a note: “Final schema after migrations 001–005. Defaults and descending index order follow SQL migrations.”
7. Export a readable vector or high-resolution image using the export capability available to your account \[TODO: verify\].
8. Add the resulting image/link to page 03. Review keys and labels after export.

Expected: a legible nine-table ERD with eight references. A diagram is an explanation; SQL remains the enforcement source.

## 5. Miro architecture and ingestion

Create a board with frames: Overview, Ingestion, Checkout/Cancellation, SDLC, Evidence. Use neutral boxes for components, a diamond for decisions, and red for quarantine/failure. Label every arrow with the data it carries.

Recreate the architecture flow from page 02. Keep the backup archive and restore target separate from the working PostgreSQL database. Do not add Airflow, Kafka, Spark, cloud storage or dashboards.

For ingestion, reproduce:

```mermaid
flowchart TD
  A[Read six CSVs as strings] --> B{Required columns present?}
  B -- No --> X[Abort preparation]
  B -- Yes --> C[Normalize identity geography dates and optional metadata]
  C --> D[Validate orders and children]
  D --> E{Invalid child duplicate or mismatched/missing financial side?}
  E -- Yes --> Q[Quarantine whole order and related children]
  E -- No --> V[Accepted order snapshot]
  Q --> AU[Persist run audit]
  V --> AU
  AU --> DR{Dry run?}
  DR -- Yes --> END[Return validated summary]
  DR -- No --> L[One PostgreSQL load transaction]
  L --> OK[Loaded summary or database_failed audit]
```

This is a simplified control-flow explanation. The implementation also validates independent masters and records normalization events. Audit persistence happens before loading.

## 6. Miro sequence/swimlane specification

| Order | HTTP client | FastAPI / pool | PostgreSQL |
| -- | -- | -- | -- |
| 1 | Send buyer JWT + checkout body | Verify token, ownership and model | — |
| 2 | Wait | Call sp_place_order | Validate references and exact totals |
| 3 | Wait | Hold transaction context | Insert order/items/payments/liabilities; trigger event |
| 4 | Receive 201 | Exit successful connection context | Commit |
| 5 | Send cancel with reason | Verify JWT; check ownership | Lock order; validate state |
| 6 | Wait | Call cancel procedure | Update status/event; void pending liabilities |
| 7 | Receive canceled | Exit successful context | Commit |

Add failure arrows: validation → HTTP 422; subject mismatch →403; allocation mismatch →422; missing/unowned order →404; forbidden cancel →400; SQL failure → rollback. Runtime code has no gateway/refund/settlement lane.

## 7. Chart-ready data

Use the following small datasets. These are historical October 23 observations. They are not current service guarantees.

**Chart A: seller-query P95 comparison.** Vertical bars; x=query version, y=database execution milliseconds; draw a 200 ms target line.

| Version | P95 ms |
| -- | -- |
| Original query, indexed schema | 545.986 |
| Rewritten query, indexed schema | 367.715 |
| Acceptance target | 200.000 |

Caption: “100 EXPLAIN ANALYZE samples per version. Repeated local cache; recovery activity may overlap. Both measured versions miss target.” Do not label the original as unindexed.

**Chart B: order validation outcome.** Two bars or a 100% stacked bar; one population of source orders.

| Outcome | Orders |
| -- | -- |
| Accepted | 98,067 |
| Excluded | 1,374 |
| Source total | 99,441 |

Use source total as denominator/context, not a third additive bar. Caption: “Approximately 98.62% accepted under the documented policy.” Do not add normalization/rejection events to these counts.

**Chart C: reason counts.** Horizontal bars with unit “events.”

| Reason | Events |
| -- | -- |
| ledger_mismatch | 576 |
| missing_financial_side | 775 |
| invalid_order_date | 17 |
| invalid_shipping_date | 6 |
| parent_order_quarantined | 2,932 |

Caption: “Selected reason events; not mutually exclusive unique rejected orders and not the complete reason inventory.”

**Chart D: profile and recovery.** Use separate panels because units differ.

| Metric | Value | Unit |
| -- | -- | -- |
| Profile P95 | 0.632 | ms database execution |
| Create + restore + verify | 12.534 | seconds local drill |

Do not combine milliseconds and seconds on an unlabeled shared axis. Do not claim production RTO/RPO from this chart.

If Miro cannot create the desired chart type, use a plain table/bar drawing or another chart tool. Paste values manually and verify all labels. Native chart/import availability is \[TODO: verify\].

## 8. SDLC visualization

Draw Planning → Design → Execution → Verification → Local Implementation → Maintenance → Planning. Link each phase to pages 01–06. Use solid annotations for existing artifacts and dashed annotations for proposed next-change gates.

Expected: a process map grounded in the repository, with no invented completed sprint dates or approvals.

## 9. Portfolio and interview handoff

Suggested two-minute walkthrough:

1. “The source files separate transaction customer tokens from canonical buyer identity.”
2. Show users/orders mapping and why payment/item joins can multiply totals.
3. Explain Decimal reconciliation and why a bad child quarantines its entire order.
4. Explain reruns: source IDs remain stable in the database; existing snapshots are skipped.
5. Show transaction tests and honest measured results.
6. State the missing analytical target and what evidence you would collect next.
7. Explain recovery scope and AI assistance clearly.

Suggested CV bullet, subject to verified contribution:
“Developed an OpenAI-assisted Python/PostgreSQL portfolio pipeline for six marketplace CSVs; validated 99,441 source orders and loaded 98,067 accepted snapshots, with canonical buyer identity, exact-money reconciliation, quarantine, and repeatable ingestion.”

Do not claim sole authorship, production users, full payment settlement, or job-candidate superiority without evidence. Your distinction comes from explaining tradeoffs and reproducing results.

## 10. Documentation maintenance checklist

1. Record the new commit SHA and date.
2. Recheck affected code before changing claims.
3. Update requirements, schema, contracts and commands together.
4. Rerun relevant tests; preserve actual outputs and failures.
5. Refresh DBML after migrations.
6. Rebuild diagrams/chart captions from current evidence.
7. Mark unresolved items \[TODO: verify\].
8. Confirm contribution disclosure and remove exposed sample credentials from public material.
9. Verify Linear links and visual readability.

These are instructions for the owner. They do not assert that pending work has already been completed.

## 11. Added modeling and dictionary walkthrough

1. Open [03A — Models and 1NF–3NF](<https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d>). Use the conceptual view for HR, logical relations/cardinalities for design discussion, and physical mappings for the PostgreSQL walkthrough.
2. Open [03B — Full Data Dictionary](<https://linear.app/matthewspace/document/03b-data-dictionary-every-column-and-validation-rule-3510e38e3003>). It covers 55 columns across nine tables. “SQL NULL?” and loader/API requirements are separate; explain that distinction in interviews.
3. For normalization, identify order-header partial dependencies first, then product/seller/buyer transitive dependencies. Keep item and payment grains separate.
4. Explain that the six source CSVs already exist separately. The flat 1NF/2NF relations are teaching examples, not tables created by migrations.
5. In Miro, make Conceptual, Logical, Physical and Normalization frames. Copy the entity/relationship definitions from 03A. Use business names for Conceptual, attributes/keys/cardinalities for Logical, and the existing DBML export for Physical.
6. For Normalization, draw explanatory ItemFlat/PaymentFlat → extract order header (2NF) → extract buyer/product/seller masters (3NF). Label the intermediate stages “explanation only; not materialized in code.”
7. Compare each final field against 03B and each relationship against page 03. No source data or schema changes are needed to create these diagrams.

Expected: three clearly separated model levels, a dependency-based normalization story, and a complete field reference grounded in the current implementation. Native Miro/dbdiagram assets remain manual; account/import capabilities are \[TODO: verify\].

## 12. Using the milestone breakdown and phase flows

1. Open [08 — Project Refresh and Issue Breakdown](<https://linear.app/matthewspace/document/08-project-refresh-milestones-and-issue-breakdown-7a226991f341>) to refresh your understanding and choose a milestone.
2. Open its parent, then follow the children in order. Each child explains the observed problem, the engineering rationale, the implementation and its consequences, with source references and clear remaining work.
3. Review existing-code walkthroughs in In Review; carry out outstanding decisions/verification for Todo children.
4. Open [09 — Phase Flows](<https://linear.app/matthewspace/document/09-planning-design-and-architecture-and-implementation-flows-24962e268dea>) to see the inputs, outputs, decision gates and rework paths for each phase.
5. Recreate the three phase frames in Miro if needed; distinguish proposed human gates from executable ingestion.
6. Keep historical measurements dated, attach actual current evidence before marking work complete, and update the source-linked documentation when code changes.

This expansion covers the major requirements, architecture, model, migration, role, ingestion, API, analytics, testing, setup, recovery and portfolio work. It does not add runtime features or execute the improvement backlog.

## 13. Reading the issue narratives

Read each issue for the reason behind the implementation, not just a list of actions. Start with the observation, follow how it leads to a decision, then inspect the code and the stated limitation. The normalization issue includes the conceptual UNF baseline; it does not claim that UNF/1NF/2NF tables were executed as migrations.

For unfinished work, the explanation describes what must be resolved and why. It does not present a proposed fix as a completed feature. Issue states, parent relationships and milestone assignments are unchanged by the writing revision.
