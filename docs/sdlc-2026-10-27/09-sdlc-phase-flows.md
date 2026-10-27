# Planning, Design and Architecture, and Implementation Flows
Reviewed October 27, 2026 (Asia/Manila). Baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`.

## 1. Meaning and evidence boundary
A process flow shows inputs, activities, decisions and outputs. A pipeline connects stages so one stage’s output becomes the next stage’s input. A gate is a condition that must pass before continuing.

These are proposed operating/review flows grounded in existing artifacts. They do not claim that the project historically ran automated planning/design gates. The ingestion pipeline is implemented in Python; most human approval/review gates below are not automated.

| Phase | Main input | Output | Gate |
|---|---|---|---|
| Planning | Portfolio objective, dataset contracts, requirement/risk review | Scoped work with measurable acceptance | Requirements and unresolved definitions reviewed |
| Design and Architecture | Accepted scope and data policy | Models, contracts, permissions, design decisions | Design matches current code or states a proposed change |
| Implementation | Accepted design/change and isolated environment | Migrated/loaded local service with validation evidence | Tests, data review, readiness and representative operations pass |

Software Development Life Cycle (SDLC) is the process for planning, designing, implementing, verifying and maintaining software. SQL means Structured Query Language; API means application programming interface.

## 2. Planning — requirements and decision flow
Purpose: decide what should be delivered and how to judge it before expanding implementation.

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

| Step | Existing reference | Output | Failure / return path |
|---|---|---|---|
| Identify stakeholders | Page 01 | Recruiter/employer/owner needs | Revisit scope if an audience cannot assess value |
| Review inputs and current state | FILES/REQUIRED in olist_cleaner.py; code review | Six-file contract and feature inventory | Missing provenance/timezone remains [TODO: verify] |
| Scope the work | Business requirements and exclusions | In/out-of-scope list | Do not add undefined gateway/refund/inventory behavior |
| Define acceptance | FR/NFR table; dated evidence | Requirement + measurement + expected outcome | Resolve margin/transit/currency definitions first |
| Review risk | Maintenance risk register | Risk, response and verification owner | Unclear money/identity/recovery impact returns to planning |
| Break down work | Parent and child issues | Small outcomes with sources and acceptance | Split a child if it contains unrelated decisions |

FR means functional requirement; NFR means non-functional requirement. Proposed gate: a future change enters Design only when scope and acceptance are clear. Existing gaps are tracked under Planning and Requirements. No scheduled sprint or human approval is implied.

## 3. Design and Architecture — modeling and contract flow
Purpose: translate scope into a coherent component/data model with enforceable contracts.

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

| View / activity | Source | Output / review question |
|---|---|---|
| Conceptual model | 03A conceptual section | Business concepts; no PostgreSQL types |
| Logical model | 03A logical section | Grain, primary/foreign keys and optionality |
| Normalization | 03A 1NF–3NF explanation | Header partial vs master-attribute transitive dependencies |
| Dictionary / lineage | 03B | 55 field meanings, origins, types, defaults and constraints |
| Physical model | Migrations 001–005; schema_migrations runner; DBML | Nine tables, eight references, indexes and triggers |
| Components | Page 02; cleaner/API/query/operations code | Inputs, outputs and responsibility boundaries |
| API/security | app/auth.py; schemas; routers; grants.sql | Identity/ownership, validation and least-privilege contracts |
| Failure/recovery | Procedures, connection context, backup/restore | Atomicity, retained history and rollback limitations |

Primary key identifies a row; foreign key references another relation. Cardinality describes how many rows can participate in a relationship. Normalization reduces repeated facts according to functional dependencies.

The source CSVs are already separated. Explanatory 1NF/2NF relations are teaching notation; no staged normalization tables or migrations are claimed. Final DBML omits some defaults/identity detail and descending index order; SQL remains authoritative.

Proposed gate: finish design review before implementation changes. Existing architecture can be explained now; unknown business policies remain open issues.

## 4. Implementation — local change and acceptance pipeline
Purpose: turn the reviewed design into a reproducible local service while preserving data and explicit failure handling.

```mermaid
flowchart TD
  A[Reviewed change and acceptance] --> B[Prepare dependencies and isolated environment]
  B --> C[Validate relevant tests on disposable database]
  C --> D{Verification passes?}
  D -- No --> X[Fix or investigate and preserve evidence]
  X --> C
  D -- Yes --> E{Existing target database?}
  E -- Yes --> F[Verify backup baseline and compatibility]
  E -- No --> G[Confirm fresh target configuration]
  F --> M[Run checksummed forward migrations]
  G --> M
  M --> R[Provision separate login memberships]
  R --> DR[Dry-run source validation]
  DR --> Q{Quarantine and source policy reviewed?}
  Q -- No --> P[Resolve data or policy issue]
  P --> DR
  Q -- Yes --> L[Load accepted snapshots transactionally]
  L --> API[Start API with limited credentials]
  API --> SM[Readiness and authenticated smoke checks]
  SM --> OK{Acceptance evidence complete?}
  OK -- No --> H[Investigate using compatible rollback or separate restore]
  OK -- Yes --> DOC[Record evidence and update documentation]
  DOC --> OP[Monitor and maintain]
```

Smoke checks are small representative checks that confirm the service works after setup/change. This flow is a guide; it is not an automated deployment system. Do not use working databases for integration fixtures.

| Stage | Executable source | Expected acceptance result | Failure handling |
|---|---|---|---|
| Environment | requirements-lock.txt; .env.example; Compose | Consistent dependencies; correct isolated database | Resolve configuration before migration |
| Pre-change verification | tests/; CI workflow | Relevant tests pass with dated outputs | Investigate; no new pass claim from old artifacts |
| Existing target preparation | Operations/adoption guide | Verified backup and compatible baseline | Do not reset a volume or blindly adopt legacy objects |
| Schema | scripts/migrate.py; migrations/ | Required migrations recorded; checksum consistency | Migration transaction rolls back on error |
| Roles | Migration group roles; local LOGIN setup; grants.sql | Separate admin/ingestion/API/analyst access | Verify membership/grants; do not publish credentials |
| Dry-run | olist_cleaner.py --dry-run | Validated summary and quarantine files | Review missing columns, date/identity/money policy |
| Load | load_data and write_audit | Loaded counts; repeat unchanged input inserts zero rows | Roll back database transaction; preserve failure audit |
| Start/accept | serve.py; /ready; authorized endpoints | Database readiness and valid representative checkout/profile/cancel | Investigate pool/auth/contract failures |
| Handoff | Dated reports and documentation | Actual results and unresolved limitations recorded | Parent stays open if acceptance is incomplete |

Copy-paste commands and expected outputs are in page 05; recovery commands are in page 06. This document adds process logic, not another competing setup recipe.

## 5. Implemented ingestion pipeline
This subpipeline is executable in olist_cleaner.py.

```mermaid
flowchart LR
  CSV[Six CSV files] --> PREP[Prepare parse validate and resolve identity]
  PREP --> REC[Reconcile items freight and payments]
  REC --> QUAR[Quarantine invalid orders and children]
  REC --> ACC[Accepted snapshots]
  QUAR --> AUDIT[Persist run audit]
  ACC --> AUDIT
  AUDIT --> MODE{Dry run?}
  MODE -- Yes --> END[Validated summary]
  MODE -- No --> LOAD[One locked import transaction]
  LOAD --> RESULT[Loaded or database_failed summary]
```

The shared audit stage does not load quarantined rows. It persists events and summaries before accepted data is loaded. Missing required columns abort preparation. The loader serializes imports with an advisory lock; ordinary checkout has separate transaction behavior. The current preparation is in memory, not a distributed/chunked processing system.

## 6. API request transaction subflow
Bearer token → signature/claim checks → buyer ownership and model validation → pooled database transaction → stored procedure/query → successful context commit → response.

Checkout: header + item lines + payment allocations + pending demonstration liabilities + initial status event. Cancellation: locked order + allowed-state check + reason/actor event + pending-liability voiding. Invalid operations roll back; canceled allocations remain. No gateway or refund processor is involved.

## 7. Feedback loops and acceptance ownership
| Trigger | Return to |
|---|---|
| Undefined metric/currency or source correction policy | Planning |
| Grain, key, permission or contract mismatch | Design and Architecture |
| Failed code/test/SQL behavior | Implementation and Verification |
| Slow agreed workload | Analytics/performance investigation |
| Missed backup, failed restoration or unavailable readiness | Operations and Maintenance |
| Diagram/portfolio claim differs from code | Documentation/owner review |

The project owner accepts walkthroughs and policies. Reviewers/owners and operating accounts for production are [TODO: verify]. A complete issue checklist must have evidence, not only checked boxes.

## 8. Visualization handoff
Use three Miro frames named Planning, Design and Architecture, and Implementation. Copy the nodes/edges from the corresponding Mermaid block; show diamonds for decisions, labeled arrows for outcomes and backward arrows for rework.

Keep a fourth frame for executable ingestion, so proposed review gates are visually distinct from implemented code. Native Miro assets are not created here. If Linear does not render Mermaid, the tables and arrow sequences above provide the same process information. Account/import/export capabilities are [TODO: verify].

## 9. Reading and maintenance guide
Read the project-refresh issue index first, then follow the parent for your chosen phase. Update a flow when its inputs, contracts, failure handling or acceptance change. Keep commands in the existing setup/recovery pages synchronized and retain evidence dates. Do not mark future gates as historical approvals.
