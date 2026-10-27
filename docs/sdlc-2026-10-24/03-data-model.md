# Data model

Reviewed: October 24, 2026. Baseline: `b9ebe6284264beadb1ee4599cc7d567466efc4eb`.

## Detailed modeling references

Read [03A — Models and 1NF–3NF](https://linear.app/matthewspace/document/03a-conceptual-logical-physical-models-and-1nf-3nf-50bae1e47f2d) for the conceptual, logical and physical levels and the normalization walkthrough. Read [03B — Full Data Dictionary](https://linear.app/matthewspace/document/03b-data-dictionary-every-column-and-validation-rule-3510e38e3003) for all 55 columns, including meaning, lineage, SQL types, defaults and constraints.

The compact dictionary below remains a summary. The runnable schema is defined by migrations, not by explanatory normalization stages.

## 1. Keys, grain, and normalization

A primary key (PK) uniquely identifies a row. A foreign key (FK) requires a referenced row to exist. Grain describes what one row represents. Third Normal Form (3NF) separates entity attributes from facts that depend on other entities.

Product/seller attributes belong in master tables. In a flattened item relation, they depend transitively on product_id/seller_id. Those identifiers are not subsets of the item composite PK. Do not describe this as a partial-key dependency.

| Table | Grain | PK | Relationships |
| -- | -- | -- | -- |
| users | One canonical source buyer | user_id | user_unique_id is unique; orders/audit actors reference user_id |
| sellers | One source seller | seller_id | Referenced by order_items |
| products | One source product | product_id | Referenced by order_items |
| orders | One source/imported or API-created order | order_id | user_id → users |
| order_items | One item sequence within an order | (order_id, order_item_id) | orders, products, sellers |
| order_payments | One payment allocation within an order | (order_id, payment_sequential) | orders |
| order_status_events | One observed/baseline status event | event_id | orders; nullable actor_user_id → users |
| order_liabilities | One demonstration obligation per payment allocation | (order_id, payment_sequential) | Composite FK → order_payments |
| schema_migrations | One applied migration file | name | Operational tracking; no business FK |

All listed business FKs use ON DELETE RESTRICT in the final schema. A trigger separately rejects order-header deletion.

## 2. Source-to-target mapping

| Required file in data/raw | Source identifiers | Target |
| -- | -- | -- |
| olist_customers_dataset.csv | customer_unique_id; customer_id token | users; orders.customer_token via mapping |
| olist_sellers_dataset.csv | seller_id | sellers |
| olist_products_dataset.csv | product_id | products |
| olist_orders_dataset.csv | order_id; customer_id | orders |
| olist_order_items_dataset.csv | order_id + order_item_id | order_items |
| olist_order_payments_dataset.csv | order_id + payment_sequential | order_payments |

Geolocation, reviews and category translation files may be present locally but are not consumed by this loader. Historical ingestion does not populate order_liabilities. Order triggers generate status events. Historical baseline events do not reconstruct unknown past transitions.

## 3. Column dictionary

A nullable field may contain SQL NULL, meaning unknown/missing. UUID and monetary precision are defined in page 02. TIMESTAMPTZ stores a time instant; display timezone depends on the connection.

| Table | Columns and types | Null/default/check details |
| -- | -- | -- |
| users | user_id UUID; user_unique_id VARCHAR(64); zip_code_prefix CHAR(5); city VARCHAR(64); state CHAR(2) | user_id PK defaults random UUID; remaining fields nullable; source ID unique; ZIP 5 digits; state 2 uppercase letters |
| sellers | seller_id UUID; zip_code_prefix CHAR(5); city VARCHAR(64); state CHAR(2) | PK defaults random UUID; geography nullable with ZIP/state format checks |
| products | product_id UUID; category_name VARCHAR(64); name_length, description_length, photos_qty, weight_g, length_cm, height_cm, width_cm INTEGER | PK defaults random UUID; attributes nullable; name/description/photo counts ≥0; dimensions/weight >0 |
| orders | order_id UUID; user_id UUID; customer_token UUID; status VARCHAR(32); purchase_timestamp, approved_at, delivered_carrier_date, delivered_customer_date, estimated_delivery_date TIMESTAMPTZ | order_id defaults random UUID; user/token/status/purchase required; purchase defaults current timestamp; other dates nullable |
| order_items | order_id UUID; order_item_id SMALLINT; product_id UUID; seller_id UUID; shipping_limit_date TIMESTAMPTZ; price, freight_value NUMERIC(10,2) | All required except shipping date; date defaults now +3 days when omitted at table boundary; sequence >0; money nonnegative and finite |
| order_payments | order_id UUID; payment_sequential SMALLINT; payment_type VARCHAR(32); payment_installments SMALLINT; payment_value NUMERIC(10,2) | All required; sequence/installments ≥1; enumerated method; money nonnegative and finite |
| order_status_events | event_id BIGINT identity; order_id UUID; old_status, new_status VARCHAR(32); changed_at TIMESTAMPTZ; reason TEXT; actor_user_id UUID; database_actor TEXT | old_status/reason/actor nullable; others required; time defaults clock_timestamp(); database actor defaults session_user |
| order_liabilities | order_id UUID; payment_sequential SMALLINT; amount NUMERIC(10,2); status TEXT; voided_at TIMESTAMPTZ | All required except voided_at; status defaults pending; pending/settled/voided; voided iff voided_at is present; amount nonnegative/finite |
| schema_migrations | name TEXT; checksum TEXT; applied_at TIMESTAMPTZ | All required; applied_at defaults now(); checksum records SHA-256 of migration bytes |

SMALLINT is a signed 16-bit integer. Sequence checks allow 1–32767. Status values: created, approved, invoiced, processing, shipped, delivered, canceled, unavailable. Audit old/new status fields have no independent status CHECK; they record trigger observations.

Database nullability and loader policy differ: the loader requires a valid source buyer ID and geography even though some master fields are nullable in SQL. It converts invalid optional product metadata to NULL and records normalization events.

## 4. Validation and reconciliation

| Rule | Action | Evidence |
| -- | -- | -- |
| Missing required CSV columns | Abort preparation | REQUIRED column map |
| Ambiguous duplicate customer token | Reject ambiguous records | duplicate_customer_token event/test |
| Invalid source UUID/reference/date | Reject record; poison related order where applicable | Cleaner validation |
| Invalid optional product integer | Preserve NULL, record normalized event | unknown\_\* events |
| Historical installment count 0 | Normalize to 1 with event | zero_installments_to_one |
| Duplicate child PK / invalid child | Quarantine whole parent order and children | duplicate-child test |
| Missing item/payment side or unequal totals | Quarantine order; do not repair money | reconciliation tests |
| Repeated load | Conflict-ignore; reuse buyer IDs; skip children of existing orders | PostgreSQL rerun test |

Naive source dates use America/Sao_Paulo by default, then convert to Coordinated Universal Time (UTC). Ambiguous/nonexistent local times are invalid. Dataset timezone correctness is \[TODO: verify\]. Address selection is deterministic; it is not an address-history system.

## 5. Index inventory

B-tree indexes support ordered lookups. PK/unique constraints create their own indexes.

| Index | Columns / purpose |
| -- | -- |
| Master PKs and users source uniqueness | Entity/source lookup |
| Item/payment/liability composite PKs | Per-order sequence identity |
| idx_orders_user_id | Buyer orders |
| idx_orders_profile_history | user_id, purchase_timestamp DESC, order_id |
| idx_order_items_product_id | Product references |
| idx_order_items_seller_id | Seller references |
| idx_order_payments_payment_type | Payment-method lookup |
| idx_order_events_history | order_id, changed_at, event_id |

The profile-history index may overlap the single-column buyer index for some workloads. Keep/remove decisions require plans and measurements. An index orders index entries; it does not physically sort table heap rows.

## 6. Diagram source

The complete checked-in Database Markup Language (DBML) follows below. DBML describes tables and relationships for schema diagrams. Source: docs/schema.dbml, generated by scripts/export_dbml.py.

It omits database defaults/identity details and does not preserve descending index order in its index declaration. Use the SQL migrations and dictionary above for those semantics. Refresh it from a migrated database after schema changes. The final owner guide explains import and review.

```dbml
Project olistcore {
  database_type: 'PostgreSQL'
}

Table order_items {
  order_id uuid [not null]
  order_item_id smallint [not null]
  product_id uuid [not null]
  seller_id uuid [not null]
  shipping_limit_date timestamptz
  price numeric(10,2) [not null]
  freight_value numeric(10,2) [not null]
  indexes {
    (order_id, order_item_id) [pk]
    (product_id) [name: 'idx_order_items_product_id']
    (seller_id) [name: 'idx_order_items_seller_id']
  }
  Note: 'price <> \'NaN\'::numeric AND freight_value <> \'NaN\'::numeric; freight_value >= 0.00; order_item_id > 0; price >= 0.00'
}

Table order_liabilities {
  order_id uuid [not null]
  payment_sequential smallint [not null]
  amount numeric(10,2) [not null]
  status text [not null]
  voided_at timestamptz
  indexes {
    (order_id, payment_sequential) [pk]
  }
  Note: 'amount <> \'NaN\'::numeric; amount >= 0::numeric; (status = \'voided\'::text) = (voided_at IS NOT NULL); status = ANY (ARRAY[\'pending\'::text, \'settled\'::text, \'voided\'::text])'
}

Table order_payments {
  order_id uuid [not null]
  payment_sequential smallint [not null]
  payment_type varchar(32) [not null]
  payment_installments smallint [not null]
  payment_value numeric(10,2) [not null]
  indexes {
    (order_id, payment_sequential) [pk]
    (payment_type) [name: 'idx_order_payments_payment_type']
  }
  Note: 'payment_value <> \'NaN\'::numeric; payment_installments >= 1; payment_sequential > 0; payment_type::text = ANY (ARRAY[\'credit_card\'::character varying, \'boleto\'::character varying, \'voucher\'::character varying, \'debit_card\'::character varying, \'not_defined\'::character varying]::text[]); payment_value >= 0.00'
}

Table order_status_events {
  event_id bigint [pk, not null]
  order_id uuid [not null]
  old_status varchar(32)
  new_status varchar(32) [not null]
  changed_at timestamptz [not null]
  reason text
  actor_user_id uuid
  database_actor text [not null]
  indexes {
    (order_id, changed_at, event_id) [name: 'idx_order_events_history']
  }
}

Table orders {
  order_id uuid [pk, not null]
  user_id uuid [not null]
  customer_token uuid [not null]
  status varchar(32) [not null]
  purchase_timestamp timestamptz [not null]
  approved_at timestamptz
  delivered_carrier_date timestamptz
  delivered_customer_date timestamptz
  estimated_delivery_date timestamptz
  indexes {
    (user_id, purchase_timestamp, order_id) [name: 'idx_orders_profile_history']
    (user_id) [name: 'idx_orders_user_id']
  }
  Note: 'status::text = ANY (ARRAY[\'delivered\'::character varying, \'shipped\'::character varying, \'processing\'::character varying, \'canceled\'::character varying, \'unavailable\'::character varying, \'invoiced\'::character varying, \'approved\'::character varying, \'created\'::character varying]::text[])'
}

Table products {
  product_id uuid [pk, not null]
  category_name varchar(64)
  name_length integer
  description_length integer
  photos_qty integer
  weight_g integer
  length_cm integer
  height_cm integer
  width_cm integer
  Note: 'description_length >= 0; height_cm > 0; length_cm > 0; name_length >= 0; photos_qty >= 0; weight_g > 0; width_cm > 0'
}

Table schema_migrations {
  name text [pk, not null]
  checksum text [not null]
  applied_at timestamptz [not null]
}

Table sellers {
  seller_id uuid [pk, not null]
  zip_code_prefix char(5)
  city varchar(64)
  state char(2)
  Note: 'state ~ \'^[A-Z]{2}$\'::text; zip_code_prefix ~ \'^[0-9]{5}$\'::text'
}

Table users {
  user_id uuid [pk, not null]
  user_unique_id varchar(64) [unique]
  zip_code_prefix char(5)
  city varchar(64)
  state char(2)
  indexes {
  }
  Note: 'state ~ \'^[A-Z]{2}$\'::text; zip_code_prefix ~ \'^[0-9]{5}$\'::text'
}

Ref: order_items.order_id > orders.order_id [delete: restrict]
Ref: order_items.product_id > products.product_id [delete: restrict]
Ref: order_items.seller_id > sellers.seller_id [delete: restrict]
Ref: order_liabilities.(order_id, payment_sequential) > order_payments.(order_id, payment_sequential) [delete: restrict]
Ref: order_payments.order_id > orders.order_id [delete: restrict]
Ref: order_status_events.actor_user_id > users.user_id [delete: restrict]
Ref: order_status_events.order_id > orders.order_id [delete: restrict]
Ref: orders.user_id > users.user_id [delete: restrict]
```
