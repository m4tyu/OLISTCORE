# OLISTCORE (OpenAI Assisted)

Reviewed: October 24, 2026 (Asia/Manila). Code baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`. This is a retrospective description of existing code, plus an explicitly proposed workflow for future changes. It does not prove that every SDLC phase occurred before implementation.

## 1. What this project demonstrates

OLISTCORE converts six Olist marketplace comma-separated value (CSV) files into a validated PostgreSQL relational database. It resolves buyer identities, isolates invalid orders, preserves exact monetary amounts, and exposes authenticated checkout, cancellation, and buyer-history operations through a FastAPI application programming interface (API).

The strongest portfolio story is data correctness and reproducibility: invalid financial records remain reviewable, repeated imports preserve existing snapshots, and database tests verify transaction boundaries. This is a local portfolio implementation. Production operation is \[TODO: verify\].

## 2. Reading paths

| Reader | Suggested path | What to assess |
| -- | -- | -- |
| Human Resources (HR) / recruiter | This page → 01 → results in 04 | Role relevance, scale, clear ownership |
| Employer / technical interviewer | 02 → 03 → 04 → 05 | Architecture, schema, correctness, reproducibility |
| Project owner | All pages → 06 → final guide 07 | Setup, maintenance, evidence, interview preparation |

## 3. Documentation map

| Page | Purpose |
| -- | -- |
| 00 | Portfolio overview and index |
| [01](<https://linear.app/matthewspace/document/01-planning-scope-requirements-and-acceptance-cc41d9da2691>) | Planning, scope, requirements, acceptance |
| [02](<https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0>) | Architecture, decisions, API and security |
| [03](<https://linear.app/matthewspace/document/03-data-model-source-mapping-tables-and-dbml-62726ae64e8b>) | Data model, source mapping, tables, indexes, DBML |
| [04](<https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971>) | Execution, test strategy, actual verification, measurements |
| [05](<https://linear.app/matthewspace/document/05-implementation-reproducible-local-setup-and-demo-4b1018dda5e8>) | Copy-paste local setup and demonstration |
| [06](<https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d>) | Maintenance, recovery, risks, change workflow |
| [07](<https://linear.app/matthewspace/document/07-final-guide-portfolio-dbdiagram-miro-and-documentation-upkeep-dabb5195eda3>) | Final owner guide, dbdiagram/Miro recipes, portfolio handoff |

### Expanded data-model references

| Reference | Coverage |
| -- | -- |
| [03A — Conceptual, Logical, Physical Models and 1NF–3NF](<https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d>) | Conceptual business view, logical keys/cardinalities, PostgreSQL physical model, dependency-based 1NF → 2NF → 3NF explanation |
| [03B — Data Dictionary: Every Column and Validation Rule](<https://linear.app/matthewspace/document/03b-data-dictionary-every-column-and-validation-rule-3510e38e3003>) | All 55 columns across nine tables; meaning, source, SQL type, nullability, default, constraints and policy boundaries |

## 4. SDLC at a glance

Software Development Life Cycle (SDLC) means the process used to plan, design, build, verify, release, and maintain software.

| Phase | Existing evidence | Gate for the next change |
| -- | -- | -- |
| Planning | Business requirements; explicit exclusions | Name the requirement and measurable acceptance |
| Design | SQL schema, procedures, request models | Review data grain, constraints, permissions |
| Execution | Python ingestion, API, SQL, tests | Implement and review the relevant change |
| Verification | Test suite; dated JSON/XML evidence | Run relevant tests; preserve actual outputs |
| Implementation / release | Compose, migrations, server launcher | Back up, migrate, verify readiness and contracts |
| Maintenance | Backup/restore, benchmarks, grants | Verify restoration and review performance drift |

The gates are a proposed operating guide. Existing project status, delivery dates, reviewer approvals, and commercial usage are \[TODO: verify\].

## 5. Evidence policy

* **Implemented:** found in executable code.
* **Measured, dated:** supported by a stored verification artifact.
* **Target:** a requirement that still needs acceptance evidence.
* **\[TODO: verify\]:** unknown, untested in this review, or deployment-specific.

Assumptions: use English for the documentation and Taglish for owner guidance; target Windows PowerShell, Python 3.12+, and PostgreSQL 16. No repository URL is assumed. Read source paths relative to the repository root.

## 6. Portfolio positioning and AI disclosure

Suggested description: “Built a Python/PostgreSQL marketplace data pipeline with canonical buyer identity, exact-money reconciliation, whole-order quarantine, repeatable loading, transaction tests, and measured query/recovery evidence.”

Use “Built” only after confirming your personal contribution. Contribution split, commit attribution, and the exact scope of OpenAI assistance are \[TODO: verify\]. “OpenAI Assisted” describes development/documentation assistance. No OpenAI API integration appears in the reviewed runtime code.

Do not claim a payment gateway, inventory service, refund engine, full financial ledger, cloud deployment, proven production service-level agreement, or verified remote continuous integration result.

## 7. Source hierarchy

Executable code and migrations define implemented behavior. Stored verification files define historical measurements. Existing prose supplies intent. Resolve conflicts in that order.

Canonical sources: `olist_cleaner.py`, `app/`, `migrations/001–005`, `queries/`, `scripts/`, `tests/`, `.github/workflows/tests.yml`, and `docs/verification/2026-10-23/`. Archived SQL and archived specifications are superseded references.

## 8. Quick glossary

| Term | Meaning in this project |
| -- | -- |
| Structured Query Language (SQL) | Language used to define and query relational data |
| Hypertext Transfer Protocol (HTTP) | Request/response protocol used by the API |
| FastAPI | Python framework exposing the HTTP endpoints |
| Extract, Transform, Load (ETL) | Read source files, prepare/validate records, then load PostgreSQL |
| Idempotent loading | Repeating unchanged input does not insert duplicate target snapshots |
| Referential integrity | Child references must point to existing parent records |
| Canonical identity | One internal buyer identity mapped from the source unique buyer ID |
| Quarantine | Persist invalid records/events for review outside accepted target facts |
| Localhost / loopback | Network interface accessible on the same machine |
| Migration | Versioned SQL change tracked with a checksum |
| Service-Level Agreement (SLA) | A measurable service commitment; this portfolio currently has targets and local evidence |
| Atomicity, Consistency, Isolation, Durability (ACID) | Core database transaction properties |
| Multi-Version Concurrency Control (MVCC) | PostgreSQL mechanism allowing readers to see consistent row versions |


## 9. October 27 project refresh and issue navigation

Start with [08 — Project Refresh, Milestones, and Issue Breakdown](https://linear.app/matthewspace/document/08-project-refresh-milestones-and-issue-breakdown-7a226991f341) for the current feature inventory, dated evidence, improvement priorities and full issue index. Open [09 — Phase Flows](https://linear.app/matthewspace/document/09-planning-design-and-architecture-and-implementation-flows-24962e268dea) for Planning, Design and Architecture, and Implementation diagrams with inputs, outputs, gates and failure paths.

The project now has twelve reference documents, six milestones, twelve parent issues and forty-nine child issues. Thirty-four existing-code walkthroughs start In Review; fifteen outstanding verification/improvement children start Todo. Parent acceptance remains Todo. No historical completion dates, owners or delivery dates were inferred. All newly added material uses English.
