# OLISTCORE — Engineering Issue Narratives

Revised October 27, 2026 (Asia/Manila). Source baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`.

These explanations derive engineering rationale from the current implementation. They are not records of undocumented personal thoughts, approvals or intermediate schema executions. Proposed work remains distinct from existing behavior. All 61 issue descriptions were read back after saving; relationships, milestones and states were preserved.

## MAT-32 — Planning and Requirements

[Open in Linear](https://linear.app/matthewspace/issue/MAT-32/planning-and-requirements) · State: Todo · Major issue

#### 1. Establishing the problem before selecting tools

The starting point is the information in the marketplace files: a customer can appear under different transaction tokens, an order can contain several sellers, and its value can be divided across payment records. Those relationships make identity, reconciliation and reliable reporting the central problems.

The portfolio objective adds a second requirement. An employer must be able to inspect how those problems were handled and reproduce the evidence. A working script alone does not explain whether rejected records, repeated loads or failed transactions were considered.

#### 2. Turning the problem into bounded requirements

The business requirements separate behavior from quality targets. Atomic checkout, buyer identity and cancellation are functional concerns. Query latency, precision and recovery are acceptance concerns. This distinction matters because a feature can exist while its performance or operational target remains unmet.

Scope also needs boundaries. Allocated freight is available; net freight margin requires cost semantics that are not implemented. Treating the two as equivalent would make the requirements stronger than the system.

#### 3. Connecting planning to the smaller decisions

The children examine stakeholders, acceptance definitions, source policies and change risk. Together they explain what the system is intended to do, which assumptions affect correctness, and what evidence would justify accepting the result. They do not claim that every requirement has already passed.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/01-planning-scope-requirements-and-acceptance-cc41d9da2691).

#### Further explanations

- [Review stakeholders, scope and requirements](https://linear.app/matthewspace/issue/MAT-44/review-stakeholders-scope-and-requirements)
- [Define acceptance gates and close the reporting scope gap](https://linear.app/matthewspace/issue/MAT-45/define-acceptance-gates-and-close-the-reporting-scope-gap)
- [Confirm source timezone, dataset provenance and correction policy](https://linear.app/matthewspace/issue/MAT-46/confirm-source-timezone-dataset-provenance-and-correction-policy)
- [Build the change-planning and risk review workflow](https://linear.app/matthewspace/issue/MAT-47/build-the-change-planning-and-risk-review-workflow)

## MAT-33 — Design and Architecture

[Open in Linear](https://linear.app/matthewspace/issue/MAT-33/design-and-architecture) · State: Todo · Major issue

#### 1. Separating responsibilities around failure

A malformed historical record and an invalid checkout request require different handling. Historical ingestion needs a reviewable quarantine. An online request needs a bounded response and a transaction that leaves no partial order.

This difference explains the component boundaries. Python prepares historical data, FastAPI validates requests, PostgreSQL enforces relationships and transactions, and separate scripts handle recovery.

#### 2. Making the boundaries explicit

Each boundary needs a contract: which identity is trusted, which values are accepted, where a transaction commits, and which account may write. Without those contracts, a correct-looking diagram can hide conflicting behavior between an endpoint and its stored procedure.

The architecture therefore follows the data through both success and failure. The cancellation path includes ownership and row locking; the import path includes validation, audit persistence and an advisory lock.

#### 3. Reading the architecture through its decisions

The children cover component flow, transaction behavior, security/application programming interface (API) contracts and design tradeoffs. Read them as connected explanations of the current implementation. Proposed design-review gates remain an operating guide, not a record of historical approvals.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

#### Further explanations

- [Map components and data movement](https://linear.app/matthewspace/issue/MAT-48/map-components-and-data-movement)
- [Explain transaction boundaries and concurrency](https://linear.app/matthewspace/issue/MAT-49/explain-transaction-boundaries-and-concurrency)
- [Explain API contracts and trust boundaries](https://linear.app/matthewspace/issue/MAT-50/explain-api-contracts-and-trust-boundaries)
- [Create the design decisions and change-impact review](https://linear.app/matthewspace/issue/MAT-51/create-the-design-decisions-and-change-impact-review)

## MAT-34 — Data Modeling

[Open in Linear](https://linear.app/matthewspace/issue/MAT-34/data-modeling) · State: Todo · Major issue

#### 1. Finding the facts that belong together

The raw files describe related facts at different levels. Customer attributes describe a buyer, order dates describe a purchase, item prices describe a numbered line, and payment amounts describe a numbered allocation. Combining those levels without identifying their meaning creates repeated attributes and misleading totals.

Data modeling begins by asking what one record represents. That question comes before choosing a PostgreSQL type or drawing an index.

#### 2. Moving from business meaning to storage

The conceptual model names the business concepts. The logical model assigns attributes, keys and relationship cardinalities. The physical model then expresses those decisions as PostgreSQL tables, constraints, indexes and triggers.

Normalization supports this progression by identifying which facts depend on an order, a complete item/payment key, or a separate master entity. The dictionary completes the explanation by defining each field rather than relying on its name.

#### 3. Scope of the modeling explanation

The five children cover Conceptual, Logical, Physical, 1NF–3NF and the 55-column dictionary. The intermediate UNF/1NF/2NF descriptions are analytical models of the existing fields. The repository does not materialize them as successive database schemas.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

#### Further explanations

- [Conceptual Model](https://linear.app/matthewspace/issue/MAT-52/conceptual-model)
- [Logical Model](https://linear.app/matthewspace/issue/MAT-53/logical-model)
- [Physical Model](https://linear.app/matthewspace/issue/MAT-54/physical-model)
- [Explain normalization from 1NF to 3NF](https://linear.app/matthewspace/issue/MAT-55/explain-normalization-from-1nf-to-3nf)
- [Review the 55-column data dictionary and lineage](https://linear.app/matthewspace/issue/MAT-56/review-the-55-column-data-dictionary-and-lineage)

## MAT-35 — Database Schema and Migrations

[Open in Linear](https://linear.app/matthewspace/issue/MAT-35/database-schema-and-migrations) · State: Todo · Major issue

#### 1. Treating the schema as an evolving contract

A database definition is more than a list of tables. Once data exists, changing deletion rules, procedures or privileges can alter what the application is allowed to do. The migration history makes those changes inspectable.

The baseline creates the six core tables and original procedures. Later migrations add retained order history, status events, demonstration liabilities, a profile access path and tighter money/audit guards.

#### 2. Keeping application behavior aligned with database behavior

Reading only the original procedure file would describe an older contract. The final behavior comes from applying the forward migrations in order. That is why the migration runner records file checksums and rejects an applied file whose bytes have changed.

Legacy adoption is different from ordinary execution. It records an operator's assertion about existing baseline objects; it does not discover whether an unknown schema is compatible.

#### 3. How the children explain the progression

The children separate the original schema, lifecycle/retention changes, later guards and runner behavior. Their purpose is to show what each change contributes and how it affects deployment. No destructive rollback or unverified legacy adoption is implied.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

#### Further explanations

- [Explain core schema and original procedure baseline](https://linear.app/matthewspace/issue/MAT-57/explain-core-schema-and-original-procedure-baseline)
- [Explain audit, liabilities and retention migration](https://linear.app/matthewspace/issue/MAT-58/explain-audit-liabilities-and-retention-migration)
- [Explain profile index and finite-money/audit guards](https://linear.app/matthewspace/issue/MAT-59/explain-profile-index-and-finite-moneyaudit-guards)
- [Review checksummed migration execution and legacy adoption](https://linear.app/matthewspace/issue/MAT-60/review-checksummed-migration-execution-and-legacy-adoption)

## MAT-36 — Database Roles and Credential Boundaries

[Open in Linear](https://linear.app/matthewspace/issue/MAT-36/database-roles-and-credential-boundaries) · State: Todo · Major issue

#### 1. Starting with the consequences of credential misuse

The application programming interface (API), importer and analyst do not need the same powers. Giving every process an administrator login would allow a reporting or request-handling mistake to modify schema or financial history.

The role design therefore groups permissions by responsibility. Runtime application calls use approved procedures, ingestion inserts accepted historical snapshots, and analysts read.

#### 2. Separating permission definitions from accounts

The three group roles are NOLOGIN roles: they hold privileges but are not connection accounts. Separate LOGIN accounts receive membership. This distinction allows credentials to be managed independently from the permission model.

The procedure boundary also matters. SECURITY DEFINER functions/procedures can act with owner privileges, so their inputs, execution grants and fixed search path need careful explanation. HTTP buyer checks do not become database row-level security simply because roles exist.

#### 3. What still needs operating evidence

The children explain role creation and grants, then address login validation, exposed sample credentials and trusted token operations. Those latter outcomes remain pending. Credential rotation and production identity arrangements must not be inferred from configuration examples.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

#### Further explanations

- [Explain creation of the three NOLOGIN group roles](https://linear.app/matthewspace/issue/MAT-61/explain-creation-of-the-three-nologin-group-roles)
- [Explain grants, procedure execution and audit protection](https://linear.app/matthewspace/issue/MAT-62/explain-grants-procedure-execution-and-audit-protection)
- [Validate separate logins and remove exposed sample credentials](https://linear.app/matthewspace/issue/MAT-63/validate-separate-logins-and-remove-exposed-sample-credentials)
- [Define trusted token issuance and signing-key operations](https://linear.app/matthewspace/issue/MAT-64/define-trusted-token-issuance-and-signing-key-operations)

## MAT-37 — Python Ingestion and Data Quality

[Open in Linear](https://linear.app/matthewspace/issue/MAT-37/python-ingestion-and-data-quality) · State: Todo · Major issue

#### 1. Deciding what it means to accept an order

Loading a row successfully is not enough if the resulting order has missing payments or an invalid child reference. The meaningful unit of financial acceptance is the complete order and its related lines/allocations.

This leads to validation before loading. The pipeline preserves source strings, resolves buyer identity, parses dates and money, and reconciles the two financial sides.

#### 2. Preserving rejected evidence and stable snapshots

When a child invalidates an order, the pipeline removes the whole order from accepted financial records and preserves explanatory events. It does not change amounts to manufacture equality.

Accepted data is loaded in one transaction. On reruns, existing snapshots are skipped and stored buyer identifiers are reused. This protects repeatability, but it also means source corrections are not automatically applied.

#### 3. The decisions explored below

The children explain input contracts, buyer/address resolution, reconciliation/quarantine and durable loading. A separate improvement issue covers correction policy and measured ingestion limits. In-memory preparation is the current implementation; distributed or chunked processing is not claimed.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

#### Further explanations

- [Explain six-file input contracts and parsing](https://linear.app/matthewspace/issue/MAT-65/explain-six-file-input-contracts-and-parsing)
- [Explain canonical buyer identity and address selection](https://linear.app/matthewspace/issue/MAT-66/explain-canonical-buyer-identity-and-address-selection)
- [Explain exact-money reconciliation and whole-order quarantine](https://linear.app/matthewspace/issue/MAT-67/explain-exact-money-reconciliation-and-whole-order-quarantine)
- [Explain durable run audit and insert-only loading](https://linear.app/matthewspace/issue/MAT-68/explain-durable-run-audit-and-insert-only-loading)
- [Define correction handling and scalable ingestion acceptance](https://linear.app/matthewspace/issue/MAT-69/define-correction-handling-and-scalable-ingestion-acceptance)

## MAT-38 — API and Transaction Implementation

[Open in Linear](https://linear.app/matthewspace/issue/MAT-38/api-and-transaction-implementation) · State: Todo · Major issue

#### 1. Turning data rules into request contracts

An endpoint should not accept a buyer identity merely because it appears in a request body. It should also reject invalid amounts and duplicate sequences before attempting database work. These concerns shape the application programming interface (API) boundary.

FastAPI combines token verification, typed request models, body limits and ownership checks. PostgreSQL remains responsible for transactional writes and relational integrity.

#### 2. Following the transaction to completion

Checkout delegates to a procedure that checks references and exact totals before creating the order and its children. Cancellation checks ownership, locks the order, validates its state and preserves allocation history.

The connection context is the outer transaction boundary. A procedure returning the word COMMITTED is not itself proof that the outer commit has already occurred.

#### 3. Explaining the implementation by responsibility

The children separate configuration/lifecycle, authentication/validation, checkout, cancellation and profiles/error handling. This makes the request path understandable without suggesting a login service, payment processor or refund integration that is absent from the code.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

#### Further explanations

- [Explain configuration, connection pool and application lifecycle](https://linear.app/matthewspace/issue/MAT-70/explain-configuration-connection-pool-and-application-lifecycle)
- [Explain buyer authentication and request validation](https://linear.app/matthewspace/issue/MAT-71/explain-buyer-authentication-and-request-validation)
- [Explain atomic checkout with split allocations](https://linear.app/matthewspace/issue/MAT-72/explain-atomic-checkout-with-split-allocations)
- [Explain owner-authorized cancellation and retained history](https://linear.app/matthewspace/issue/MAT-73/explain-owner-authorized-cancellation-and-retained-history)
- [Explain buyer profile query and safe error responses](https://linear.app/matthewspace/issue/MAT-74/explain-buyer-profile-query-and-safe-error-responses)

## MAT-39 — Analytics and Performance

[Open in Linear](https://linear.app/matthewspace/issue/MAT-39/analytics-and-performance) · State: Todo · Major issue

#### 1. Defining the number before optimizing the query

A seller report needs a precise meaning for revenue-like values. In this implementation, GMV is the sum of eligible item prices, while allocated freight is a separate sum. Neither is a claim about net freight margin or settled cash.

The joins must also respect grain. Several items and several payment rows on the same order can multiply one another if joined directly.

#### 2. Measuring a correct result

The seller query deduplicates payment order keys before aggregation. The benchmark then records repeated database execution plans and timing samples. Correctness and measurement are separate concerns: a faster plan is unacceptable if it changes the totals.

The paired historical comparison improved P95 from 545.986 to 367.715 ms, but the 200 ms target remains unmet. P95 means the 95th percentile of the samples; these are database timings, not end-to-end application programming interface (API) response times.

#### 3. The remaining analytical decisions

The children explain query semantics and dated results, investigate the performance gap, and resolve missing metric/currency definitions. No unindexed baseline, completed optimization or new reporting feature is asserted.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

#### Further explanations

- [Explain seller analytics and historical measurements](https://linear.app/matthewspace/issue/MAT-75/explain-seller-analytics-and-historical-measurements)
- [Investigate and reduce analytics latency against the agreed target](https://linear.app/matthewspace/issue/MAT-76/investigate-and-reduce-analytics-latency-against-the-agreed-target)
- [Clarify missing reporting metrics and currency semantics](https://linear.app/matthewspace/issue/MAT-77/clarify-missing-reporting-metrics-and-currency-semantics)

## MAT-40 — Testing and Verification Evidence

[Open in Linear](https://linear.app/matthewspace/issue/MAT-40/testing-and-verification-evidence) · State: Todo · Major issue

#### 1. Choosing evidence that matches the claim

A transformation test can prove how a dirty value is handled without proving that a database transaction rolls back. A mocked endpoint test can check a response contract without proving permissions on a real PostgreSQL connection.

The test design therefore uses several layers. Each layer addresses a different source of failure.

#### 2. Combining isolated and integrated checks

CSV fixtures make transformation cases small and repeatable. HTTP tests isolate identity, validation and error behavior. PostgreSQL tests exercise migrations, procedures, privileges, real application/database flow and concurrency.

Historical reports contain useful results, but their date and environment remain part of the evidence. They cannot establish that a new environment or remote CI run has passed.

#### 3. Reading the open verification work

The children explain the existing test layers and define the missing full-suite/remote-CI evidence and dependency review. The October 23 full-suite result and October 24 targeted result remain historical. This issue group does not represent a fresh execution of either suite.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

#### Further explanations

- [Explain transformation and HTTP contract test coverage](https://linear.app/matthewspace/issue/MAT-78/explain-transformation-and-http-contract-test-coverage)
- [Explain real PostgreSQL atomicity, permissions and concurrency tests](https://linear.app/matthewspace/issue/MAT-79/explain-real-postgresql-atomicity-permissions-and-concurrency-tests)
- [Repeat the full suite and verify remote continuous integration](https://linear.app/matthewspace/issue/MAT-80/repeat-the-full-suite-and-verify-remote-continuous-integration)
- [Review dependency warning and environment reproducibility](https://linear.app/matthewspace/issue/MAT-81/review-dependency-warning-and-environment-reproducibility)

## MAT-41 — Local Environment and Implementation Handoff

[Open in Linear](https://linear.app/matthewspace/issue/MAT-41/local-environment-and-implementation-handoff) · State: Todo · Major issue

#### 1. Making setup reproducible without hiding state

A new PostgreSQL volume and an existing database are different starting conditions. Environment values can configure a fresh container, but they do not rotate a password already stored by PostgreSQL.

The local implementation guide separates those cases. It keeps migration, ingestion and application programming interface (API) credentials distinct and shows commands with expected results.

#### 2. Connecting setup stages in the correct order

Dependencies and configuration precede database migration. Migration establishes the schema/group roles before login memberships are provisioned. Source validation and quarantine review precede loading. The API is started only after its required database access exists.

That sequence explains why a quick-start command list is not enough on its own. Every stage produces a condition needed by the next one.

#### 3. What the handoff must demonstrate

The children cover Compose/dependencies, the migration-to-API flow and an outstanding clean-environment reproduction. Readiness and authenticated operations must be observed before setup is accepted. No production deployment is claimed.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/05-implementation-reproducible-local-setup-and-demo-4b1018dda5e8).

#### Further explanations

- [Explain Compose, environment configuration and dependency setup](https://linear.app/matthewspace/issue/MAT-82/explain-compose-environment-configuration-and-dependency-setup)
- [Explain migration-to-load-to-API implementation flow](https://linear.app/matthewspace/issue/MAT-83/explain-migration-to-load-to-api-implementation-flow)
- [Reproduce clean setup and release compatibility checks](https://linear.app/matthewspace/issue/MAT-84/reproduce-clean-setup-and-release-compatibility-checks)

## MAT-42 — Backup, Recovery and Maintenance

[Open in Linear](https://linear.app/matthewspace/issue/MAT-42/backup-recovery-and-maintenance) · State: Todo · Major issue

#### 1. Distinguishing a backup file from recoverability

A completed dump is useful only if it can restore the required data and permissions within an acceptable operating process. File existence alone does not show that a service can recover.

The supplied scripts address part of that process: archive creation/validation, checksums, retention and restoration into a target with no public tables.

#### 2. Accounting for what a logical dump omits

A logical database dump does not carry cluster LOGIN passwords or the complete host configuration. The restore also omits ownership/privileges deliberately, so required roles must exist and grants must be reapplied.

The historical drill measured local database creation, restoration and verification. It excluded new-host provisioning and service cutover. Treating its 12.534 seconds as a universal production recovery time would remove important work from the measurement.

#### 3. From tools to operations

The children explain backup and restoration mechanics, then address scheduler verification, recovery targets, monitoring and off-machine protection. Supplied scripts are existing capabilities; verified unattended operation remains a separate outcome.

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

#### Further explanations

- [Explain logical backup and checksum/retention behavior](https://linear.app/matthewspace/issue/MAT-85/explain-logical-backup-and-checksumretention-behavior)
- [Explain empty-target restore and grant reapplication](https://linear.app/matthewspace/issue/MAT-86/explain-empty-target-restore-and-grant-reapplication)
- [Verify scheduled backups and recovery objectives](https://linear.app/matthewspace/issue/MAT-87/verify-scheduled-backups-and-recovery-objectives)
- [Define operational monitoring, retention and off-machine protection](https://linear.app/matthewspace/issue/MAT-88/define-operational-monitoring-retention-and-off-machine-protection)

## MAT-43 — Documentation, Visuals and Portfolio Handoff

[Open in Linear](https://linear.app/matthewspace/issue/MAT-43/documentation-visuals-and-portfolio-handoff) · State: Todo · Major issue

#### 1. Making the technical work inspectable

An employer needs more than a list of technologies. The portfolio should connect a concrete source-data problem to a model, a rule in code, and evidence that the rule behaves as described.

The documentation organizes those connections for different readers. Models explain structure, the dictionary defines fields, implementation notes explain behavior, and dated reports establish measured results.

#### 2. Choosing visuals that clarify the explanation

Conceptual, logical and physical diagrams answer different questions. Combining them into one crowded figure makes those distinctions harder to follow. Performance charts also need units, dates and targets so an improvement is not mistaken for an accepted service guarantee.

The existing text/Database Markup Language (DBML) sources support those visuals, but they are not evidence that native Miro or dbdiagram artifacts have already been created.

#### 3. Completing an honest handoff

The children cover documentation provenance, visual creation, evidence charts/process flows and contribution disclosure. The final walkthrough should show both engineering judgment and unresolved limitations. Personal and OpenAI contribution details remain [TODO: verify].

**Source basis:** Current schema, component code, and the linked project documentation.

[Related project explanation](https://linear.app/matthewspace/document/07-final-guide-portfolio-dbdiagram-miro-and-documentation-upkeep-dabb5195eda3).

#### Further explanations

- [Review documentation coverage and source provenance](https://linear.app/matthewspace/issue/MAT-89/review-documentation-coverage-and-source-provenance)
- [Create and review conceptual/logical/physical visual assets](https://linear.app/matthewspace/issue/MAT-90/create-and-review-conceptuallogicalphysical-visual-assets)
- [Create evidence charts and explain the SDLC pipelines](https://linear.app/matthewspace/issue/MAT-91/create-evidence-charts-and-explain-the-sdlc-pipelines)
- [Verify contribution disclosure and employer walkthrough](https://linear.app/matthewspace/issue/MAT-92/verify-contribution-disclosure-and-employer-walkthrough)

## MAT-44 — Review stakeholders, scope and requirements

[Open in Linear](https://linear.app/matthewspace/issue/MAT-44/review-stakeholders-scope-and-requirements) · State: In Review · Parent: MAT-32

#### 1. Identifying the decision each reader needs to make

The same project serves three readers. A recruiter needs to understand its relevance to Data Engineering. An employer needs to inspect correctness and design judgment. The owner needs to reproduce and maintain the system.

Those needs suggest different levels of explanation, not different technical claims. The overview can be brief, while the implementation references and evidence remain available for deeper inspection.

#### 2. Deriving the scope from the actual problems

The source files expose buyer-token duplication, cross-file references and split-payment reconciliation. The requirements focus on those problems through canonical identity, relational constraints, atomic checkout and traceable cancellation.

Inventory, payment processing and refunds do not follow automatically from an e-commerce dataset. Keeping them outside the implemented scope makes the project easier to assess and prevents unsupported business claims.

#### 3. What the requirement mapping establishes

A requirement becomes useful when a reader can find its implementing file and its validation evidence. The traceability table provides that connection. It also reveals mismatches, such as reporting requirements that exceed the current seller query.

**Source basis:** docs/01_business_requirements.md; docs/sdlc-2026-10-24/01-planning.md.

[Related project explanation](https://linear.app/matthewspace/document/01-planning-scope-requirements-and-acceptance-cc41d9da2691).

## MAT-45 — Define acceptance gates and close the reporting scope gap

[Open in Linear](https://linear.app/matthewspace/issue/MAT-45/define-acceptance-gates-and-close-the-reporting-scope-gap) · State: Todo · Parent: MAT-32

#### 1. Recognizing a requirement that exceeds its implementation

FR-03, the seller-reporting functional requirement, includes net freight margins and transit-time aggregation. The implemented query returns monthly GMV, order counts and allocated freight. Freight allocated to an order is not margin because the necessary cost interpretation is missing.

This is a scope decision before it is a Structured Query Language (SQL) task.

#### 2. Choosing between narrowing and extending the requirement

One option is to align the requirement with the report that exists. Another is to define the missing cost and time semantics, then implement additional metrics separately. The correct choice depends on the portfolio objective and available evidence; silently treating the current output as complete would avoid that decision.

Acceptance also needs a named workload and a timing boundary. Database execution time and HTTP response time are different measurements.

#### 3. The decision this issue should produce

The outcome is a recorded scope decision, precise metric definitions and a reproducible acceptance condition. Until those exist, missing metrics remain unimplemented and the analytical performance target remains unaccepted. The decision itself is [TODO: verify].

**Source basis:** docs/01_business_requirements.md FR-03; queries/seller_analytics.sql.

[Related project explanation](https://linear.app/matthewspace/document/01-planning-scope-requirements-and-acceptance-cc41d9da2691).

## MAT-46 — Confirm source timezone, dataset provenance and correction policy

[Open in Linear](https://linear.app/matthewspace/issue/MAT-46/confirm-source-timezone-dataset-provenance-and-correction-policy) · State: Todo · Parent: MAT-32

#### 1. Finding assumptions that change the meaning of the data

A timestamp without an offset does not identify an instant until a timezone is assigned. The cleaner currently interprets naive source timestamps using America/Sao_Paulo and converts them to UTC, or Coordinated Universal Time. That is an explicit policy, not proof of the dataset's original timezone.

Dataset provenance and usage terms also need confirmation before the portfolio presents acquisition or sharing as settled.

#### 2. Separating rerun behavior from correction behavior

The loader preserves existing snapshots. Repeating unchanged files therefore avoids duplicate inserts, but changing a source record does not automatically correct its stored version.

This creates a policy question: which changes are legitimate corrections, who reviews them, and what history must remain? Updating rows indiscriminately would weaken the reproducibility that insert-only loading currently provides.

#### 3. Resolving the policy before changing the loader

This issue should establish verified source/timezone information and a documented correction/quarantine review process. It does not implement automatic correction. Source assumptions and dataset rights remain [TODO: verify].

**Source basis:** olist_cleaner.py prepare_data/load_data; six data/raw inputs.

[Related project explanation](https://linear.app/matthewspace/document/01-planning-scope-requirements-and-acceptance-cc41d9da2691).

## MAT-47 — Build the change-planning and risk review workflow

[Open in Linear](https://linear.app/matthewspace/issue/MAT-47/build-the-change-planning-and-risk-review-workflow) · State: In Review · Parent: MAT-32

#### 1. Making a change understandable before making it larger

A request such as “improve ingestion” does not identify the failure being addressed. A useful change description states which requirement is affected, what should be different, and how the result will be observed.

That framing makes it easier to distinguish a data-policy decision from a code defect or a performance investigation.

#### 2. Following the impact across components

A buyer-identity change can affect preparation, stored references and application programming interface (API) ownership. A monetary change can affect request validation, procedure checks and reconciliation. Looking only at the edited file would miss those consequences.

The documented workflow therefore connects requirement, acceptance, design impact, implementation and evidence. Its value comes from keeping these artifacts consistent.

#### 3. Applying the workflow without inventing history

The maintenance guide provides the proposed change-review sequence. The current issue hierarchy makes each part inspectable. These are operating instructions for future changes and reviews; the repository does not prove that historical approvals followed this exact sequence.

**Source basis:** docs/sdlc-2026-10-24/06-maintenance.md; requirements traceability.

[Related project explanation](https://linear.app/matthewspace/document/01-planning-scope-requirements-and-acceptance-cc41d9da2691).

## MAT-48 — Map components and data movement

[Open in Linear](https://linear.app/matthewspace/issue/MAT-48/map-components-and-data-movement) · State: In Review · Parent: MAT-33

#### 1. Tracing where data changes responsibility

The historical data path begins with CSV files. Python prepares and validates them, writes quarantine evidence, and loads accepted records. The request path begins with an authenticated HTTP call and reaches PostgreSQL through a connection pool.

These paths share a database but solve different problems. Import rejection needs durable review records; request rejection needs a bounded response and no partial transaction.

#### 2. Drawing the architecture from those boundaries

A useful component diagram labels the arrows with what moves across them: raw records, accepted snapshots, validated requests, Structured Query Language (SQL) results or backup archives. This is more informative than listing technologies in disconnected boxes.

The backup archive and restoration target also remain separate destinations. A copy of the working database is not the same thing as a restored service.

#### 3. Keeping the map faithful to the code

The component sources are the cleaner, app, query and operations directories. No scheduler-driven ingestion, streaming broker or cloud storage path appears in the reviewed runtime. Such components should not be added to the diagram simply because they are common in Data Engineering.

**Source basis:** olist_cleaner.py; app/; queries/; scripts/; docker-compose.yml.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-49 — Explain transaction boundaries and concurrency

[Open in Linear](https://linear.app/matthewspace/issue/MAT-49/explain-transaction-boundaries-and-concurrency) · State: In Review · Parent: MAT-33

#### 1. Identifying the unit that must succeed together

An order header without its lines or allocations would be an incomplete checkout. The transaction boundary therefore needs to include the related writes, not just each individual INSERT.

The application acquires a pooled connection, calls the procedure and leaves the context successfully before the transaction commits. An exception prevents that successful outcome and causes rollback.

#### 2. Applying locks to the conflict being prevented

Cancellation uses a row lock because two callers must not independently decide the state of the same order. Imports use an advisory transaction lock because overlapping import runs should not race through snapshot insertion.

Those locks protect different operations. The import lock does not serialize ordinary checkout.

#### 3. Explaining concurrency without overstating it

The real PostgreSQL tests exercise row locking and no dirty reads under the tested conditions. READ COMMITTED describes the isolation behavior; it does not promise zero waiting or deadlocks. The procedure's COMMITTED output is an application value, while final durability still depends on the outer commit.

**Source basis:** app/db.py; migrations/003_audit_and_contracts.sql; tests/test_postgres.py.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-50 — Explain API contracts and trust boundaries

[Open in Linear](https://linear.app/matthewspace/issue/MAT-50/explain-api-contracts-and-trust-boundaries) · State: In Review · Parent: MAT-33

#### 1. Distinguishing an asserted identity from a trusted identity

A buyer Universally Unique Identifier (UUID) in a request body is an assertion made by the caller. A signed token supplies a separately verified subject. The checkout route compares the two so a caller cannot choose another buyer merely by changing user_id.

For profiles and cancellation, the requested record must also belong to the authenticated buyer.

#### 2. Defining the boundary in layers

JWT, or JSON Web Token, verification checks the signature, expiry, issuer, audience and UUID subject. Request models then reject invalid money, sequence bounds, duplicate sequences and unexpected fields. PostgreSQL performs relational and transactional checks.

These layers address different failures. Database constraints do not establish who the HTTP caller is, and an authenticated caller can still submit an invalid allocation.

#### 3. Understanding the remaining trust

The database roles are not per-buyer row-level security. Whoever holds application database credentials remains trusted within that role's permissions. The local token helper is a demonstration tool, not a registration or production identity service.

**Source basis:** app/auth.py; app/schemas/order.py; app/routers/; app/main.py.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-51 — Create the design decisions and change-impact review

[Open in Linear](https://linear.app/matthewspace/issue/MAT-51/create-the-design-decisions-and-change-impact-review) · State: In Review · Parent: MAT-33

#### 1. Reading a design choice through its tradeoff

Exact-money equality prevents accepted orders from hiding a source discrepancy. Whole-order quarantine preserves financial completeness. Insert-only reruns preserve existing snapshots. Each choice solves a problem while leaving a consequence to manage.

For example, rejecting an unbalanced order reduces accepted coverage, and insert-only behavior leaves source corrections unresolved.

#### 2. Recording the reasoning beside its evidence

A useful decision explanation links the observed problem, the chosen behavior and the implementing source. It should also state what would justify revisiting the decision. Memory limits might justify a different preparation strategy; a defined correction policy might justify a controlled update path.

The current architecture and maintenance references contain this reasoning at a descriptive level.

#### 3. Applying impact review to future work

Before changing one of these choices, identify affected contracts, data history, permissions and tests. The result should be a source-linked decision with a validation approach. It should not be presented as an original design meeting or approval that the repository does not record.

**Source basis:** docs/02_technical_specification.md; docs/sdlc-2026-10-24/02-design.md.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-52 — Conceptual Model

[Open in Linear](https://linear.app/matthewspace/issue/MAT-52/conceptual-model) · State: In Review · Parent: MAT-34

#### 1. Discovering entities through the business questions

The conceptual model begins with what must be explained: who bought, what was bought, which seller supplied it, how value was allocated, and what happened to the order.

Those questions reveal Buyer, Order, Order Item, Product, Seller and Payment Allocation. The implemented status history and demonstration obligations add Status Event and Liability.

#### 2. Separating business meaning from storage

An order is the purchase header; an item is one purchased line. A payment allocation is not an item and is not proof of bank settlement. Keeping these meanings separate prevents a later diagram from implying that every line owns a payment transaction.

Relationships can now be stated in business language: a buyer places orders, an order contains lines, and a line references a product and seller.

#### 3. Why this model precedes keys and types

The conceptual view lets a reader validate the vocabulary without needing PostgreSQL knowledge. UUIDs, composite keys and indexes belong in later views. The concepts are derived from the existing schema; no inventory, gateway or refund entity is added.

**Source basis:** docs/sdlc-2026-10-24/03a-modeling-normalization.md section 2.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-53 — Logical Model

[Open in Linear](https://linear.app/matthewspace/issue/MAT-53/logical-model) · State: In Review · Parent: MAT-34

#### 1. Establishing the grain of each relation

A logical model asks what one row represents. For users it is one canonical buyer. For orders it is one purchase header. For order_items and order_payments it is one numbered child within an order.

That distinction determines identity. An item sequence alone is not globally unique, so the item key combines order_id with order_item_id. Payment allocations use their own sequence and composite key.

#### 2. Deriving relationships from ownership and reference

Every item belongs to one order and references one product and seller. Every allocation belongs to one order. A liability references an allocation using both key columns. An audit event may have a buyer actor, so that relationship is optional.

These relationships are expressed as keys and cardinalities before selecting physical indexes.

#### 3. Distinguishing logical possibility from business acceptance

A foreign key requires a valid parent but does not require a parent to have children. The checkout procedure and accepted ingestion require both financial sides. The logical model therefore separates FK cardinality from the minimum content of an accepted order.

**Source basis:** migrations/001_init_schema.sql; migrations/003_audit_and_contracts.sql; 03A logical model.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-54 — Physical Model

[Open in Linear](https://linear.app/matthewspace/issue/MAT-54/physical-model) · State: In Review · Parent: MAT-34

#### 1. Translating logical meaning into enforceable storage

The physical model answers how PostgreSQL stores and protects the logical relations. UUIDs identify entities, SMALLINT values represent bounded sequences, NUMERIC(10,2) stores monetary values, and TIMESTAMPTZ represents instants.

Types alone are insufficient. Positive-sequence checks, reference constraints, status domains and finite-money guards make the intended boundaries explicit.

#### 2. Adding operational behavior to the model

The final schema includes audit and delete-prevention triggers, demonstration liabilities and migration tracking. The profile-history index supports access by buyer and purchase history. These are physical decisions with runtime consequences, not merely diagram decoration.

The authoritative definition is the ordered migration set plus the runner-created schema_migrations table.

#### 3. Producing a useful physical diagram

The checked-in Database Markup Language (DBML) covers nine tables and eight references. The exporter reads a migrated database, but omits some default/identity details and descending index order. The diagram should therefore be read alongside Structured Query Language (SQL) and the field dictionary rather than treated as a complete executable specification.

**Source basis:** migrations/001–005; scripts/migrate.py; docs/schema.dbml; scripts/export_dbml.py.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-55 — Explain normalization from 1NF to 3NF

[Open in Linear](https://linear.app/matthewspace/issue/MAT-55/explain-normalization-from-1nf-to-3nf) · State: In Review · Parent: MAT-34

#### 1. Derivation of the UNF baseline

Unnormalized Form (UNF) provides an analytical starting point for examining all facts that belong to a transaction. For OLISTCORE, the attribute inventory comes from the six source artifacts: customers, orders, order_items, products, sellers and order_payments.

The inventory can be organized as one conceptual order envelope containing buyer/header attributes, a repeating collection of item/product/seller attributes, and a separate repeating collection of payment attributes. This is a conceptual consolidation, not a relational Structured Query Language (SQL) UNION and not an implemented staging table.

The reason for constructing the envelope is to make mixed levels of detail visible. One order has one header but can have several lines and several allocations. Until those repetitions are explicit, it is easy to confuse a purchase fact with a product fact or count a payment more than once.

**Theoretical purpose:** UNF supports dependency and anomaly analysis. It does not by itself prove that a system fails under production load. Performance claims require measurements.

#### 2. Establishing First Normal Form

First Normal Form (1NF) removes repeating column groups and represents individual values at a stated row grain. Rather than item_1/item_2 or payment_1/payment_2 columns, the design uses numbered item and payment records.

Items and allocations have independent repetition. Joining them solely on order_id can produce item-count × payment-count rows. Keeping them at separate grains makes that relationship explicit, although analytical joins still need safeguards.

For explanation, ItemFlat can carry the item key plus order/product/seller attributes, while PaymentFlat carries the payment key plus order attributes. These are teaching relations derived from existing fields, not additional source files or migration outputs.

#### 3. Removing partial dependencies for Second Normal Form

A functional dependency X → Y means X determines Y. A partial dependency occurs when a non-key attribute depends on only part of a composite candidate key.

In ItemFlat, the key is (order_id, order_item_id), but status and purchase_timestamp depend on order_id alone. Repeating them on every line creates multiple places to update the same header fact. PaymentFlat has the same problem.

Extracting orders places these facts under their own key. Line-specific price, freight and shipping deadline remain with the complete item key. Method, installments and amount remain with the complete payment key. This explains the move toward Second Normal Form (2NF).

#### 4. Removing transitive dependencies for Third Normal Form

A transitive dependency reaches a non-key fact through another non-key attribute. Product metadata depends on product_id; seller geography depends on seller_id. Neither identifier is a subset of the item composite key, so these are not the header-style partial dependencies described above.

Separating products and sellers leaves references on order_items. Likewise canonical buyer attributes belong in users, referenced by orders.user_id. This explains the Third Normal Form (3NF) direction.

The line price stays on the line because the implementation does not define it as a permanent product catalog price.

#### 5. Connecting the explanation to the actual conversion

The repository already receives six separated CSVs. The cleaner validates and maps them directly into the six core tables, resolves canonical buyer IDs and preserves source customer tokens. There is no executable sequence that creates UNF, then 1NF, then 2NF tables.

The explanation is therefore a rationale for the implemented decomposition, not a fabricated migration history. Quarantine is a separate data-quality decision: excluding invalid orders is not normalization. A formal lossless-decomposition proof under additional business dependencies remains [TODO: verify].

**Result:** header, line, allocation and master facts have explicit homes. Update anomalies are reduced, while join grain, source lineage and remaining policy assumptions stay visible.

**Source basis:** 03A normalization walkthrough; olist_cleaner.py identity mapping.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-56 — Review the 55-column data dictionary and lineage

[Open in Linear](https://linear.app/matthewspace/issue/MAT-56/review-the-55-column-data-dictionary-and-lineage) · State: In Review · Parent: MAT-34

#### 1. Recognizing where a column name stops explaining the data

customer_token sounds like an authentication token, but here it preserves a source customer identifier. payment_sequential identifies an allocation; payment_installments counts installments. Treating either pair as interchangeable would change the meaning of joins or requests.

A data dictionary makes those distinctions explicit.

#### 2. Building definitions from both Structured Query Language (SQL) and transformation code

The dictionary records meaning, lineage, SQL type, nullability, default and validation for all 55 columns across nine tables. SQL describes what the database permits. The cleaner and request models describe additional rules at their boundaries.

For example, users.user_unique_id is SQL-nullable, while ingestion requires a valid source identity. An optional shipping date can remain NULL during import even though the checkout procedure supplies a fallback.

#### 3. Keeping uncertainty visible

There is no currency column or currency-validation rule. The dictionary should not silently add a denomination to charts. Source timezone and other external assumptions remain [TODO: verify]. The field reference is complete only when it preserves these distinctions rather than presenting every application policy as a table constraint.

**Source basis:** docs/sdlc-2026-10-24/03b-data-dictionary.md; migrations; olist_cleaner.py.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-57 — Explain core schema and original procedure baseline

[Open in Linear](https://linear.app/matthewspace/issue/MAT-57/explain-core-schema-and-original-procedure-baseline) · State: In Review · Parent: MAT-35

#### 1. Establishing the relational baseline

The six core tables separate buyers, sellers, products, orders, item lines and payment allocations. That separation gives each fact a clear grain and lets PostgreSQL reject references to missing entities.

The original schema also bounds sequence values, status labels and monetary fields. These constraints turn part of the data contract into database behavior rather than leaving it entirely to the caller.

#### 2. Reading procedures in migration order

Migration 002 introduces the original transactional procedures. Later migration 003 replaces important contracts, including checkout inputs and cancellation behavior. Explaining the original file as the final application programming interface (API) would therefore describe obsolete behavior.

The correct reading is cumulative: establish the baseline, then follow the forward changes.

#### 3. What this baseline contributes

The baseline supplies the entity structure on which hardening depends. The final retention, audit and procedure rules must be explained with migrations 003–005. Reapplying an old procedure definition after them is not a valid way to reproduce the current system.

**Source basis:** migrations/001_init_schema.sql; migrations/002_stored_procedures.sql.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-58 — Explain audit, liabilities and retention migration

[Open in Linear](https://linear.app/matthewspace/issue/MAT-58/explain-audit-liabilities-and-retention-migration) · State: In Review · Parent: MAT-35

#### 1. Seeing cancellation as a history problem

Deleting an order would remove the context needed to explain its allocations and lifecycle. Cancellation instead needs to change the current state while retaining what was recorded.

Migration 003 addresses that concern through restricted child references, an order-delete guard and a status-event trigger.

#### 2. Separating recorded allocation from pending obligation

Checkout still writes payment allocations, but also creates demonstration liabilities. Cancellation can void a pending obligation without rewriting the allocation history. A settled liability is left unchanged because no refund process is implemented.

This separation explains why cancellation is not equivalent to deleting payments or reversing a bank transaction.

#### 3. Capturing who changed what and why

The cancellation procedure supplies reason and buyer actor through transaction-local context. The trigger records old/new status, time and database actor. The resulting event explains an observed change; it does not reconstruct events that occurred before the system recorded them.

**Source basis:** migrations/003_audit_and_contracts.sql.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-59 — Explain profile index and finite-money/audit guards

[Open in Linear](https://linear.app/matthewspace/issue/MAT-59/explain-profile-index-and-finite-moneyaudit-guards) · State: In Review · Parent: MAT-35

#### 1. Supporting the access pattern that actually exists

The buyer profile retrieves a buyer's order history. An index beginning with user_id and continuing with purchase_timestamp and order_id matches that access path more directly than an unrelated index would.

Migration 004 adds that physical access path. Its benefit still needs workload evidence; index presence alone does not prove a latency target.

#### 2. Preserving honest historical boundaries

The same migration inserts a baseline event for orders with no existing event. That event records the status observed during migration, not an invented sequence of earlier transitions.

This is an important distinction between initializing audit coverage and reconstructing history.

#### 3. Closing money and audit write gaps

Migration 005 rejects numeric NaN values in monetary tables and tightens the trigger's privileges. It also removes direct ingestion writes to audit events. The reasoning is that ordinary import permission should not include permission to forge lifecycle history.

**Source basis:** migrations/004_profile_index.sql; migrations/005_financial_and_audit_guards.sql.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-60 — Review checksummed migration execution and legacy adoption

[Open in Linear](https://linear.app/matthewspace/issue/MAT-60/review-checksummed-migration-execution-and-legacy-adoption) · State: In Review · Parent: MAT-35

#### 1. Making repeated deployment distinguishable from changed history

A migration needs to run once, but its definition must also remain stable afterward. The runner stores each filename and its SHA-256 checksum, a digest of the file bytes.

On a rerun, a matching record is skipped. A changed checksum aborts rather than silently accepting that the meaning of an applied migration has changed.

#### 2. Coordinating the schema change

The runner uses an advisory lock and a connection transaction. This prevents competing runner instances from applying the same sequence concurrently and keeps the tracked schema change within the transaction boundary.

The migration table is operational evidence of the files applied or adopted.

#### 3. Understanding legacy adoption

An old untracked database may already contain baseline objects. The adoption flag can record 001/002 without replaying them, then apply forward changes. It does not compare every object with the expected schema. A backup and manual compatibility check must therefore precede adoption; actual legacy compatibility remains [TODO: verify].

**Source basis:** scripts/migrate.py; schema_migrations.

[Related project explanation](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d).

## MAT-61 — Explain creation of the three NOLOGIN group roles

[Open in Linear](https://linear.app/matthewspace/issue/MAT-61/explain-creation-of-the-three-nologin-group-roles) · State: In Review · Parent: MAT-36

#### 1. Grouping permissions by responsibility

The application programming interface (API) needs approved transaction operations, ingestion needs to insert accepted historical data, and analysts need to read. These are stable responsibilities even when individual connection accounts change.

The migration expresses them as olist_app_role, olist_ingest_role and olist_analyst_role.

#### 2. Why the groups do not log in

A NOLOGIN role holds permissions without being a connection identity. LOGIN accounts receive group membership and retain their own passwords and ownership.

This separation avoids tying the permission definition to one person's account or one shared administrator credential.

#### 3. Locating the boundary in the implementation

Migration 003 creates missing group roles and assigns privileges. Account provisioning remains a separate setup step. Creating those groups does not prove that the current API, importer and analyst accounts have correct memberships; that requires connection-level verification.

**Source basis:** migrations/003_audit_and_contracts.sql.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-62 — Explain grants, procedure execution and audit protection

[Open in Linear](https://linear.app/matthewspace/issue/MAT-62/explain-grants-procedure-execution-and-audit-protection) · State: In Review · Parent: MAT-36

#### 1. Limiting the write surface

The application should place or cancel an order through the approved contract, not update arbitrary allocation rows. Analysts should not write at all. Ingestion should insert accepted historical snapshots without controlling audit history.

The grants reflect those differences: shared read access, limited importer INSERT access, and application EXECUTE access to selected procedures.

#### 2. Understanding controlled privilege elevation

SECURITY DEFINER lets the procedure perform work with its owner's privileges. That is useful only if execution is restricted and object resolution is predictable. The fixed search_path reduces ambiguity about which objects the procedure addresses.

Migration 005 also removes direct importer audit writes.

#### 3. Restoring the permission model after recovery

The restore intentionally excludes stored privileges, so scripts/grants.sql reapplies the approved grants. Permission tests matter because a successful query does not demonstrate that a forbidden mutation is denied. The explanation should include both allowed operations and rejected bypass attempts.

**Source basis:** scripts/grants.sql; migrations/003 and 005; tests/test_postgres.py.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-63 — Validate separate logins and remove exposed sample credentials

[Open in Linear](https://linear.app/matthewspace/issue/MAT-63/validate-separate-logins-and-remove-exposed-sample-credentials) · State: Todo · Parent: MAT-36

#### 1. Recognizing the gap between safe examples and safe credentials

Separating environment-variable names does not establish that the actual database accounts are separate or restricted. A sample-looking credential block also remains in README. Whether those values are active is [TODO: verify]; they must not be copied into further documentation.

The first concern is exposure, followed by the consequences of the account's permissions.

#### 2. Coordinating cleanup with the running database

Removing a public value does not invalidate it. If exposed credentials are active, the affected database role must be rotated through a coordinated change, and dependent processes must be updated.

Changing a Compose environment value alone does not change a password stored in an existing PostgreSQL volume.

#### 3. Establishing the intended boundary

The outcome should demonstrate separate migration, ingestion, application programming interface (API) and analyst access, including denied operations. Keep verification records free of secrets. This is outstanding credential validation/remediation work, not a rotation already performed by the documentation update.

**Source basis:** app/config.py; .env.example; README.md; local setup guide.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-64 — Define trusted token issuance and signing-key operations

[Open in Linear](https://linear.app/matthewspace/issue/MAT-64/define-trusted-token-issuance-and-signing-key-operations) · State: Todo · Parent: MAT-36

#### 1. Distinguishing token verification from identity issuance

The application programming interface (API) verifies a signed buyer token, but something must decide who is allowed to receive that token. The local helper can create demonstration tokens from a buyer Universally Unique Identifier (UUID) because it has access to the signing secret.

That is convenient for a local walkthrough and insufficient as a production account-verification process.

#### 2. Defining the trust and operating model first

A deployment needs an authorized issuer, control over signing credentials, token lifetime rules and a rotation procedure. The choice must also remain compatible with the implemented algorithm, issuer/audience checks and required claims.

There is no need to select an external identity product merely to describe this gap. The trust requirements should be explicit before choosing an implementation.

#### 3. Evidence needed to close the gap

The resulting design should explain issuance, rotation and failure behavior, then verify those behaviors in the intended environment. No production identity service or completed key rotation is claimed. Operating ownership remains [TODO: verify].

**Source basis:** app/auth.py; scripts/dev_token.py.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-65 — Explain six-file input contracts and parsing

[Open in Linear](https://linear.app/matthewspace/issue/MAT-65/explain-six-file-input-contracts-and-parsing) · State: In Review · Parent: MAT-37

#### 1. Preserving meaning before converting types

Postal prefixes can contain leading zeros, and empty source values need to remain distinguishable from valid data. Reading every column as a string prevents early type inference from changing those meanings before validation.

The cleaner declares six filenames and their required columns. A missing column aborts preparation because continuing would leave the transformation without its required contract.

#### 2. Converting according to the field's role

Identifiers are parsed as UUIDs, geography is trimmed and checked, monetary values use Decimal, and dates follow the configured source-timezone policy. Optional product metadata can become NULL with a normalization event instead of an invented value.

The source's *_lenght spellings are mapped deliberately; they are not silently treated as different fields.

#### 3. Why the contract is explicit

An input contract makes failure understandable. It identifies whether the problem is a missing source structure, an invalid value or an unsupported assumption. Additional local CSVs are not ingested merely because they are present in data/raw.

**Source basis:** olist_cleaner.py FILES/REQUIRED/prepare_data; tests/conftest.py.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-66 — Explain canonical buyer identity and address selection

[Open in Linear](https://linear.app/matthewspace/issue/MAT-66/explain-canonical-buyer-identity-and-address-selection) · State: In Review · Parent: MAT-37

#### 1. Resolving the difference between a transaction token and a buyer

The source customer_id identifies a transaction-level customer record, while customer_unique_id groups the same source buyer. Using the token as the canonical buyer key would fragment purchase history.

The cleaner groups valid records by source buyer identity, generates an internal user Universally Unique Identifier (UUID) and retains the original token on the order.

#### 2. Choosing a coherent address

A buyer may have several source address records. Independently choosing minimum ZIP, city and state values could assemble an address that never appeared together.

The current code instead selects one complete tuple using lexicographic order. It is deterministic for that input, but it does not claim to identify the latest residence.

#### 3. Preserving identity on reruns

Preparation UUIDs are random. During loading, the stored source-to-internal mapping replaces them with existing buyer UUIDs where applicable. This is why identity remains stable in the database even though a fresh preparation can generate different temporary IDs.

**Source basis:** olist_cleaner.py prepare_data/load_data; tests/test_cleaner.py.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-67 — Explain exact-money reconciliation and whole-order quarantine

[Open in Linear](https://linear.app/matthewspace/issue/MAT-67/explain-exact-money-reconciliation-and-whole-order-quarantine) · State: In Review · Parent: MAT-37

#### 1. Treating a financial discrepancy as evidence

An accepted order must have both item-plus-freight value and payment allocations, and the sums must agree exactly. Rounding a source amount or inserting a balancing value would conceal the discrepancy being investigated.

The cleaner therefore uses Decimal, rejects nonfinite/negative/out-of-range amounts and checks precision explicitly.

#### 2. Choosing the complete order as the rejection unit

Rejecting only one invalid child could leave a plausible-looking but incomplete order. The pipeline instead marks the parent invalid and removes its accepted children from the target financial batch.

This policy also applies to missing financial sides and duplicate child keys.

#### 3. Preserving the explanation

Quarantine events retain the source context and reasons for review. Normalization events describe permitted transformations; rejection events describe exclusions and their propagation. They are event counts, not unique-order counts, so they must not be added together to calculate rejected orders.

**Source basis:** olist_cleaner.py money/prepare_data; tests/test_cleaner.py.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-68 — Explain durable run audit and insert-only loading

[Open in Linear](https://linear.app/matthewspace/issue/MAT-68/explain-durable-run-audit-and-insert-only-loading) · State: In Review · Parent: MAT-37

#### 1. Keeping failure evidence outside the load transaction

If the database load fails, rollback should remove partial target writes without removing the explanation of what was prepared. The pipeline writes run audit files before attempting the load.

A run identifier connects quarantine events with summary counts. The summary progresses through validated/prepared, loaded or database_failed outcomes.

#### 2. Making a rerun preserve existing facts

The loader inserts in one transaction, ignores conflicts and reuses stored buyer IDs. Children are inserted only for newly accepted order headers, so a rerun does not partly supplement an old snapshot.

An advisory transaction lock coordinates import runs. It does not turn the whole application into one serial workflow.

#### 3. Understanding the consequence

The historical unchanged rerun inserted zero rows across all six targets. That is evidence for repeatable insertion, not automatic correction of existing data. A changed source record requires a separately reviewed correction policy.

**Source basis:** olist_cleaner.py write_audit/load_data; full_ingestion.json; full_rerun.json.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-69 — Define correction handling and scalable ingestion acceptance

[Open in Linear](https://linear.app/matthewspace/issue/MAT-69/define-correction-handling-and-scalable-ingestion-acceptance) · State: Todo · Parent: MAT-37

#### 1. Identifying the limits implied by the current design

The preparation function reads and prepares complete files in memory. The loader then preserves existing target snapshots rather than updating them. These choices simplify validation and reruns, but they establish two different future questions: volume limits and correction handling.

Neither question is answered by the fact that the historical dataset loaded successfully.

#### 2. Measuring before changing the execution model

A representative larger workload should establish memory consumption, elapsed time and failure behavior. Chunking may help memory, but order-level reconciliation and quarantine must still remain complete across chunk boundaries.

A distributed processing tool is not justified solely by its portfolio value.

#### 3. Defining correction semantics separately

A correction process needs to distinguish changed source facts from accidental reruns and preserve reviewable history. The expected outcome is an agreed policy and measured constraints, followed by justified implementation if needed. Chunked ingestion and automatic corrections remain unimplemented.

**Source basis:** olist_cleaner.py in-memory prepare_data and insert-only conflict policy.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-70 — Explain configuration, connection pool and application lifecycle

[Open in Linear](https://linear.app/matthewspace/issue/MAT-70/explain-configuration-connection-pool-and-application-lifecycle) · State: In Review · Parent: MAT-38

#### 1. Establishing what the application needs before serving requests

Database credentials and pool limits are required operating inputs. The settings model validates their shape, keeps the password in a secret value and rejects inconsistent pool bounds.

A connection pool reuses a bounded set of database connections rather than creating an unbounded connection for each request.

#### 2. Making startup and shutdown part of correctness

Startup waits for the pool to open. If initialization fails, the code closes the resources and clears the pool reference. Shutdown also closes the pool.

This matters because an application that appears started without usable connections can defer an infrastructure failure into every request.

#### 3. Distinguishing process health from dependency readiness

/health reports a live application response. /ready acquires a database connection and probes PostgreSQL with a bounded query. A healthy process therefore does not imply a ready database path. Connection-context exit also determines commit or rollback for normal operations.

**Source basis:** app/config.py; app/db.py; app/main.py; docker-compose.yml.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-71 — Explain buyer authentication and request validation

[Open in Linear](https://linear.app/matthewspace/issue/MAT-71/explain-buyer-authentication-and-request-validation) · State: In Review · Parent: MAT-38

#### 1. Rejecting untrusted requests before database work

A signed JWT, or JSON Web Token, provides the buyer subject only after its signature and required claims are verified. The application programming interface (API) fixes the algorithm and checks expiry, issuer, audience and Universally Unique Identifier (UUID) identity.

Authentication establishes who the caller claims to be under that signing trust. It does not make every submitted field valid.

#### 2. Expressing the request contract in models

The request models use exact decimal money, bounded positive sequences, timezone-aware dates, supported payment labels and unique sequences within each array. Unexpected fields are rejected instead of silently ignored.

The middleware also caps the request body at 1 MiB before JSON parsing, including chunked bodies.

#### 3. Why the controls are layered

Model checks give callers clear contract failures, while database constraints/procedures protect relational and transactional behavior. Missing authentication configuration fails closed. The local helper issues demonstration tokens; no production login or registration flow is supplied.

**Source basis:** app/auth.py; app/schemas/order.py; app/middleware.py.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-72 — Explain atomic checkout with split allocations

[Open in Linear](https://linear.app/matthewspace/issue/MAT-72/explain-atomic-checkout-with-split-allocations) · State: In Review · Parent: MAT-38

#### 1. Defining what a successful checkout must leave behind

A successful checkout needs one header, its lines, its allocations and the associated demonstration obligations. Creating those records independently would allow a failure to leave a partial purchase.

The route therefore makes one procedure call inside a pooled connection transaction.

#### 2. Validating before accepting the order

The authenticated subject must match user_id. The payload includes the source customer token, estimated delivery instant, item lines and payment allocations. The procedure verifies structure, references and the equality of item-plus-freight totals and payment totals.

Only then does it generate the order ID and write the related records. The order-status trigger captures the initial state.

#### 3. Understanding success and rollback

The response contains COMMITTED as the procedure's status text, while the stored order begins as created. Actual commit belongs to the outer connection context. The real-database failed-second-item test addresses the important failure case: no partial order should survive.

**Source basis:** app/routers/orders.py checkout; sp_place_order; tests/test_postgres.py.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-73 — Explain owner-authorized cancellation and retained history

[Open in Linear](https://linear.app/matthewspace/issue/MAT-73/explain-owner-authorized-cancellation-and-retained-history) · State: In Review · Parent: MAT-38

#### 1. Preserving the purchase while changing its lifecycle state

A canceled order still explains what was requested and how value was allocated. Deleting those records would erase that context.

The cancellation route therefore verifies buyer ownership and calls a procedure that locks the order, checks its state and records the change.

#### 2. Restricting the transition

Created, approved, invoiced and processing orders can move to canceled. Shipped, delivered, unavailable and repeated cancellation are rejected. A nonblank reason is required; the transaction records the actor and time through the audit mechanism.

The route returns the same not-found behavior for missing and unowned orders rather than exposing another buyer's record.

#### 3. Separating cancellation from refunds

Pending demonstration liabilities become voided. Payment allocations remain, and settled liabilities are not refunded. This behavior preserves history without implying a bank settlement reversal or chargeback integration that the project does not implement.

**Source basis:** app/routers/orders.py cancel; sp_cancel_order; audit triggers.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-74 — Explain buyer profile query and safe error responses

[Open in Linear](https://linear.app/matthewspace/issue/MAT-74/explain-buyer-profile-query-and-safe-error-responses) · State: In Review · Parent: MAT-38

#### 1. Avoiding an authorized-looking query that returns another buyer

A profile lookup accepts a source buyer ID, but that identifier alone is not authorization. The route also constrains the same Structured Query Language (SQL) query by the authenticated internal buyer Universally Unique Identifier (UUID).

The ownership condition therefore travels with data retrieval rather than being assumed from the URL.

#### 2. Aggregating money at its own grain

Payment allocations are summed per order before the profile aggregates purchase history. This avoids multiplying spend through item/payment combinations.

Lifetime spend here is allocated payment value excluding canceled/unavailable orders. It is not a bank-settlement balance.

#### 3. Returning useful failures without internal SQL details

Known SQLSTATE codes, PostgreSQL's structured error identifiers, map to bounded HTTP responses. Unexpected database failures receive a generic message. This keeps the client contract understandable without exposing raw SQL or private database messages.

**Source basis:** app/routers/profiles.py; queries/customer_profile.sql; app/main.py.

[Related project explanation](https://linear.app/matthewspace/document/02-design-architecture-contracts-and-security-788bcccda7d0).

## MAT-75 — Explain seller analytics and historical measurements

[Open in Linear](https://linear.app/matthewspace/issue/MAT-75/explain-seller-analytics-and-historical-measurements) · State: In Review · Parent: MAT-39

#### 1. Defining the report at a seller-month grain

The report groups eligible order items by seller and UTC purchase month. GMV, or Gross Merchandise Value, sums item prices; allocated freight is reported separately; distinct order counts avoid counting each line as a separate order.

Canceled and unavailable orders are excluded.

#### 2. Preventing the payment join from changing the answer

Payment rows are reduced to distinct order keys before joining. Otherwise an order with multiple allocations could repeat every item and inflate both GMV and freight.

The payment relationship establishes eligible order presence without assigning an allocation to each line.

#### 3. Interpreting the measured comparison

The paired historical comparison reports P95 545.986 → 367.715 ms across 100 samples per version. P95 is the 95th percentile; these are database execution timings. The separate benchmarks.json series is a different measurement and must not be substituted into the comparison.

The rewritten query improves the recorded result but still misses 200 ms. No unindexed baseline or production service guarantee follows from these samples.

**Source basis:** queries/seller_analytics.sql; scripts/benchmark.py; analytics_comparison.json; benchmarks.json.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-76 — Investigate and reduce analytics latency against the agreed target

[Open in Linear](https://linear.app/matthewspace/issue/MAT-76/investigate-and-reduce-analytics-latency-against-the-agreed-target) · State: Todo · Parent: MAT-39

#### 1. Investigating the part of the target that is still unmet

The historical seller-query comparison improved latency, but its rewritten P95 remains 367.715 ms against a 200 ms target. That leaves a measurable gap rather than a reason to declare performance complete.

The first question is where time and I/O are spent under the intended workload.

#### 2. Preserving correctness during optimization

Execution plans, row counts, buffer activity, cache conditions and concurrent work help explain a slow query. Any query or index change should then be evaluated against identical business results.

Choosing an index or precomputed structure before this investigation could improve one sample while introducing write cost, staleness or changed semantics.

#### 3. What would establish an improvement

The outcome should include an agreed workload, repeatable before/after plans and sample timings, and result-equivalence evidence. It must report whether the target was reached. No completed optimization, fresh measurement or synthetic unindexed baseline is claimed by this issue.

**Source basis:** queries/seller_analytics.sql; scripts/benchmark.py; NFR-02.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-77 — Clarify missing reporting metrics and currency semantics

[Open in Linear](https://linear.app/matthewspace/issue/MAT-77/clarify-missing-reporting-metrics-and-currency-semantics) · State: Todo · Parent: MAT-39

#### 1. Noticing the missing definitions behind a familiar metric

Allocated freight is an amount attached to an item. A net freight margin would require a definition of cost and how it is allocated. Transit duration similarly needs agreed start/end timestamps and missing-date handling.

The current seller query does not implement those additional metrics.

#### 2. Resolving semantics before extending Structured Query Language (SQL)

The planning decision should determine whether FR-03 is narrowed or the report is extended. If extended, each metric needs a formula, grain, exclusions and source mapping before code changes.

Currency also needs confirmation. The schema has monetary values but no currency column or validation rule, so a chart should not assume a denomination without verification.

#### 3. Keeping the boundary clear

This issue produces a metric/currency decision linked to the requirement. Any later implementation needs correctness tests and updated documentation. Missing reports and denomination assumptions remain [TODO: verify] until resolved.

**Source basis:** FR-03; seller_analytics.sql; data dictionary.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-78 — Explain transformation and HTTP contract test coverage

[Open in Linear](https://linear.app/matthewspace/issue/MAT-78/explain-transformation-and-http-contract-test-coverage) · State: In Review · Parent: MAT-40

#### 1. Making transformation failures small enough to inspect

Synthetic CSV fixtures let one field or relationship change at a time. A failing Universally Unique Identifier (UUID), duplicate child or mismatched amount can then be traced to a specific rejection rule rather than hidden in a large dataset.

The cleaner tests cover identity, money, dates, geography, quarantine propagation and audit survival.

#### 2. Testing the HTTP contract independently

The application programming interface (API) tests isolate token rejection, subject ownership, bounds, duplicate sequences, error mapping and body limits. Mocked database contexts allow these checks without depending on a live PostgreSQL service.

That isolation gives precise failures, but it also limits the claim.

#### 3. Interpreting the evidence at the right level

A mock can show that the route passes the expected arguments; it cannot prove that the procedure or role grants behave correctly. That requires the integration layer. The historical 24-test targeted result does not represent a newly executed complete suite.

**Source basis:** tests/conftest.py; tests/test_cleaner.py; tests/test_api.py; test_cleaner.py; pytest.ini.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-79 — Explain real PostgreSQL atomicity, permissions and concurrency tests

[Open in Linear](https://linear.app/matthewspace/issue/MAT-79/explain-real-postgresql-atomicity-permissions-and-concurrency-tests) · State: In Review · Parent: MAT-40

#### 1. Testing the behavior mocks cannot establish

Atomic rollback, foreign keys and role restrictions are properties of actual database execution. The PostgreSQL suite therefore applies real migrations and exercises the procedures through live connections.

The tests also include the application/pool/database path, so the application programming interface (API) and procedure contract meet in one execution.

#### 2. Choosing failure cases that expose integrity problems

A failed second item tests whether the first write is rolled back. Wrong-actor cancellation tests ownership. Pending-versus-settled cases test the limits of liability voiding. Permission tests attempt forbidden bypasses rather than only successful operations.

Two-session checks address row locking and dirty-read behavior.

#### 3. Keeping the environment disposable

Fixtures and migration setup can create roles and persist data. The target must be a disposable database, not the working one. The legacy transaction Structured Query Language (SQL) is supplementary; it does not alone prove concurrency. Current execution evidence remains separate from historical reports.

**Source basis:** tests/test_postgres.py; tests/verify_transactions.sql.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-80 — Repeat the full suite and verify remote continuous integration

[Open in Linear](https://linear.app/matthewspace/issue/MAT-80/repeat-the-full-suite-and-verify-remote-continuous-integration) · State: Todo · Parent: MAT-40

#### 1. Identifying why existing test files are not enough

The repository contains tests and a Continuous Integration (CI) workflow, but source presence does not prove successful execution in the current environment.

The stored October 23 report records 54 full-suite passes. October 24 records 24 targeted passes, while a full HTTP run stalled during sandbox socket-pair creation. Those outcomes should retain their original scope.

#### 2. Separating an environment limit from an application defect

A stalled test-client environment is a reason to reproduce outside that limitation, not to manufacture a passing result or immediately blame transaction logic. The reproduction needs the exact commit, dependencies and disposable PostgreSQL target.

A remote workflow also needs its own run result.

#### 3. Evidence that closes this issue

Completion requires the actual full-suite result, warnings/failures, JUnit artifact and an identifiable remote CI run. If a failure remains, document it and its cause rather than relabeling the suite as passed. Remote execution is [TODO: verify].

**Source basis:** .github/workflows/tests.yml; tests.xml; prior sandbox test notes.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-81 — Review dependency warning and environment reproducibility

[Open in Linear](https://linear.app/matthewspace/issue/MAT-81/review-dependency-warning-and-environment-reproducibility) · State: Todo · Parent: MAT-40

#### 1. Treating a dependency warning as a compatibility question

The previous targeted run reported an upstream Starlette/httpx test-client deprecation warning. A warning does not show that all HTTP behavior is broken, but ignoring it indefinitely can make future test execution harder.

The relevant question is which supported dependency/test-client combination fits the application.

#### 2. Verifying before changing the lock

The dependency files and lock describe the current environment. A replacement should be confirmed against primary documentation and exercised against the affected HTTP and database flows.

Blindly updating every package could mix an unrelated compatibility change into the verification problem.

#### 3. Preserving reproducibility

The result should include the selected compatibility approach, installation and dependency-consistency evidence, and rerun results. The warning is not claimed to be resolved here. Version selection and current upstream guidance remain [TODO: verify] until investigated.

**Source basis:** requirements*.txt; .github/workflows/tests.yml; prior Starlette/httpx warning.

[Related project explanation](https://linear.app/matthewspace/document/04-execution-tests-evidence-and-acceptance-results-34d8698a7971).

## MAT-82 — Explain Compose, environment configuration and dependency setup

[Open in Linear](https://linear.app/matthewspace/issue/MAT-82/explain-compose-environment-configuration-and-dependency-setup) · State: In Review · Parent: MAT-41

#### 1. Identifying the state hidden behind a setup command

A Compose command can start a container without proving that its stored credentials match new environment values. PostgreSQL initialization settings apply to a fresh volume; an existing volume retains its database state.

The setup explanation therefore distinguishes fresh installation from an existing database.

#### 2. Keeping configuration responsibilities separate

Compose supplies the bootstrap administrator, while the application programming interface (API) and importer use different credentials. The dependency lock records the tested package versions, and the example environment file describes required settings without providing deployable secrets.

Loopback-only port binding limits local network exposure but is not a complete production security configuration.

#### 3. Making reproduction observable

Each setup step needs an expected result: installed dependencies, healthy database, recorded migrations or application readiness. Those observations make the sequence inspectable. They do not replace actual clean-environment execution, which remains a separate verification task.

**Source basis:** docker-compose.yml; .env.example; requirements*.txt; setup page.

[Related project explanation](https://linear.app/matthewspace/document/05-implementation-reproducible-local-setup-and-demo-4b1018dda5e8).

## MAT-83 — Explain migration-to-load-to-API implementation flow

[Open in Linear](https://linear.app/matthewspace/issue/MAT-83/explain-migration-to-load-to-api-implementation-flow) · State: In Review · Parent: MAT-41

#### 1. Ordering setup by prerequisites

The application cannot use tables before migration creates them, and restricted login memberships cannot be provisioned against group roles that do not exist. Loading also requires accepted source data and ingestion access.

This gives the local sequence its order: environment, migrations, accounts, dry-run, quarantine review, load and application programming interface (API) startup.

#### 2. Placing review before a persistent load

A dry-run produces validation counts and quarantine without loading. Reviewing those outputs is where source-timezone assumptions and rejection reasons become visible.

The load then writes accepted snapshots transactionally. The API starts with its limited account after the required database access is configured.

#### 3. Completing the local demonstration

The Windows launcher supplies a compatible selector event loop. The token helper supplies a short-lived local demonstration token. Readiness and authenticated checkout/profile/cancellation show the representative path. These helpers do not constitute production deployment or a production identity service.

**Source basis:** scripts/migrate.py; olist_cleaner.py; scripts/serve.py; scripts/dev_token.py.

[Related project explanation](https://linear.app/matthewspace/document/05-implementation-reproducible-local-setup-and-demo-4b1018dda5e8).

## MAT-84 — Reproduce clean setup and release compatibility checks

[Open in Linear](https://linear.app/matthewspace/issue/MAT-84/reproduce-clean-setup-and-release-compatibility-checks) · State: Todo · Parent: MAT-41

#### 1. Testing whether the setup instructions are complete

A guide can be source-correct while still depending on an undocumented local account, installed tool or existing volume. A clean environment reveals those assumptions.

The reproduction should follow the documented sequence using isolated resources and generated local credentials.

#### 2. Verifying the service rather than the process alone

Database readiness is one condition. Successful authorized checkout, profile retrieval and cancellation provide stronger evidence that credentials, procedures and application contracts agree.

Existing-database upgrades add another concern: new application behavior must remain compatible with the migrated schema and callers.

#### 3. Recording an honest handoff

The outcome should capture environment details, exact commands/results, any corrected assumptions and the rollback compatibility decision. A successful local reproduction does not establish production operation. The complete fresh setup remains [TODO: verify] until performed.

**Source basis:** 05 implementation guide; app contracts; migration runner.

[Related project explanation](https://linear.app/matthewspace/document/05-implementation-reproducible-local-setup-and-demo-4b1018dda5e8).

## MAT-85 — Explain logical backup and checksum/retention behavior

[Open in Linear](https://linear.app/matthewspace/issue/MAT-85/explain-logical-backup-and-checksumretention-behavior) · State: In Review · Parent: MAT-42

#### 1. Avoiding an archive that looks complete before it is valid

A dump can fail because of connectivity, permissions or storage. Writing directly to a final-looking filename could cause later tooling to mistake an incomplete file for a usable backup.

The backup script first creates a .partial archive, validates its listing, and only then renames it to the completed filename.

#### 2. Adding integrity and retention information

A SHA-256 sidecar records a checksum of the completed bytes. Retention removes matching local archives older than the configured period, seven days by default.

These operations support file management. They do not prove logical correctness or off-machine safety.

#### 3. Understanding the operating prerequisites

The scheduling account needs PostgreSQL client tools, database access and a protected connection configuration. A local manual backup result is useful evidence, but successful restoration remains the stronger test of recoverability. No new backup run is asserted here.

**Source basis:** scripts/backup.ps1; recovery.json.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-86 — Explain empty-target restore and grant reapplication

[Open in Linear](https://linear.app/matthewspace/issue/MAT-86/explain-empty-target-restore-and-grant-reapplication) · State: In Review · Parent: MAT-42

#### 1. Choosing restoration into a separate target

Restoring over working data could obscure whether existing objects influenced the outcome and could destroy the original state. The supplied script instead requires an accessible target with no public tables.

Its check is specifically about public-schema tables, not a universal inventory of every object type.

#### 2. Restoring data without assuming the whole environment came with it

The script validates a checksum when a sidecar exists and restores transactionally with stop-on-error behavior. It omits ownership and privileges deliberately.

Cluster roles are not supplied by a logical database dump. Required roles must exist, and the grant script restores the intended access policy.

#### 3. Verifying the recovered result

The historical drill compared nine table counts and financial reconciliation, not only the pg_restore exit code. Its 12.534 seconds exclude new-host setup and service cutover. A complete recovery claim must include those additional stages and application readiness.

**Source basis:** scripts/restore.ps1; scripts/grants.sql; recovery.json.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-87 — Verify scheduled backups and recovery objectives

[Open in Linear](https://linear.app/matthewspace/issue/MAT-87/verify-scheduled-backups-and-recovery-objectives) · State: Todo · Parent: MAT-42

#### 1. Separating a schedule definition from a successful schedule

The registration script defines a Windows task with a 30-minute repetition interval. That interval could provide margin toward a one-hour Recovery Point Objective (RPO), the tolerated amount of data loss in time.

The schedule cannot meet that objective if the account lacks tools, the host sleeps, or the backups fail.

#### 2. Measuring the outcome that matters

Scheduled execution needs evidence from the intended account, task results and archive freshness. Recovery Time Objective (RTO), the tolerated restoration time, needs a full drill including provisioning, grants, readiness and cutover.

The local database-only historical timing does not cover all that work.

#### 3. Closing the operational gap

Acceptance should demonstrate actual recurring success and a timed recovery against RPO ≤1 hour and RTO ≤10 minutes. Scheduler installation, operating ownership and current achievement remain [TODO: verify]. No unattended task or recovery drill is performed by this issue description.

**Source basis:** scripts/register_backup_task.ps1; scripts/backup.ps1; NFR-06.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-88 — Define operational monitoring, retention and off-machine protection

[Open in Linear](https://linear.app/matthewspace/issue/MAT-88/define-operational-monitoring-retention-and-off-machine-protection) · State: Todo · Parent: MAT-42

#### 1. Turning existing signals into decisions

/health, /ready, ingestion summaries and backup files already expose useful state. They do not identify who notices a failure or what action follows it.

An operational model needs to connect each signal to a check frequency, responsible operator and response.

#### 2. Considering data protection beyond the working machine

Source records, quarantine and dumps can contain sensitive contextual data. Keeping them indefinitely or only on the same machine introduces risks that successful Structured Query Language (SQL) execution does not address.

Retention, access controls, off-machine copies and restore verification need explicit policy. The current scripts do not implement an offsite workflow or write-ahead-log point-in-time recovery.

#### 3. Defining the next outcome

This issue should produce a verified monitoring/data-protection plan and the necessary implementation where justified. It must distinguish existing local signals from new alerting or storage capabilities. Operating ownership and deployment choices remain [TODO: verify].

**Source basis:** /health; /ready; ingestion summaries; local backup scripts.

[Related project explanation](https://linear.app/matthewspace/document/06-maintenance-operations-recovery-and-change-control-3b9f9ac6658d).

## MAT-89 — Review documentation coverage and source provenance

[Open in Linear](https://linear.app/matthewspace/issue/MAT-89/review-documentation-coverage-and-source-provenance) · State: In Review · Parent: MAT-43

#### 1. Making each claim traceable

The documentation should let a reader move from a statement to the code or evidence that supports it. Executable behavior comes from current source; measurement comes from dated artifacts; requirements express intent.

This hierarchy matters when an old specification describes behavior that later migrations changed.

#### 2. Choosing the right artifact for the explanation

The ten original reference pages cover planning through handoff. The later refresh and phase-flow pages provide navigation across milestones and issues. The PDF builder creates an additional report from local documentation/evidence.

None of those forms should become a second, conflicting definition of runtime behavior.

#### 3. Keeping provenance useful over time

A documentation review should preserve the baseline, distinguish expected outputs from actually executed commands, and leave uncertain claims marked [TODO: verify]. The issue narrative explains the implementation; it does not certify fresh test results merely by citing an older report.

**Source basis:** docs/sdlc-2026-10-24/; docs/verification/2026-10-23/; scripts/build_change_pdf.py.

[Related project explanation](https://linear.app/matthewspace/document/07-final-guide-portfolio-dbdiagram-miro-and-documentation-upkeep-dabb5195eda3).

## MAT-90 — Create and review conceptual/logical/physical visual assets

[Open in Linear](https://linear.app/matthewspace/issue/MAT-90/create-and-review-conceptuallogicalphysical-visual-assets) · State: Todo · Parent: MAT-43

#### 1. Choosing separate views for separate questions

A recruiter can understand buyers, orders and sellers without reading Structured Query Language (SQL) types. A technical reviewer also needs keys, cardinalities and physical constraints. Putting all of that into one diagram can obscure both explanations.

The visual plan therefore separates Conceptual, Logical and Physical frames.

#### 2. Deriving visuals from existing definitions

The conceptual frame uses business concepts. The logical frame adds row grain, attributes and relationships. The physical diagram comes from the Database Markup Language (DBML)/database definition and must show nine tables and eight references.

Defaults, identity behavior and descending index order require SQL notes because the DBML exporter does not preserve every detail.

#### 3. Completing the visual artifact

Readable exports or accessible board links should be attached only after comparison with the model and dictionary. Native Miro/dbdiagram artifacts are not recorded as created yet. Account access and available import/export capabilities remain [TODO: verify].

**Source basis:** 03A models; docs/schema.dbml; scripts/export_dbml.py; 07 guide.

[Related project explanation](https://linear.app/matthewspace/document/07-final-guide-portfolio-dbdiagram-miro-and-documentation-upkeep-dabb5195eda3).

## MAT-91 — Create evidence charts and explain the SDLC pipelines

[Open in Linear](https://linear.app/matthewspace/issue/MAT-91/create-evidence-charts-and-explain-the-sdlc-pipelines) · State: Todo · Parent: MAT-43

#### 1. Deciding what the reader should learn from a chart

The performance story is an improvement that still misses its target. A chart should show both facts. Order validation is a different story: accepted and excluded orders share one source-order denominator.

Combining unrelated units or treating quarantine events as rejected orders would change the meaning of the evidence.

#### 2. Translating evidence into a visual

The guide supplies dated chart data. Performance axes need database milliseconds and a target line; order outcomes need counts; recovery belongs in its own timing context.

The Planning, Design and Implementation flows similarly need inputs, decisions and rework arrows. Proposed review gates should look distinct from the executable ingestion path.

#### 3. What completes the explanation

The resulting visuals should preserve dates, workload boundaries, units and source references. Their purpose is understanding, not making the results appear stronger. Creating native charts/boards remains open; no new performance or recovery measurement is implied.

**Source basis:** 07 guide chart tables; analytics_comparison.json; full_ingestion.json; new process-flow document.

[Related project explanation](https://linear.app/matthewspace/document/07-final-guide-portfolio-dbdiagram-miro-and-documentation-upkeep-dabb5195eda3).

## MAT-92 — Verify contribution disclosure and employer walkthrough

[Open in Linear](https://linear.app/matthewspace/issue/MAT-92/verify-contribution-disclosure-and-employer-walkthrough) · State: Todo · Parent: MAT-43

#### 1. Establishing ownership before presenting the work

A portfolio statement should describe contributions the owner can explain and defend. Git history and project artifacts provide context, but they do not automatically establish the exact human/AI division of work.

The OpenAI-assisted label should therefore be supported by a clear contribution statement rather than a claim of sole authorship.

#### 2. Building the walkthrough around engineering judgment

A useful two-minute explanation begins with buyer identity and financial completeness, then connects the model, quarantine policy and transaction boundaries to their evidence.

The unmet analytical target and operational gaps belong in that explanation. They show what remains to investigate rather than something to hide behind a technology list.

#### 3. Preparing a defensible employer handoff

The final outcome should include confirmed contribution wording, accessible code/evidence links and a rehearsed account of the main tradeoffs. Production users, commercial operation and superiority over other candidates are not established by this project. Precise contribution attribution remains [TODO: verify].

**Source basis:** Git history; OpenAI-assisted project documentation; 07 guide.

[Related project explanation](https://linear.app/matthewspace/document/07-final-guide-portfolio-dbdiagram-miro-and-documentation-upkeep-dabb5195eda3).
