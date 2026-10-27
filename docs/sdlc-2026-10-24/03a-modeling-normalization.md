# Data modeling and normalization
Reviewed: October 24, 2026 (Asia/Manila). Code baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`.

## 1. Model levels
Data modeling describes entities, their relationships, and how the database stores them.

| Level | Question answered | OLISTCORE deliverable |
|---|---|---|
| Conceptual model | What business concepts exist and how do they relate? | Buyer, order, item, seller, product, payment allocation, status event, demonstration liability |
| Logical model | What are the entities, attributes, keys, and relationship cardinalities? | Relations and keys below; no PostgreSQL-specific storage decisions required |
| Physical model | How does PostgreSQL implement the logical design? | SQL types, constraints, indexes, triggers and migrations; full DBML in page 03 |

Cardinality describes how many rows can relate to another row. These models describe the reviewed implementation. They do not establish a historical sequence of design approvals.

## 2. Conceptual model
| Business concept | Meaning | Relationship |
|---|---|---|
| Buyer | Canonical customer identity | Places orders |
| Order | Marketplace purchase header | Contains items and has payment allocations |
| Order item | One numbered purchased line | References one product and one seller |
| Product | Product metadata | Can appear on many order items |
| Seller | Marketplace merchant | Can supply many order items |
| Payment allocation | One recorded method/amount allocation | Belongs to an order; may have a demonstration liability |
| Status event | Observed order-status change or baseline | Belongs to an order; may identify a buyer actor |
| Demonstration liability | Recorded obligation created at API checkout | Belongs to one allocation; pending, settled or voided |

```mermaid
flowchart LR
  B[Buyer] -->|places| O[Order]
  O -->|contains| I[Order item]
  I -->|references| P[Product]
  I -->|supplied by| S[Seller]
  O -->|has| A[Payment allocation]
  A -->|may have| L[Demonstration liability]
  O -->|has history| E[Status event]
  B -->|may act on| E
```

This view omits technical keys/types. Migration tracking is an operational concept and belongs in the physical reference. No gateway, inventory or refund entity is implied.

## 3. Logical model
A primary key (PK) identifies a row. A foreign key (FK) references another relation. A composite key uses more than one attribute.

| Relation | Identifier | Other attributes |
|---|---|---|
| users | user_id | user_unique_id, zip_code_prefix, city, state |
| sellers | seller_id | zip_code_prefix, city, state |
| products | product_id | category_name, name_length, description_length, photos_qty, weight_g, length_cm, height_cm, width_cm |
| orders | order_id | user_id FK, customer_token, status, purchase_timestamp, approved_at, delivered_carrier_date, delivered_customer_date, estimated_delivery_date |
| order_items | (order_id, order_item_id) | product_id FK, seller_id FK, shipping_limit_date, price, freight_value |
| order_payments | (order_id, payment_sequential) | payment_type, payment_installments, payment_value |
| order_status_events | event_id | order_id FK, old_status, new_status, changed_at, reason, actor_user_id FK, database_actor |
| order_liabilities | (order_id, payment_sequential) | amount, status, voided_at |

| Parent → child | Children per parent allowed by keys/FKs | Parent requirement per child |
|---|---|---|
| users → orders | 0..many | Exactly 1 buyer |
| orders → order_items | 0..many | Exactly 1 order |
| orders → order_payments | 0..many | Exactly 1 order |
| products → order_items | 0..many | Exactly 1 product |
| sellers → order_items | 0..many | Exactly 1 seller |
| orders → order_status_events | 0..many through FK structure | Exactly 1 order |
| users → order_status_events as actor | 0..many | 0..1 buyer actor |
| order_payments → order_liabilities | 0..1 | Exactly 1 allocation through the composite FK |

The checkout procedure and accepted ingestion require at least one item and one payment, but an FK alone does not enforce a minimum child count. The audit trigger records inserts/status changes; migration 004 backfills a baseline for preexisting orders. Historical imports do not create liabilities.

```mermaid
erDiagram
  USERS ||--o{ ORDERS : places
  ORDERS ||--o{ ORDER_ITEMS : contains
  PRODUCTS ||--o{ ORDER_ITEMS : referenced_by
  SELLERS ||--o{ ORDER_ITEMS : supplies
  ORDERS ||--o{ ORDER_PAYMENTS : allocated_to
  ORDERS ||--o{ ORDER_STATUS_EVENTS : records
  USERS o|--o{ ORDER_STATUS_EVENTS : actor
  ORDER_PAYMENTS ||--o| ORDER_LIABILITIES : may_have
```

The diagram describes the logical FK cardinalities. Optional child counts do not imply that normal API checkout permits an empty order.

## 4. Physical model
| Logical choice | PostgreSQL implementation | Source |
|---|---|---|
| Entity identifiers | UUID; generated defaults on master/order PKs | migration 001 |
| Line/allocation identity | Composite PKs; positive SMALLINT sequence | migration 001 |
| Exact money | NUMERIC(10,2); nonnegative and non-NaN checks | migrations 001, 003, 005 |
| Event identity | BIGINT GENERATED ALWAYS AS IDENTITY | migration 003 |
| Time instants | TIMESTAMPTZ; loader converts source times to UTC | SQL + prepare_data |
| Retained relationships | ON DELETE RESTRICT on final business FKs | migrations 001, 003 |
| Retained order header | prevent_order_delete trigger | migration 003 |
| Audit history | record_order_status trigger; baseline backfill | migrations 003–005 |
| Buyer source identity | UNIQUE(user_unique_id); SQL nullable, loader required | migration 001 + cleaner |
| Profile access | (user_id, purchase_timestamp DESC, order_id) B-tree index | migration 004 |
| Migration history | schema_migrations(name, checksum, applied_at) | scripts/migrate.py |

UUID means Universally Unique Identifier. NUMERIC stores exact decimal numbers. TIMESTAMPTZ stores an instant with timezone-aware input/output handling. UTC means Coordinated Universal Time. See page 03 for all indexes, FK references and the full physical DBML. See 03B for every column.

## 5. What “1NF to 3NF” means here
Normalization organizes relations to reduce duplicated facts and update anomalies. An anomaly is an unwanted insert, update or deletion effect caused by the arrangement of data.

**Evidence boundary:** the repository receives six already-separated CSVs. It does not contain runnable migrations that materialize a giant 1NF table, then a 2NF schema, then a 3NF schema. The stages below explain how the final design avoids those dependencies. They are explanatory relations built from existing fields, not additional implemented tables.

| Stage | Rule | OLISTCORE explanation |
|---|---|---|
| First Normal Form (1NF) | One value per attribute at the chosen grain; no repeating column groups | Item and payment arrays become independent rows with sequence keys |
| Second Normal Form (2NF) | 1NF plus no non-key fact depending on only part of a candidate key | Move order-header facts out of item/payment-grain relations |
| Third Normal Form (3NF) | 2NF plus removal of non-key-to-non-key dependencies under the stated entity model | Keep buyer, product and seller attributes in their own relations |

A candidate key is a minimal attribute set that uniquely identifies a row. A functional dependency X → Y means that one value of X determines one value of Y in the relation. A partial dependency uses only part of a composite candidate key. A transitive dependency reaches a non-key fact through another non-key attribute.

## 6. Step 1 — Establish 1NF and separate independent facts
An order can have multiple items and multiple payments. Do not create columns item_1, item_2 or payment_1, payment_2. The current design uses:

| Relation | Grain / identity |
|---|---|
| orders | One order / order_id |
| order_items | One numbered item / (order_id, order_item_id) |
| order_payments | One numbered allocation / (order_id, payment_sequential) |

Illustrative 1NF starting points for the next steps:
- ItemFlat(order_id, order_item_id, user_id, customer_token, status, purchase_timestamp, product_id, product attributes, seller_id, seller attributes, shipping_limit_date, price, freight_value).
- PaymentFlat(order_id, payment_sequential, user_id, customer_token, status, purchase_timestamp, payment_type, payment_installments, payment_value).

ItemFlat and PaymentFlat are teaching notation only. Their keys assume the same item/allocation grain as the implemented tables.

Why two relations? A direct item-to-payment join on order_id produces item-count × payment-count rows. A two-item/two-payment order produces four joined rows. That is an illustrative count, not a source-data measurement. Separate grains avoid treating each payment as an item fact. Analytical queries still need preaggregation or deduplicated order keys to prevent double counting.

## 7. Step 2 — Remove partial dependencies for 2NF
| Explanatory dependency | Problem in the flat relation | Separation used by the final design |
|---|---|---|
| order_id → status, purchase_timestamp, user_id, customer_token | Header facts repeat for each item/allocation; they depend on only order_id | orders |
| (order_id, order_item_id) → product_id, seller_id, price, freight_value, shipping_limit_date | Line facts need the complete item key | Keep in order_items |
| (order_id, payment_sequential) → payment_type, payment_installments, payment_value | Allocation facts need the complete allocation key | Keep in order_payments |

After extracting the header, an explanatory 2NF item relation could still carry product/seller metadata. Those attributes depend on product_id/seller_id, not on a subset of (order_id, order_item_id). Their removal is the 3NF step.

Benefits: update order status once; preserve distinct line prices/freight; keep payment sequence independent of installment count. Renaming columns, casting types or removing duplicate rows alone does not establish 2NF.

## 8. Step 3 — Remove transitive dependencies for 3NF
| Explanatory dependency chain | Attributes placed in a master | Reference retained in the fact/header |
|---|---|---|
| Item key → product_id → product metadata | products: category, lengths, dimensions, weight, photos | order_items.product_id |
| Item key → seller_id → seller geography | sellers: ZIP, city, state | order_items.seller_id |
| order_id → user_id → canonical buyer attributes | users: source unique identity and selected geography | orders.user_id |

Line price stays on order_items: the implementation does not treat it as a fixed product catalog price. Likewise shipping_limit_date and freight_value remain line facts.

The buyer mapping is an implemented identity-resolution policy:
1. Read source customer_id tokens and customer_unique_id values.
2. Group valid customer records by customer_unique_id.
3. Choose one coherent address tuple using lexicographic order.
4. Generate a user UUID for preparation and retain customer_id as orders.customer_token.
5. At load time reuse the persisted user UUID by user_unique_id.
6. Reference users through orders.user_id.

Evidence: prepare_data and load_data in olist_cleaner.py. The address tuple is not the latest residence. Source customer_token is lineage; it is not a bearer credential.

## 9. Before/after effect
| Duplicated fact in the explanatory flat relation | Anomaly avoided | Final location |
|---|---|---|
| Order status on every item/payment row | Inconsistent header updates | orders.status |
| Product dimensions on every purchased line | Conflicting product descriptions | products |
| Seller geography on every purchased line | Multiple conflicting seller copies | sellers |
| Canonical buyer geography on every order | Repeated identity/address facts | users |
| Payment amount joined onto every item | Multiplied financial aggregation | Separate order_payments grain plus query safeguards |

## 10. Limits of the normalization claim
The six core tables follow a 3NF-oriented entity design under the dependencies described above. This is not a formal proof against every possible real-world dependency.

- SQL users.user_unique_id allows NULL even though the loader requires a source ID. Do not describe it as an unconditional SQL candidate key.
- No ZIP → city/state dependency is declared. Do not invent a geography dimension or assume postal uniqueness.
- The source token-to-buyer mapping is validated during ingestion, but no token master/FK enforces that mapping for every direct SQL/API insertion.
- order_liabilities.amount deliberately copies the checkout allocation amount. This is a demonstration lifecycle value; no cross-table equality constraint continuously enforces it.
- Audit events preserve observed history, including database actor and optional buyer actor. They are not a reconstructed full lifecycle.
- archive/003_staging.sql is superseded. Its independent MIN address selections differ from the current coherent-tuple policy and must not be presented as the active transformation.

A stricter formal normalization assessment under additional business rules is [TODO: verify]. No schema change is included in this documentation update.

## 11. Diagram handoff
Use three separate frames:
1. Conceptual: business names and labeled relationships from section 2; no SQL types.
2. Logical: entity attributes, keys, and section 3 cardinalities.
3. Physical: import page 03 DBML into dbdiagram; verify all nine tables and eight references.

For a normalization flow, draw Explanatory item/payment flat relations → Extract orders (2NF) → Extract product/seller/buyer masters (3NF) → Existing core schema. Label the first two stages “explanation only; not materialized in code.” Add source-file references beside the final stage.
