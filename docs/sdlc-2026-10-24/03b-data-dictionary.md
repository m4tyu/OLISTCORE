# Data dictionary
Reviewed: October 24, 2026 (Asia/Manila). Baseline: `b9ebe6284264beadb1ee4599cc7d557466efc4eb`.

## 1. How to read this dictionary
A data dictionary defines each field's meaning, lineage, type, nullability, default, and validation. Lineage identifies where a value originates.

This reference covers **55 columns across nine tables** after migrations 001–005 and the migration runner. NULL means missing/unknown. “None” under Default means no SQL default is declared. A SQL default generally applies when a column is omitted, not when explicit NULL is supplied.

PK = primary key; FK = foreign key; UNIQUE = uniqueness constraint; RESTRICT = reject deletion of a referenced parent. UUID = Universally Unique Identifier. SQL = Structured Query Language. TIMESTAMPTZ = PostgreSQL timestamp with time zone. SMALLINT/INTEGER/BIGINT = signed 16/32/64-bit integer types. VARCHAR(n) limits text length; CHAR(n) is fixed-width. NUMERIC(10,2) allows ten total digits, two fractional digits. JWT = JSON Web Token. API = application programming interface.

“SQL nullable” describes database DDL. Loader/API requirements can be stricter and are identified separately. These differences are deliberate documentation facts, not additional database constraints.

## 2. users
One canonical buyer. Source: olist_customers_dataset.csv; generated/reused identity in prepare_data/load_data. SQL: migration 001.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `user_id` | Internal buyer identity; generated during preparation, reused by source identity on load | UUID | No | gen_random_uuid() | PK; referenced by orders and optional audit actor |
| `user_unique_id` | customer_unique_id; source canonical buyer identity | VARCHAR(64) | Yes | None | UNIQUE; loader requires nonblank, at most 64 characters |
| `zip_code_prefix` | customer_zip_code_prefix; part of selected coherent address | CHAR(5) | Yes | None | Five digits; loader pads with leading zeros |
| `city` | customer_city; selected address city | VARCHAR(64) | Yes | None | Loader trims, requires nonblank and length ≤64 |
| `state` | customer_state; selected address state | CHAR(2) | Yes | None | Two uppercase letters; loader trims/uppercases |

## 3. sellers
One source seller. Source: olist_sellers_dataset.csv. SQL: migration 001.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `seller_id` | seller_id parsed as UUID; source ID retained by loader | UUID | No | gen_random_uuid() | PK; referenced by order_items |
| `zip_code_prefix` | seller_zip_code_prefix | CHAR(5) | Yes | None | Five digits; loader zero-pads |
| `city` | seller_city | VARCHAR(64) | Yes | None | Loader requires trimmed nonblank city, length ≤64 |
| `state` | seller_state | CHAR(2) | Yes | None | Two uppercase letters |

## 4. products
One source product. Source: olist_products_dataset.csv. SQL: migration 001. The source misspellings *_lenght are intentional mappings. Optional invalid integers become NULL with normalization events.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `product_id` | product_id parsed as UUID; source ID retained | UUID | No | gen_random_uuid() | PK; referenced by order_items |
| `category_name` | product_category_name; category label | VARCHAR(64) | Yes | None | Empty becomes NULL; loader rejects labels longer than 64 |
| `name_length` | product_name_lenght; source name-length metadata | INTEGER | Yes | None | ≥0 when present |
| `description_length` | product_description_lenght; source description-length metadata | INTEGER | Yes | None | ≥0 when present |
| `photos_qty` | product_photos_qty; source photo count | INTEGER | Yes | None | ≥0 when present |
| `weight_g` | product_weight_g; weight in grams | INTEGER | Yes | None | >0 when present |
| `length_cm` | product_length_cm; length in centimeters | INTEGER | Yes | None | >0 when present |
| `height_cm` | product_height_cm; height in centimeters | INTEGER | Yes | None | >0 when present |
| `width_cm` | product_width_cm; width in centimeters | INTEGER | Yes | None | >0 when present |

## 5. orders
One imported or API-created order. Source: olist_orders_dataset.csv plus customer identity mapping; checkout uses sp_place_order. SQL: migrations 001, 003–004.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `order_id` | Source order_id on import; procedure-generated ID at checkout | UUID | No | gen_random_uuid() | PK; order deletion trigger rejects hard deletes |
| `user_id` | Source customer token → source buyer identity → stored canonical user | UUID | No | None | FK → users.user_id; RESTRICT |
| `customer_token` | Source customer_id on import; required checkout input | UUID | No | None | Lineage value; no token master FK or UNIQUE constraint; not a JWT |
| `status` | order_status on import; created at checkout | VARCHAR(32) | No | None | Eight allowed statuses; trigger records inserts/status changes |
| `purchase_timestamp` | order_purchase_timestamp; checkout uses CURRENT_TIMESTAMP | TIMESTAMPTZ | No | CURRENT_TIMESTAMP | Loader requires valid purchase date |
| `approved_at` | order_approved_at | TIMESTAMPTZ | Yes | None | Optional approval instant |
| `delivered_carrier_date` | order_delivered_carrier_date | TIMESTAMPTZ | Yes | None | Optional carrier handoff instant |
| `delivered_customer_date` | order_delivered_customer_date | TIMESTAMPTZ | Yes | None | Optional customer-delivery instant |
| `estimated_delivery_date` | order_estimated_delivery_date; required checkout estimate | TIMESTAMPTZ | Yes | None | SQL nullable; checkout requires non-null; API requires aware datetime |

## 6. order_items
One line within an order. Source: olist_order_items_dataset.csv or checkout items. SQL: migrations 001, 003, 005.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `order_id` | Source/order procedure header ID | UUID | No | None | Composite PK part; FK → orders.order_id; RESTRICT |
| `order_item_id` | order_item_id; line sequence within the order | SMALLINT | No | None | Composite PK part; 1–32767 |
| `product_id` | Source/item product reference | UUID | No | None | FK → products.product_id; RESTRICT |
| `seller_id` | Source/item seller reference | UUID | No | None | FK → sellers.seller_id; RESTRICT |
| `shipping_limit_date` | Source/item shipping deadline | TIMESTAMPTZ | Yes | CURRENT_TIMESTAMP + INTERVAL '3 days' | SQL default when omitted; procedure coalesces missing/NULL to default; importer may preserve NULL |
| `price` | Source/item price allocation | NUMERIC(10,2) | No | None | Finite/nonnegative; maximum 99,999,999.99; line fact |
| `freight_value` | Source/item freight allocation | NUMERIC(10,2) | No | None | Finite/nonnegative; not net freight margin |

## 7. order_payments
One allocation within an order. Source: olist_order_payments_dataset.csv or checkout payments. SQL: migrations 001, 003, 005.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `order_id` | Source/order procedure header ID | UUID | No | None | Composite PK part; FK → orders.order_id; RESTRICT |
| `payment_sequential` | Source/payment allocation sequence | SMALLINT | No | None | Composite PK part; 1–32767; independent of installments |
| `payment_type` | Source/payment method label | VARCHAR(32) | No | None | credit_card, boleto, voucher, debit_card, not_defined |
| `payment_installments` | Source/payment installment count | SMALLINT | No | None | 1–32767; historical source 0 normalizes to 1 with event |
| `payment_value` | Source/payment allocated amount | NUMERIC(10,2) | No | None | Finite/nonnegative; allocations preserved on cancellation |

## 8. order_status_events
One observed status event. Created by trigger or migration-004 baseline backfill, not from a separate CSV. SQL: migrations 003–005.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `event_id` | Generated event identity | BIGINT | No | GENERATED ALWAYS AS IDENTITY | PK; not an order-local sequence |
| `order_id` | Order whose status was observed | UUID | No | None | FK → orders.order_id; RESTRICT |
| `old_status` | Previous status; NULL on insertion/baseline | VARCHAR(32) | Yes | None | No separate status-domain CHECK |
| `new_status` | Observed current order status | VARCHAR(32) | No | None | No separate status-domain CHECK |
| `changed_at` | Observed event time; baseline insertion time for backfill | TIMESTAMPTZ | No | clock_timestamp() | Does not reconstruct earlier historical transitions |
| `reason` | Cancellation transaction setting; baseline explanation; otherwise optional | TEXT | Yes | None | Procedure validates cancellation reason 1–500 characters; table has no length CHECK |
| `actor_user_id` | Optional buyer actor from transaction context | UUID | Yes | None | FK → users.user_id; RESTRICT |
| `database_actor` | Database session actor | TEXT | No | session_user | Records session identity; differs from buyer actor |

## 9. order_liabilities
One demonstration obligation per payment allocation. Checkout populates; historical loader does not. SQL: migrations 003, 005.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `order_id` | Order ID copied from checkout allocation | UUID | No | None | Composite PK part; composite FK with payment_sequential |
| `payment_sequential` | Checkout allocation sequence | SMALLINT | No | None | Composite PK/FK part → order_payments; RESTRICT; valid allocation supplies positive sequence |
| `amount` | Checkout copies order_payments.payment_value | NUMERIC(10,2) | No | None | Finite/nonnegative; no ongoing cross-table equality constraint |
| `status` | Demonstration obligation state | TEXT | No | 'pending' | pending, settled, voided; no supplied settlement API |
| `voided_at` | Time pending obligation was voided during cancellation | TIMESTAMPTZ | Yes | None | Present iff status='voided'; settled obligation is not refunded |

## 10. schema_migrations
One tracked migration file. Created by scripts/migrate.py, not by a source CSV. No business FK.

| Column | Meaning / lineage | SQL type | SQL NULL? | SQL default | Key / validation / boundary |
|---|---|---|---|---|---|
| `name` | Migration filename | TEXT | No | None | PK; filename orders migration processing |
| `checksum` | SHA-256 of migration file bytes | TEXT | No | None | Runner rejects changed applied-file checksum; table has no hash-format CHECK |
| `applied_at` | Time migration/adoption record was written | TIMESTAMPTZ | No | now() | Legacy adoption records assertion time, not original historical deployment time |

## 11. Shared domains and cross-row rules
| Domain / rule | Exact implementation |
|---|---|
| Order statuses | created, approved, invoiced, processing, shipped, delivered, canceled, unavailable |
| Cancellation transitions | created/approved/invoiced/processing → canceled through the procedure |
| Money balance | sum(item price + freight) equals sum(payment_value); checked by loader/procedure, not a cross-table CHECK |
| Monetary precision | Loader/API/procedure validate scale before insertion; direct NUMERIC column assignment may round overprecision, so table type alone is not the rejection mechanism |
| Timezone | Loader defaults naive source timestamps to America/Sao_Paulo, converts to UTC; source timezone correctness [TODO: verify] |
| Geography | Five-digit ZIP, two uppercase state letters; loader selects one coherent buyer address tuple |
| Optional product integers | Unknown/invalid values become NULL with a normalization event |
| Historical liabilities | No rows fabricated during historical ingestion |
| Retention | Order delete trigger; business FKs restrict parent deletion |
| Currency | No currency column or explicit currency validation exists; denomination [TODO: verify] before labeling charts |
| Audit access | Trigger uses restricted definer privileges; ingestion cannot directly insert audit events after migration 005 |

UTC means Coordinated Universal Time. SHA-256 is the checksum algorithm used to detect changed migration file bytes. Physical indexes and complete DBML remain in page 03.

## 12. Coverage and maintenance
| Table | Documented columns |
|---|---:|
| users | 5 |
| sellers | 4 |
| products | 9 |
| orders | 9 |
| order_items | 7 |
| order_payments | 5 |
| order_status_events | 8 |
| order_liabilities | 5 |
| schema_migrations | 3 |
| Total | 55 |

Update this dictionary after schema, ingestion or API-contract changes. Compare against migrations and scripts/migrate.py; refresh the physical DBML; preserve the distinction between database enforcement and application policy.
