# Project refresh and milestone work breakdown

Reviewed October 27, 2026 (Asia/Manila). Baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`. No newer code commit was found. This update expands documentation and planning; it does not implement the improvement backlog or rerun system tests.

## 1. What we have accomplished

OLISTCORE is a local Python/PostgreSQL Data Engineering portfolio. It validates six marketplace comma-separated value (CSV) files, resolves canonical buyer identity, quarantines invalid financial orders, and loads accepted snapshots. FastAPI exposes authenticated checkout, cancellation and buyer profiles.

| Area | Existing work | Source |
| -- | -- | -- |
| Planning | Requirements, scope exclusions, acceptance targets and risk register | docs/01_business_requirements.md; documentation page 01 |
| Data modeling | Conceptual/logical/physical explanations; normalization walkthrough; nine-table schema and 55-column dictionary | Pages 03/03A/03B; migrations; schema.dbml |
| Database | Five forward migrations, checksums, constraints, audit/retention and pending demonstration liabilities | migrations/001–005; scripts/migrate.py |
| Security | Restricted group roles, signed buyer tokens, ownership checks and validation | scripts/grants.sql; app/auth.py; schemas/middleware |
| Ingestion | Decimal reconciliation, coherent addresses, whole-order quarantine, durable run audit, insert-only reruns | olist_cleaner.py |
| Application | Connection pool, readiness, checkout/cancel and authorized profile query | app/ |
| Analytics | Buyer history, UTC monthly seller GMV/order counts/allocated freight and benchmark tool | queries/; scripts/benchmark.py |
| Verification | Unit, HTTP and PostgreSQL tests; CI workflow and dated evidence | tests/; .github/workflows/tests.yml; docs/verification/ |
| Operations | Logical backup, restore, grants and optional Windows scheduling | scripts/backup.ps1; restore.ps1; register_backup_task.ps1 |
| Documentation | Ten original reference pages plus this refresh and process-flow reference | Linear project resources |

Decimal is exact base-10 arithmetic. GMV means Gross Merchandise Value; here it excludes freight and canceled/unavailable orders. UTC means Coordinated Universal Time. HTTP means Hypertext Transfer Protocol. CI means Continuous Integration: automated checks for code changes.

The additions today are **six milestones, twelve parent issues and forty-nine child issues**. A parent groups a major outcome; its children explain the process or define remaining acceptance work. No historical delivery dates, individual contribution ownership, or new production features are inferred.

## 2. Evidence refresher

| Evidence date | Result | What it does not prove |
| -- | -- | -- |
| October 23 | 98,067 accepted orders from 99,441; zero new rows on unchanged rerun | Universal input acceptance or source-correction support |
| October 23 | Stored full-suite report: 54 tests passed | Current full-suite or remote CI success |
| October 24 | 24 targeted tests passed; dependency consistency check passed | Full HTTP/database acceptance; full suite stalled in sandbox socket setup |
| October 23 | Profile P95 0.632 ms | HTTP latency or production load guarantee |
| October 23 | Paired analytics comparison P95 545.986 → 367.715 ms | The 200 ms target is still unmet; original comparison used an indexed schema |
| October 23 | Local create/restore/verify 12.534 seconds; matching counts and no financial mismatches | New-host recovery, service cutover, operational backup frequency |

P95 is the 95th percentile of measured samples. The separate benchmarks.json seller series reports 506.149 ms; do not mix it with the paired analytics_comparison.json series above. Query measurements are database EXPLAIN ANALYZE timings.

## 3. What is missing and how to improve it

These are evidence-based proposals, not features added by this update.

| Suggested order | Improvement / verification | Why it matters | Task |
| -- | -- | -- | -- |
| 1 | Review exposed sample credentials; validate distinct runtime logins | Public material should not expose active credentials; role boundaries must work | [MAT-63 — Validate separate logins and remove exposed sample credentials](<https://linear.app/matthewspace/issue/MAT-63/validate-separate-logins-and-remove-exposed-sample-credentials>) |
| 2 | Reproduce clean setup and full tests; verify actual remote CI | Makes correctness and setup claims reproducible | [MAT-80 — Repeat the full suite and verify remote continuous integration](<https://linear.app/matthewspace/issue/MAT-80/repeat-the-full-suite-and-verify-remote-continuous-integration>); [MAT-84 — Reproduce clean setup and release compatibility checks](<https://linear.app/matthewspace/issue/MAT-84/reproduce-clean-setup-and-release-compatibility-checks>) |
| 3 | Resolve FR-03 reporting scope and metric/currency definitions | Existing SQL has no net freight margin or transit aggregation | [MAT-45 — Define acceptance gates and close the reporting scope gap](<https://linear.app/matthewspace/issue/MAT-45/define-acceptance-gates-and-close-the-reporting-scope-gap>); [MAT-77 — Clarify missing reporting metrics and currency semantics](<https://linear.app/matthewspace/issue/MAT-77/clarify-missing-reporting-metrics-and-currency-semantics>) |
| 4 | Diagnose analytics plans and evaluate changes against agreed workload | Historical 367.715 ms exceeds 200 ms target | [MAT-76 — Investigate and reduce analytics latency against the agreed target](<https://linear.app/matthewspace/issue/MAT-76/investigate-and-reduce-analytics-latency-against-the-agreed-target>) |
| 5 | Verify timezone, corrections and measured ingestion limits | Current preparation is in memory; snapshots are insert-only | [MAT-46 — Confirm source timezone, dataset provenance and correction policy](<https://linear.app/matthewspace/issue/MAT-46/confirm-source-timezone-dataset-provenance-and-correction-policy>); [MAT-69 — Define correction handling and scalable ingestion acceptance](<https://linear.app/matthewspace/issue/MAT-69/define-correction-handling-and-scalable-ingestion-acceptance>) |
| 6 | Verify scheduled backups and end-to-end restoration | Script availability is not operational recovery evidence | [MAT-87 — Verify scheduled backups and recovery objectives](<https://linear.app/matthewspace/issue/MAT-87/verify-scheduled-backups-and-recovery-objectives>) |
| 7 | Define monitoring, off-machine protection and trusted token operations | Current local mechanisms need an operating model | [MAT-88 — Define operational monitoring, retention and off-machine protection](<https://linear.app/matthewspace/issue/MAT-88/define-operational-monitoring-retention-and-off-machine-protection>); [MAT-64 — Define trusted token issuance and signing-key operations](<https://linear.app/matthewspace/issue/MAT-64/define-trusted-token-issuance-and-signing-key-operations>) |
| 8 | Create readable visuals and confirm contribution disclosure | Helps employers assess technical judgment and ownership | [MAT-90 — Create and review conceptual/logical/physical visual assets](<https://linear.app/matthewspace/issue/MAT-90/create-and-review-conceptuallogicalphysical-visual-assets>); [MAT-92 — Verify contribution disclosure and employer walkthrough](<https://linear.app/matthewspace/issue/MAT-92/verify-contribution-disclosure-and-employer-walkthrough>) |

FR = functional requirement. Recovery Point Objective (RPO) is tolerated data loss in time; target ≤1 hour. Recovery Time Objective (RTO) is tolerated service restoration time; target ≤10 minutes. Operational achievement remains \[TODO: verify\].

No payment gateway, inventory service, refund/chargeback system, complete settlement ledger, distributed ingestion or production deployment is claimed. Add such scope only after requirements justify it.

## 4. How to read the issue explanations

1. Open a milestone and its parent issue to understand the larger engineering problem.
2. Read the child explanations as a connected narrative: the observation, the reasoning, the implementation and its consequence.
3. Follow the source references to inspect the exact rule, schema or measurement behind the explanation.
4. Distinguish a description of existing behavior from a proposed investigation or operating policy.
5. For In Review topics, confirm that the explanation matches the code and evidence. For Todo topics, the necessary decision or verification remains outstanding.
6. Record the resulting review or actual evidence before changing an issue to Done. A historical report does not establish a current test or deployment result.
7. Accept a parent after its required topics are resolved; retain explicit decisions for deferred scope.

All twelve parents remain Todo. Thirty-four existing-implementation children remain In Review, and fifteen gap children remain Todo. These are review states, not reconstructed historical delivery dates.

## 5. Milestone map

| Milestone | Major parent issues |
| -- | -- |
| 01 — Planning and Scope | [MAT-32 — Planning and Requirements](<https://linear.app/matthewspace/issue/MAT-32/planning-and-requirements>) |
| 02 — Design and Architecture | [MAT-33 — Design and Architecture](<https://linear.app/matthewspace/issue/MAT-33/design-and-architecture>); [MAT-34 — Data Modeling](<https://linear.app/matthewspace/issue/MAT-34/data-modeling>) |
| 03 — Implementation | [MAT-35 — Database Schema and Migrations](<https://linear.app/matthewspace/issue/MAT-35/database-schema-and-migrations>); [MAT-36 — Database Roles and Credential Boundaries](<https://linear.app/matthewspace/issue/MAT-36/database-roles-and-credential-boundaries>); [MAT-37 — Python Ingestion and Data Quality](<https://linear.app/matthewspace/issue/MAT-37/python-ingestion-and-data-quality>); [MAT-38 — API and Transaction Implementation](<https://linear.app/matthewspace/issue/MAT-38/api-and-transaction-implementation>); [MAT-41 — Local Environment and Implementation Handoff](<https://linear.app/matthewspace/issue/MAT-41/local-environment-and-implementation-handoff>) |
| 04 — Verification and Performance | [MAT-39 — Analytics and Performance](<https://linear.app/matthewspace/issue/MAT-39/analytics-and-performance>); [MAT-40 — Testing and Verification Evidence](<https://linear.app/matthewspace/issue/MAT-40/testing-and-verification-evidence>) |
| 05 — Operations and Maintenance | [MAT-42 — Backup, Recovery and Maintenance](<https://linear.app/matthewspace/issue/MAT-42/backup-recovery-and-maintenance>) |
| 06 — Portfolio and Handoff | [MAT-43 — Documentation, Visuals and Portfolio Handoff](<https://linear.app/matthewspace/issue/MAT-43/documentation-visuals-and-portfolio-handoff>) |

## 6. Complete parent and child index

### <issue id="98769d44-3ca5-4486-b15c-156e79843492" href="https://linear.app/matthewspace/issue/MAT-32/planning-and-requirements">MAT-32</issue> — Planning and Requirements

Connect the portfolio objective to explicit scope, requirements, risks and acceptance.

Parent: [Planning and Requirements](<https://linear.app/matthewspace/issue/MAT-32/planning-and-requirements>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-44 — Review stakeholders, scope and requirements](<https://linear.app/matthewspace/issue/MAT-44/review-stakeholders-scope-and-requirements>) | In Review | Existing implementation walkthrough |
| [MAT-45 — Define acceptance gates and close the reporting scope gap](<https://linear.app/matthewspace/issue/MAT-45/define-acceptance-gates-and-close-the-reporting-scope-gap>) | Todo | Remaining verification/improvement |
| [MAT-46 — Confirm source timezone, dataset provenance and correction policy](<https://linear.app/matthewspace/issue/MAT-46/confirm-source-timezone-dataset-provenance-and-correction-policy>) | Todo | Remaining verification/improvement |
| [MAT-47 — Build the change-planning and risk review workflow](<https://linear.app/matthewspace/issue/MAT-47/build-the-change-planning-and-risk-review-workflow>) | In Review | Existing implementation walkthrough |

### <issue id="6056bd9e-274f-49c7-94d3-d0473124667c" href="https://linear.app/matthewspace/issue/MAT-33/design-and-architecture">MAT-33</issue> — Design and Architecture

Explain component responsibilities, trust boundaries and runtime flows.

Parent: [Design and Architecture](<https://linear.app/matthewspace/issue/MAT-33/design-and-architecture>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-48 — Map components and data movement](<https://linear.app/matthewspace/issue/MAT-48/map-components-and-data-movement>) | In Review | Existing implementation walkthrough |
| [MAT-49 — Explain transaction boundaries and concurrency](<https://linear.app/matthewspace/issue/MAT-49/explain-transaction-boundaries-and-concurrency>) | In Review | Existing implementation walkthrough |
| [MAT-50 — Explain API contracts and trust boundaries](<https://linear.app/matthewspace/issue/MAT-50/explain-api-contracts-and-trust-boundaries>) | In Review | Existing implementation walkthrough |
| [MAT-51 — Create the design decisions and change-impact review](<https://linear.app/matthewspace/issue/MAT-51/create-the-design-decisions-and-change-impact-review>) | In Review | Existing implementation walkthrough |

### <issue id="5d2964fe-5976-4f31-b602-a35091f8b53b" href="https://linear.app/matthewspace/issue/MAT-34/data-modeling">MAT-34</issue> — Data Modeling

Separate conceptual, logical and physical models and explain field-level semantics.

Parent: [Data Modeling](<https://linear.app/matthewspace/issue/MAT-34/data-modeling>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-52 — Conceptual Model](<https://linear.app/matthewspace/issue/MAT-52/conceptual-model>) | In Review | Existing implementation walkthrough |
| [MAT-53 — Logical Model](<https://linear.app/matthewspace/issue/MAT-53/logical-model>) | In Review | Existing implementation walkthrough |
| [MAT-54 — Physical Model](<https://linear.app/matthewspace/issue/MAT-54/physical-model>) | In Review | Existing implementation walkthrough |
| [MAT-55 — Explain normalization from 1NF to 3NF](<https://linear.app/matthewspace/issue/MAT-55/explain-normalization-from-1nf-to-3nf>) | In Review | Existing implementation walkthrough |
| [MAT-56 — Review the 55-column data dictionary and lineage](<https://linear.app/matthewspace/issue/MAT-56/review-the-55-column-data-dictionary-and-lineage>) | In Review | Existing implementation walkthrough |

### <issue id="ffc71b01-0ada-4177-80c6-429c0835dedc" href="https://linear.app/matthewspace/issue/MAT-35/database-schema-and-migrations">MAT-35</issue> — Database Schema and Migrations

Break down every migration and the migration runner into understandable responsibilities.

Parent: [Database Schema and Migrations](<https://linear.app/matthewspace/issue/MAT-35/database-schema-and-migrations>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-57 — Explain core schema and original procedure baseline](<https://linear.app/matthewspace/issue/MAT-57/explain-core-schema-and-original-procedure-baseline>) | In Review | Existing implementation walkthrough |
| [MAT-58 — Explain audit, liabilities and retention migration](<https://linear.app/matthewspace/issue/MAT-58/explain-audit-liabilities-and-retention-migration>) | In Review | Existing implementation walkthrough |
| [MAT-59 — Explain profile index and finite-money/audit guards](<https://linear.app/matthewspace/issue/MAT-59/explain-profile-index-and-finite-moneyaudit-guards>) | In Review | Existing implementation walkthrough |
| [MAT-60 — Review checksummed migration execution and legacy adoption](<https://linear.app/matthewspace/issue/MAT-60/review-checksummed-migration-execution-and-legacy-adoption>) | In Review | Existing implementation walkthrough |

### <issue id="4894aeb5-9479-4aaf-8178-83f097e54dfd" href="https://linear.app/matthewspace/issue/MAT-36/database-roles-and-credential-boundaries">MAT-36</issue> — Database Roles and Credential Boundaries

Explain role creation, login provisioning and restricted runtime access.

Parent: [Database Roles and Credential Boundaries](<https://linear.app/matthewspace/issue/MAT-36/database-roles-and-credential-boundaries>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-61 — Explain creation of the three NOLOGIN group roles](<https://linear.app/matthewspace/issue/MAT-61/explain-creation-of-the-three-nologin-group-roles>) | In Review | Existing implementation walkthrough |
| [MAT-62 — Explain grants, procedure execution and audit protection](<https://linear.app/matthewspace/issue/MAT-62/explain-grants-procedure-execution-and-audit-protection>) | In Review | Existing implementation walkthrough |
| [MAT-63 — Validate separate logins and remove exposed sample credentials](<https://linear.app/matthewspace/issue/MAT-63/validate-separate-logins-and-remove-exposed-sample-credentials>) | Todo | Remaining verification/improvement |
| [MAT-64 — Define trusted token issuance and signing-key operations](<https://linear.app/matthewspace/issue/MAT-64/define-trusted-token-issuance-and-signing-key-operations>) | Todo | Remaining verification/improvement |

### <issue id="7ad5b19a-5f1c-4618-ba04-083f5750b9cc" href="https://linear.app/matthewspace/issue/MAT-37/python-ingestion-and-data-quality">MAT-37</issue> — Python Ingestion and Data Quality

Explain preparation, canonical identity, rejection policy, durable audit and repeatable loading.

Parent: [Python Ingestion and Data Quality](<https://linear.app/matthewspace/issue/MAT-37/python-ingestion-and-data-quality>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-65 — Explain six-file input contracts and parsing](<https://linear.app/matthewspace/issue/MAT-65/explain-six-file-input-contracts-and-parsing>) | In Review | Existing implementation walkthrough |
| [MAT-66 — Explain canonical buyer identity and address selection](<https://linear.app/matthewspace/issue/MAT-66/explain-canonical-buyer-identity-and-address-selection>) | In Review | Existing implementation walkthrough |
| [MAT-67 — Explain exact-money reconciliation and whole-order quarantine](<https://linear.app/matthewspace/issue/MAT-67/explain-exact-money-reconciliation-and-whole-order-quarantine>) | In Review | Existing implementation walkthrough |
| [MAT-68 — Explain durable run audit and insert-only loading](<https://linear.app/matthewspace/issue/MAT-68/explain-durable-run-audit-and-insert-only-loading>) | In Review | Existing implementation walkthrough |
| [MAT-69 — Define correction handling and scalable ingestion acceptance](<https://linear.app/matthewspace/issue/MAT-69/define-correction-handling-and-scalable-ingestion-acceptance>) | Todo | Remaining verification/improvement |

### <issue id="0ec368b0-b855-4054-8cb5-82648e28b422" href="https://linear.app/matthewspace/issue/MAT-38/api-and-transaction-implementation">MAT-38</issue> — API and Transaction Implementation

Explain the major API files and their transaction responsibilities.

Parent: [API and Transaction Implementation](<https://linear.app/matthewspace/issue/MAT-38/api-and-transaction-implementation>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-70 — Explain configuration, connection pool and application lifecycle](<https://linear.app/matthewspace/issue/MAT-70/explain-configuration-connection-pool-and-application-lifecycle>) | In Review | Existing implementation walkthrough |
| [MAT-71 — Explain buyer authentication and request validation](<https://linear.app/matthewspace/issue/MAT-71/explain-buyer-authentication-and-request-validation>) | In Review | Existing implementation walkthrough |
| [MAT-72 — Explain atomic checkout with split allocations](<https://linear.app/matthewspace/issue/MAT-72/explain-atomic-checkout-with-split-allocations>) | In Review | Existing implementation walkthrough |
| [MAT-73 — Explain owner-authorized cancellation and retained history](<https://linear.app/matthewspace/issue/MAT-73/explain-owner-authorized-cancellation-and-retained-history>) | In Review | Existing implementation walkthrough |
| [MAT-74 — Explain buyer profile query and safe error responses](<https://linear.app/matthewspace/issue/MAT-74/explain-buyer-profile-query-and-safe-error-responses>) | In Review | Existing implementation walkthrough |

### <issue id="ad9192a7-1487-4f33-949b-a72a40805e56" href="https://linear.app/matthewspace/issue/MAT-39/analytics-and-performance">MAT-39</issue> — Analytics and Performance

Explain analytical semantics and turn the unmet target into measurable follow-up work.

Parent: [Analytics and Performance](<https://linear.app/matthewspace/issue/MAT-39/analytics-and-performance>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-75 — Explain seller analytics and historical measurements](<https://linear.app/matthewspace/issue/MAT-75/explain-seller-analytics-and-historical-measurements>) | In Review | Existing implementation walkthrough |
| [MAT-76 — Investigate and reduce analytics latency against the agreed target](<https://linear.app/matthewspace/issue/MAT-76/investigate-and-reduce-analytics-latency-against-the-agreed-target>) | Todo | Remaining verification/improvement |
| [MAT-77 — Clarify missing reporting metrics and currency semantics](<https://linear.app/matthewspace/issue/MAT-77/clarify-missing-reporting-metrics-and-currency-semantics>) | Todo | Remaining verification/improvement |

### <issue id="b1ef762f-9ef7-47c7-bb0e-8ab8fb267a2b" href="https://linear.app/matthewspace/issue/MAT-40/testing-and-verification-evidence">MAT-40</issue> — Testing and Verification Evidence

Break down the test layers, historical results and missing current acceptance evidence.

Parent: [Testing and Verification Evidence](<https://linear.app/matthewspace/issue/MAT-40/testing-and-verification-evidence>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-78 — Explain transformation and HTTP contract test coverage](<https://linear.app/matthewspace/issue/MAT-78/explain-transformation-and-http-contract-test-coverage>) | In Review | Existing implementation walkthrough |
| [MAT-79 — Explain real PostgreSQL atomicity, permissions and concurrency tests](<https://linear.app/matthewspace/issue/MAT-79/explain-real-postgresql-atomicity-permissions-and-concurrency-tests>) | In Review | Existing implementation walkthrough |
| [MAT-80 — Repeat the full suite and verify remote continuous integration](<https://linear.app/matthewspace/issue/MAT-80/repeat-the-full-suite-and-verify-remote-continuous-integration>) | Todo | Remaining verification/improvement |
| [MAT-81 — Review dependency warning and environment reproducibility](<https://linear.app/matthewspace/issue/MAT-81/review-dependency-warning-and-environment-reproducibility>) | Todo | Remaining verification/improvement |

### <issue id="2bbbe8bf-454c-4966-9270-49bae3c27b27" href="https://linear.app/matthewspace/issue/MAT-41/local-environment-and-implementation-handoff">MAT-41</issue> — Local Environment and Implementation Handoff

Explain how source becomes a working local service without inventing production deployment.

Parent: [Local Environment and Implementation Handoff](<https://linear.app/matthewspace/issue/MAT-41/local-environment-and-implementation-handoff>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-82 — Explain Compose, environment configuration and dependency setup](<https://linear.app/matthewspace/issue/MAT-82/explain-compose-environment-configuration-and-dependency-setup>) | In Review | Existing implementation walkthrough |
| [MAT-83 — Explain migration-to-load-to-API implementation flow](<https://linear.app/matthewspace/issue/MAT-83/explain-migration-to-load-to-api-implementation-flow>) | In Review | Existing implementation walkthrough |
| [MAT-84 — Reproduce clean setup and release compatibility checks](<https://linear.app/matthewspace/issue/MAT-84/reproduce-clean-setup-and-release-compatibility-checks>) | Todo | Remaining verification/improvement |

### <issue id="cf8e61ea-8d57-434e-be87-c8dc80254cd1" href="https://linear.app/matthewspace/issue/MAT-42/backup-recovery-and-maintenance">MAT-42</issue> — Backup, Recovery and Maintenance

Explain existing recovery tools and verify the operational gaps before claiming durability targets.

Parent: [Backup, Recovery and Maintenance](<https://linear.app/matthewspace/issue/MAT-42/backup-recovery-and-maintenance>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-85 — Explain logical backup and checksum/retention behavior](<https://linear.app/matthewspace/issue/MAT-85/explain-logical-backup-and-checksumretention-behavior>) | In Review | Existing implementation walkthrough |
| [MAT-86 — Explain empty-target restore and grant reapplication](<https://linear.app/matthewspace/issue/MAT-86/explain-empty-target-restore-and-grant-reapplication>) | In Review | Existing implementation walkthrough |
| [MAT-87 — Verify scheduled backups and recovery objectives](<https://linear.app/matthewspace/issue/MAT-87/verify-scheduled-backups-and-recovery-objectives>) | Todo | Remaining verification/improvement |
| [MAT-88 — Define operational monitoring, retention and off-machine protection](<https://linear.app/matthewspace/issue/MAT-88/define-operational-monitoring-retention-and-off-machine-protection>) | Todo | Remaining verification/improvement |

### <issue id="393db8b0-5752-4eff-abd5-d036f15fdb8a" href="https://linear.app/matthewspace/issue/MAT-43/documentation-visuals-and-portfolio-handoff">MAT-43</issue> — Documentation, Visuals and Portfolio Handoff

Make the implemented work understandable and defensible for employers and the project owner.

Parent: [Documentation, Visuals and Portfolio Handoff](<https://linear.app/matthewspace/issue/MAT-43/documentation-visuals-and-portfolio-handoff>).

| Child | Initial state | Type |
| -- | -- | -- |
| [MAT-89 — Review documentation coverage and source provenance](<https://linear.app/matthewspace/issue/MAT-89/review-documentation-coverage-and-source-provenance>) | In Review | Existing implementation walkthrough |
| [MAT-90 — Create and review conceptual/logical/physical visual assets](<https://linear.app/matthewspace/issue/MAT-90/create-and-review-conceptuallogicalphysical-visual-assets>) | Todo | Remaining verification/improvement |
| [MAT-91 — Create evidence charts and explain the SDLC pipelines](<https://linear.app/matthewspace/issue/MAT-91/create-evidence-charts-and-explain-the-sdlc-pipelines>) | Todo | Remaining verification/improvement |
| [MAT-92 — Verify contribution disclosure and employer walkthrough](<https://linear.app/matthewspace/issue/MAT-92/verify-contribution-disclosure-and-employer-walkthrough>) | Todo | Remaining verification/improvement |

## 7. Issue coverage by major file

| Files / artifacts | Parent |
| -- | -- |
| docs/01_business_requirements.md; docs/sdlc-2026-10-24/01-planning.md; docs/01_business_requirements.md FR-03; queries/seller_analytics.sql; olist_cleaner.py prepare_data/load_data; six data/raw inputs; docs/sdlc-2026-10-24/06-maintenance.md; requirements traceability | [MAT-32](<https://linear.app/matthewspace/issue/MAT-32/planning-and-requirements>) |
| olist_cleaner.py; app/; queries/; scripts/; docker-compose.yml; app/db.py; migrations/003_audit_and_contracts.sql; tests/test_postgres.py; app/auth.py; app/schemas/order.py; app/routers/; app/main.py; docs/02_technical_specification.md; docs/sdlc-2026-10-24/02-design.md | [MAT-33](<https://linear.app/matthewspace/issue/MAT-33/design-and-architecture>) |
| docs/sdlc-2026-10-24/03a-modeling-normalization.md section 2; migrations/001_init_schema.sql; migrations/003_audit_and_contracts.sql; 03A logical model; migrations/001–005; scripts/migrate.py; docs/schema.dbml; scripts/export_dbml.py; 03A normalization walkthrough; olist_cleaner.py identity mapping; docs/sdlc-2026-10-24/03b-data-dictionary.md; migrations; olist_cleaner.py | [MAT-34](<https://linear.app/matthewspace/issue/MAT-34/data-modeling>) |
| migrations/001_init_schema.sql; migrations/002_stored_procedures.sql; migrations/003_audit_and_contracts.sql; migrations/004_profile_index.sql; migrations/005_financial_and_audit_guards.sql; scripts/migrate.py; schema_migrations | [MAT-35](<https://linear.app/matthewspace/issue/MAT-35/database-schema-and-migrations>) |
| migrations/003_audit_and_contracts.sql; scripts/grants.sql; migrations/003 and 005; tests/test_postgres.py; app/config.py; .env.example; README.md; local setup guide; app/auth.py; scripts/dev_token.py | [MAT-36](<https://linear.app/matthewspace/issue/MAT-36/database-roles-and-credential-boundaries>) |
| olist_cleaner.py FILES/REQUIRED/prepare_data; tests/conftest.py; olist_cleaner.py prepare_data/load_data; tests/test_cleaner.py; olist_cleaner.py money/prepare_data; tests/test_cleaner.py; olist_cleaner.py write_audit/load_data; full_ingestion.json; full_rerun.json; olist_cleaner.py in-memory prepare_data and insert-only conflict policy | [MAT-37](<https://linear.app/matthewspace/issue/MAT-37/python-ingestion-and-data-quality>) |
| app/config.py; app/db.py; app/main.py; docker-compose.yml; app/auth.py; app/schemas/order.py; app/middleware.py; app/routers/orders.py checkout; sp_place_order; tests/test_postgres.py; app/routers/orders.py cancel; sp_cancel_order; audit triggers; app/routers/profiles.py; queries/customer_profile.sql; app/main.py | [MAT-38](<https://linear.app/matthewspace/issue/MAT-38/api-and-transaction-implementation>) |
| queries/seller_analytics.sql; scripts/benchmark.py; analytics_comparison.json; benchmarks.json; queries/seller_analytics.sql; scripts/benchmark.py; NFR-02; FR-03; seller_analytics.sql; data dictionary | [MAT-39](<https://linear.app/matthewspace/issue/MAT-39/analytics-and-performance>) |
| tests/conftest.py; tests/test_cleaner.py; tests/test_api.py; test_cleaner.py; pytest.ini; tests/test_postgres.py; tests/verify_transactions.sql; .github/workflows/tests.yml; tests.xml; prior sandbox test notes; requirements\*.txt; .github/workflows/tests.yml; prior Starlette/httpx warning | [MAT-40](<https://linear.app/matthewspace/issue/MAT-40/testing-and-verification-evidence>) |
| docker-compose.yml; .env.example; requirements\*.txt; setup page; scripts/migrate.py; olist_cleaner.py; scripts/serve.py; scripts/dev_token.py; 05 implementation guide; app contracts; migration runner | [MAT-41](<https://linear.app/matthewspace/issue/MAT-41/local-environment-and-implementation-handoff>) |
| scripts/backup.ps1; recovery.json; scripts/restore.ps1; scripts/grants.sql; recovery.json; scripts/register_backup_task.ps1; scripts/backup.ps1; NFR-06; /health; /ready; ingestion summaries; local backup scripts | [MAT-42](<https://linear.app/matthewspace/issue/MAT-42/backup-recovery-and-maintenance>) |
| docs/sdlc-2026-10-24/; docs/verification/2026-10-23/; scripts/build_change_pdf.py; 03A models; docs/schema.dbml; scripts/export_dbml.py; 07 guide; 07 guide chart tables; analytics_comparison.json; full_ingestion.json; new process-flow document; Git history; OpenAI-assisted project documentation; 07 guide | [MAT-43](<https://linear.app/matthewspace/issue/MAT-43/documentation-visuals-and-portfolio-handoff>) |

Small package initializer files are grouped with their component; they do not need artificial milestones. Archived SQL is a superseded reference, not the active ingestion pipeline. Detailed commands and expected outputs remain in pages 05/06; no new setup execution is asserted here.

## 8. Portfolio explanation

Explain the problem → model/grain → integrity policy → transactional implementation → dated evidence → unresolved target → next verification. “OpenAI Assisted” describes assistance with development/documentation; no runtime OpenAI API feature is present in the reviewed code. Exact contribution split and external diagram-board access are \[TODO: verify\].

## 9. Narrative engineering explanations

The 61 issue descriptions now explain the engineering rationale in connected prose rather than generic task templates. They trace observations to decisions and consequences using current source artifacts. This is a source-based explanation, not a claim about undocumented personal thoughts or design meetings.

The normalization explanation starts with a conceptual Unnormalized Form (UNF) envelope and follows First, Second and Third Normal Form. Its intermediate relations are analytical examples, not materialized migration stages. Dependency analysis explains structural anomalies; workload claims still require measurement.
