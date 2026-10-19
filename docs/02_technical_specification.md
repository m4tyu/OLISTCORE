# Technical Specification: Olist Relational Database Architecture

## 1. Definition of Terms

- **Conceptual Data Model:** High-level operational representation mapping core business entities, their semantic domain boundaries, and conceptual relationships independent of software platforms, storage layout, or database engines.
- **Logical Data Model:** Tech-stack agnostic structural schema formalizing entity attributes, primary key declarations, foreign key relationships, cardinalities, and normal form constraints (1NF through 3NF) without vendor-specific storage physicalization.
- **Physical Data Model:** Concrete implementation blueprint tailored to PostgreSQL 16+, specifying physical engine data types, explicit byte alignments, disk page storage structures, B-Tree index compaction, declarative `CHECK` constraints, and foreign key cascades.
- **Weak Entity & Composite Primary Key:** A weak entity lacks autonomous existence without a parent strong entity. In relational theory, its identifying candidate key relies on a composite primary key formed by combining the parent's primary key (foreign key component) with a local discriminator attribute (ordinal sequence or line item identifier).
- **UUID vs. VARCHAR:** Fixed-width 128-bit native `UUID` (`pg_uuid`, 16 bytes) versus variable-length character arrays (`VARCHAR`, 1 + n bytes). Native UUIDs reduce index page overhead by up to 50% compared to 36-character canonical strings, optimizing CPU cache efficiency and B-Tree branch depth.
- **Arbitrary-Precision Arithmetic (`NUMERIC` vs. `FLOAT`):** Exact fixed-point numeric storage (`NUMERIC(p, s)`) using base-10,000 internal representations versus IEEE 754 binary floating-point representations (`FLOAT4`/`FLOAT8`). `NUMERIC` guarantees absolute precision for currency balancing without rounding or bit-inexactness errors.
- **`TIMESTAMPTZ` & UTC Storage:** PostgreSQL `TIMESTAMP WITH TIME ZONE` stores temporal occurrences as 8-byte microsecond integer values offset from the UTC Epoch (`2000-01-01 00:00:00+00`). Input timestamps are converted to UTC on write and adjusted to the client session timezone on read, ensuring accurate cross-regional logistics calculations.

---

## 2. Architectural Verification & Storage Rationales (ARCH-02)

### 2.1 Weak Entity Composite Primary Key Implementation

- **Target: `order_items` -> PK(order_id, order_item_id)**
  - **Rationale:** Line items possess no lifecycle outside their parent transaction header. Using a composite key (UUID + SMALLINT) enforces global line item uniqueness while clustering child line records contiguously on disk within the B-Tree index pages of `order_items`, maximizing sequential I/O during transaction reconstruction.
- **Target: `order_payments` -> PK(order_id, payment_sequential)**
  - **Rationale:** Split-tender payments are subordinate ledger events bound to a specific checkout session. A composite key (UUID + SMALLINT) eliminates surrogate identifier overhead (`payment_id`) and guarantees sequence uniqueness per transaction.

### 2.2 Physical Storage Optimizations (PostgreSQL 16+)

- **Native 16-byte UUID Adoption:** Replaces 36-byte string representations. Compacts B-Tree indexes by up to 50%, allowing more keys to fit within PostgreSQL `shared_buffers`, reducing cache misses, and improving join performance across large datasets.
- **Fixed-Point `NUMERIC(10,2)` Financial Allocation:** Guarantees absolute precision for currency fields (`price`, `freight_value`, `payment_value`), supporting ledger balances up to 99,999,999.99 while guarding against floating-point binary inaccuracies.
- **`TIMESTAMPTZ` (UTC Epoch) Logistics Tracking:** Enforces standardized 8-byte temporal timestamps across all order processing stages. Eliminates clock-skew issues for international or multi-region shipping SLA metrics.
- **`SMALLINT` Ordinal Sequence Counters:** Uses 2-byte signed integers (range 1 to 32,767) for `order_item_id` and `payment_sequential`. Saves 2-6 bytes per row over `INTEGER` or `BIGINT` without risk of sequence exhaustion in retail e-commerce carts.

---

## 3. Schema Normalization Audit Trail (ARCH-03)

### 3.1 Domain Entity Extraction (CSV Sources)

The raw Olist dataset delivers flattened transaction histories distributed across separate CSV files. Before applying mathematical normalization, each source artifact is audited to extract its core commercial entity and functional attributes.

| CSV Source File | Key Extracted Columns | Target Entity | Business Role & Description |
| :--- | :--- | :--- | :--- |
| `olist_customers_dataset.csv` | `customer_unique_id`, `customer_city`, `customer_state`, `customer_zip_code_prefix` | **User (Buyer)** | Registered user profiles detailing physical address and geographical location. |
| `olist_sellers_dataset.csv` | `seller_id`, `seller_city`, `seller_state`, `seller_zip_code_prefix` | **Seller (Merchant)** | Partner store or merchant fulfilling and dispatching purchased products. |
| `olist_products_dataset.csv` | `product_id`, `product_category_name`, `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm` | **Product** | Master product catalog containing physical dimensional traits and taxonomy categorization. |
| `olist_orders_dataset.csv` | `order_id`, `customer_id`, `order_status`, `order_purchase_timestamp`, delivery and fulfillment timestamps | **Order** | Root transactional header tracking order lifecycle state, approval, and carrier transit events. |
| `olist_order_items_dataset.csv` | `order_item_id`, `order_id`, `product_id`, `seller_id`, `price`, `freight_value` | **Order Item** | Individual transaction line items capturing agreed unit prices, logistics freight, and assigned merchants. |
| `olist_order_payments_dataset.csv` | `payment_type`, `payment_installments`, `payment_value`, `payment_sequential` | **Payment** | Ledger records tracking settlement methods, installment structures, and multi-tender allocations. |

---

### 3.2 Step 1: Unnormalized Form (UNF) & Operational Anomalies

UNF_TRANSACTIONS = (
  order_id, customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state,
  order_status, order_purchase_timestamp,
  [ { order_item_id, product_id, seller_id, seller_zip_code_prefix, seller_city, seller_state, product_category_name, product_weight_g, price, freight_value } ],
  [ { payment_sequential, payment_type, payment_installments, payment_value } ]
)

#### Operational Anomalies
- **Insertion Anomaly:** A new merchant or catalog item cannot be created without an active order record. The database cannot store merchant profiles or catalog SKUs without generating placeholder transactions.
- **Update Anomaly:** If a seller updates their warehouse location (`seller_city`), every historical order line item involving that seller must be modified across the dataset. Any partial update results in data inconsistency.
- **Deletion Anomaly:** Deleting a canceled order record permanently removes all referenced product details and merchant references if no other active transactions contain them.

---

### 3.3 Step 2: First Normal Form (1NF) Decomposition

To satisfy 1NF, repeating groups (nested arrays of order items and payments) are extracted into distinct relations with assigned primary keys. Every attribute must contain atomic values.

- **`1NF_ORDERS`**
  - **Candidate Key:** PK(order_id)
  - **Schema:** (order_id, customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state, order_status, order_purchase_timestamp)
- **`1NF_ORDER_ITEMS`**
  - **Candidate Key:** PK(order_id, order_item_id)
  - **Schema:** (order_id, order_item_id, product_id, seller_id, seller_zip_code_prefix, seller_city, seller_state, product_category_name, product_weight_g, price, freight_value)
- **`1NF_ORDER_PAYMENTS`**
  - **Candidate Key:** PK(order_id, payment_sequential)
  - **Schema:** (order_id, payment_sequential, payment_type, payment_installments, payment_value)

---

### 3.4 Step 3: Second Normal Form (2NF) Decomposition

#### 3.4.1 Theoretical Rule of 2NF
A relation is in 2NF if and only if:
1. It satisfies all requirements of 1NF.
2. Every non-prime attribute is fully functionally dependent on every candidate key. No non-prime attribute may depend on a proper subset of any composite candidate key (eliminating partial functional dependencies).

*Scope Constraint:* Single-column primary key relations (such as `1NF_ORDERS` with PK: order_id) inherently satisfy 2NF. The 2NF audit focuses on composite primary key relations: `1NF_ORDER_PAYMENTS` and `1NF_ORDER_ITEMS`.

#### 3.4.2 Partial Functional Dependency Audit

1. **Relation: `1NF_ORDER_PAYMENTS`**
   - **Candidate Key:** PK(order_id, payment_sequential)
   - **Functional Dependency:**
     (order_id, payment_sequential) -> (payment_type, payment_installments, payment_value)
   - **Verdict:** Fully functionally dependent on the full composite key. Conforms to 2NF.

2. **Relation: `1NF_ORDER_ITEMS`**
   - **Candidate Key:** PK(order_id, order_item_id)
   - **Full Key Dependencies:**
     (order_id, order_item_id) -> (product_id, seller_id, shipping_limit_date, price, freight_value)
   - **Partial Dependency Violation 1 (Product Catalog Domain):**
     product_id -> (product_category_name, product_weight_g, product_length_cm, product_height_cm, product_width_cm)
     *Violation:* Product specifications depend solely on product_id, which is a proper subset of the composite candidate key.
   - **Partial Dependency Violation 2 (Merchant Domain):**
     seller_id -> (seller_zip_code_prefix, seller_city, seller_state)
     *Violation:* Merchant locations depend solely on seller_id, which is a proper subset of the composite candidate key.

#### 3.4.3 Decomposition Action & Resulting 2NF Relations

1. **`PRODUCTS` (Master Catalog Entity)**
   - **Primary Key:** PK(product_id)
   - **Attributes:** product_id, product_category_name, product_weight_g, product_length_cm, product_height_cm, product_width_cm
2. **`SELLERS` (Master Merchant Registry)**
   - **Primary Key:** PK(seller_id)
   - **Attributes:** seller_id, seller_zip_code_prefix, seller_city, seller_state
3. **`ORDER_ITEMS` (Normalized Transaction Line Ledger)**
   - **Composite Primary Key:** PK(order_id, order_item_id)
   - **Foreign Keys:**
     - FK(order_id) references orders(order_id)
     - FK(product_id) references products(product_id)
     - FK(seller_id) references sellers(seller_id)
   - **Retained Attributes:** order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value

---

### 3.5 Step 4: Third Normal Form (3NF) Resolution

#### 3.5.1 Theoretical Rule of 3NF
A relation is in 3NF if and only if:
1. It satisfies all requirements of 2NF.
2. For every non-trivial functional dependency X -> Y, either X is a superkey of the relation or Y is a prime attribute.

Transitive dependencies occur when a non-key attribute determines another non-key attribute (A -> B -> C, where B is not a candidate key).

#### 3.5.2 Transitive Dependency Audit: The "Olist Customer Trap"

The `1NF_ORDERS` relation exhibits a transitive functional dependency:

- **Determinant Audit on `ORDERS`:**
  - **Candidate Key:** PK(order_id)
  - **Schema:** (order_id, customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state, order_status, order_purchase_timestamp)
- **Transitive Dependency Chain:**
  order_id -> customer_id -> customer_unique_id -> (customer_zip_code_prefix, customer_city, customer_state)

#### Analysis of the "Olist Customer Trap"
In the raw Olist dataset, `customer_id` is an ephemeral session token generated per transaction, while `customer_unique_id` represents the true canonical buyer. Storing geographic attributes on the transaction header causes structural issues:
1. **Update Anomaly:** Updating a repeat buyer's address requires updating every historical order record tied to their previous sessions.
2. **Data Redundancy:** User location data is duplicated across every transaction generated by the same buyer.

#### 3.5.3 Decomposition Action & Resulting 3NF Relations

1. **`USERS` (Canonical Buyer Master Entity)**
   - **Primary Key:** PK(user_id) [UUID mapped directly from customer_unique_id]
   - **Attributes:** user_id, customer_zip_code_prefix, customer_city, customer_state
2. **`ORDERS` (Normalized Transaction Lifecycle Header)**
   - **Primary Key:** PK(order_id) [UUID]
   - **Foreign Key:** FK(user_id) references users(user_id)
   - **Attributes:** order_id, user_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date
   - **Deprecation Note:** Transient session tokens (`customer_id`) are removed from the core OLTP schema to ensure a single source of truth for user identity.

---

### 3.6 Formal Justification for 3NF in OLTP Production

Third Normal Form balances write performance and transactional integrity for multi-tenant e-commerce workloads:

1. **Write Amplification Reduction:** Separating product and seller updates from order tables reduces lock contention during concurrent checkouts.
2. **Elimination of Operational Anomalies:** Product listing (Insertion), address changes (Update), and order purges (Deletion) can occur independently.
3. **Audit Trail & Financial Immutability:** Preserving `order_items.price` and `order_items.freight_value` as fixed point-in-time snapshots protects financial histories when catalog prices change.
4. **Analytic Accuracy:** Isolating canonical profiles into `USERS` simplifies reporting metrics like Customer Lifetime Value (CLV) and cohort retention without session-level deduplication.

---

## 4. Logical Data Dictionary (ARCH-04)

### 4.1 Entity: `users`
- **Domain:** Buyer Master Directory
- **Description:** Canonical user entity derived from `customer_unique_id`. Eliminates the "Olist Customer Trap" by providing a persistent identity across orders.
- **Primary Key:** `user_id`

| Column Name | Data Type | Nullable | Default | Constraints / Checks | Business Definition & Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PRIMARY KEY` | 128-bit native RFC 4122 UUID representing the canonical buyer identity. |
| `customer_zip_code_prefix` | `CHAR(5)` | `NOT NULL` | `None` | `CHECK (customer_zip_code_prefix ~ '^[0-9]{5}$')` | 5-digit Brazilian postal code prefix (CEP). Preserves leading zeros. |
| `customer_city` | `VARCHAR(64)` | `NOT NULL` | `None` | `None` | Primary registered municipality of the buyer. |
| `customer_state` | `CHAR(2)` | `NOT NULL` | `None` | `CHECK (customer_state ~ '^[A-Z]{2}$')` | Standard 2-letter uppercase ISO Brazilian state code (e.g., 'SP', 'RJ'). |

---

### 4.2 Entity: `sellers`
- **Domain:** Merchant Master Registry
- **Description:** Active merchant partners and distribution dispatch warehouses fulfilling orders.
- **Primary Key:** `seller_id`

| Column Name | Data Type | Nullable | Default | Constraints / Checks | Business Definition & Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `seller_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PRIMARY KEY` | Unique merchant store identifier. |
| `seller_zip_code_prefix` | `CHAR(5)` | `NOT NULL` | `None` | `CHECK (seller_zip_code_prefix ~ '^[0-9]{5}$')` | 5-digit postal prefix of the merchant's fulfillment warehouse. |
| `seller_city` | `VARCHAR(64)` | `NOT NULL` | `None` | `None` | Municipality where the seller's warehouse is located. |
| `seller_state` | `CHAR(2)` | `NOT NULL` | `None` | `CHECK (seller_state ~ '^[A-Z]{2}$')` | Standard 2-letter uppercase ISO state code of the warehouse location. |

---

### 4.3 Entity: `products`
- **Domain:** Product Master Catalog
- **Description:** Static catalog attributes, package dimensions, and classifications for listed SKUs.
- **Primary Key:** `product_id`

| Column Name | Data Type | Nullable | Default | Constraints / Checks | Business Definition & Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `product_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PRIMARY KEY` | Unique catalog SKU identifier. |
| `product_category_name` | `VARCHAR(64)` | `NULL` | `NULL` | `None` | Catalog taxonomy category (Portuguese slug). |
| `product_weight_g` | `INT` | `NULL` | `NULL` | `CHECK (product_weight_g > 0)` | Packaged shipping weight in grams. Must be greater than zero. |
| `product_length_cm` | `INT` | `NULL` | `NULL` | `CHECK (product_length_cm > 0)` | Box length in centimeters. Must be greater than zero. |
| `product_height_cm` | `INT` | `NULL` | `NULL` | `CHECK (product_height_cm > 0)` | Box height in centimeters. Must be greater than zero. |
| `product_width_cm` | `INT` | `NULL` | `NULL` | `CHECK (product_width_cm > 0)` | Box width in centimeters. Must be greater than zero. |

---

### 4.4 Entity: `orders`
- **Domain:** Transaction Lifecycle Management
- **Description:** Root checkout header recording order execution milestones, temporal progress, and status.
- **Primary Key:** `order_id`
- **Foreign Keys:** `user_id -> users(user_id)`

| Column Name | Data Type | Nullable | Default | Constraints / Checks | Business Definition & Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `order_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PRIMARY KEY` | Unique checkout transaction identifier. |
| `user_id` | `UUID` | `NOT NULL` | `None` | `FK -> users(user_id)` | References purchasing buyer. Deletions restricted. |
| `order_status` | `VARCHAR(32)` | `NOT NULL` | `None` | `CHECK (Enum restricted)` | Finite state machine check: `delivered`, `shipped`, `processing`, `canceled`, `unavailable`, `invoiced`, `approved`, `created`. |
| `order_purchase_timestamp` | `TIMESTAMPTZ` | `NOT NULL` | `CURRENT_TIMESTAMP` | `None` | UTC timestamp when buyer placed the order. |
| `order_approved_at` | `TIMESTAMPTZ` | `NULL` | `NULL` | `None` | UTC timestamp when payment authorization completed. |
| `order_delivered_carrier_date` | `TIMESTAMPTZ` | `NULL` | `NULL` | `None` | UTC timestamp when carrier scanned the package. |
| `order_delivered_customer_date` | `TIMESTAMPTZ` | `NULL` | `NULL` | `None` | UTC timestamp of final package delivery. |
| `order_estimated_delivery_date` | `TIMESTAMPTZ` | `NOT NULL` | `None` | `None` | Promised delivery SLA date promised to customer. |

---

### 4.5 Entity: `order_items`
- **Domain:** Immutable Cart Line-Item Ledger
- **Description:** Granular line items captured at checkout. Preserves point-in-time unit prices and freight values.
- **Primary Key:** `PK(order_id, order_item_id)`
- **Foreign Keys:** `order_id -> orders(order_id)`, `product_id -> products(product_id)`, `seller_id -> sellers(seller_id)`

| Column Name | Data Type | Nullable | Default | Constraints / Checks | Business Definition & Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `order_id` | `UUID` | `NOT NULL` | `None` | `PK, FK -> orders(order_id)` | Composite PK Part 1; links item to parent order. |
| `order_item_id` | `SMALLINT` | `NOT NULL` | `None` | `PK, CHECK (order_item_id > 0)` | Composite PK Part 2; 1-based sequential line index per cart. |
| `product_id` | `UUID` | `NOT NULL` | `None` | `FK -> products(product_id)` | Catalog item reference. Deletions restricted. |
| `seller_id` | `UUID` | `NOT NULL` | `None` | `FK -> sellers(seller_id)` | Fulfilling merchant reference. Deletions restricted. |
| `shipping_limit_date` | `TIMESTAMPTZ` | `NOT NULL` | `None` | `None` | Merchant SLA deadline to transfer package to carrier. |
| `price` | `NUMERIC(10,2)` | `NOT NULL` | `None` | `CHECK (price >= 0.00)` | Exact agreed unit price. Prevents floating-point error. |
| `freight_value` | `NUMERIC(10,2)` | `NOT NULL` | `None` | `CHECK (freight_value >= 0.00)` | Allocated freight cost. Value of `0.00` indicates free shipping. |

---

### 4.6 Entity: `order_payments`
- **Domain:** Multi-Tender Settlement Ledger
- **Description:** Settlement breakdown supporting split-tender payments.
- **Primary Key:** `PK(order_id, payment_sequential)`
- **Foreign Keys:** `order_id -> orders(order_id)`

| Column Name | Data Type | Nullable | Default | Constraints / Checks | Business Definition & Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `order_id` | `UUID` | `NOT NULL` | `None` | `PK, FK -> orders(order_id)` | Composite PK Part 1; links payment to order header. |
| `payment_sequential` | `SMALLINT` | `NOT NULL` | `None` | `PK, CHECK (payment_sequential > 0)` | Composite PK Part 2; 1-based index of split payment. |
| `payment_type` | `VARCHAR(32)` | `NOT NULL` | `None` | `CHECK (Enum restricted)` | Accepted tender: `credit_card`, `boleto`, `voucher`, `debit_card`, `not_defined`. |
| `payment_installments` | `SMALLINT` | `NOT NULL` | `None` | `CHECK (payment_installments >= 1)` | Number of installments (minimum 1 for single payment). |
| `payment_value` | `NUMERIC(10,2)` | `NOT NULL` | `None` | `CHECK (payment_value >= 0.00)` | Settlement value. Must be greater than or equal to zero. |

---

## 5. Declarative Constraints & Foreign Key Matrix

### 5.1 Domain Validation & CHECK Constraints Matrix

| Entity Name | Target Column | Constraint Type | Constraint Expression / Invariant | Business Justification & Anomaly Prevention |
| :--- | :--- | :--- | :--- | :--- |
| `order_items` | `price` | `CHECK` | `price >= 0.00` | Rejects negative prices; prevents discount calculation bugs. |
| `order_items` | `freight_value` | `CHECK` | `freight_value >= 0.00` | Shipping fees cannot be negative. Allows `0.00` for free shipping campaigns. |
| `order_items` | `order_item_id` | `CHECK` | `order_item_id > 0` | Enforces positive 1-based sequence numbering for cart items. |
| `order_payments` | `payment_value` | `CHECK` | `payment_value >= 0.00` | Payment values must represent non-negative transaction values. |
| `order_payments` | `payment_installments` | `CHECK` | `payment_installments >= 1` | Disallows 0 installments; standard single payments default to 1. |
| `order_payments` | `payment_sequential` | `CHECK` | `payment_sequential > 0` | Enforces positive ordering for multi-tender split payments. |
| `orders` | `order_status` | `CHECK (Enum)` | `order_status IN ('delivered', 'shipped', 'processing', 'canceled', 'unavailable', 'invoiced', 'approved', 'created')` | Enforces an explicit 8-state transaction state machine. |
| `order_payments` | `payment_type` | `CHECK (Enum)` | `payment_type IN ('credit_card', 'boleto', 'voucher', 'debit_card', 'not_defined')` | Restricts payment types to supported platform channels. |
| `users` | `customer_zip_code_prefix` | `CHECK (Regex)` | `customer_zip_code_prefix ~ '^[0-9]{5}$'` | Ensures Brazilian CEP postal codes maintain 5-digit length, including leading zeros. |
| `sellers` | `seller_zip_code_prefix` | `CHECK (Regex)` | `seller_zip_code_prefix ~ '^[0-9]{5}$'` | Ensures merchant postal codes maintain 5-digit length. |
| `users` / `sellers` | `*_state` | `CHECK (Regex)` | `customer_state ~ '^[A-Z]{2}$'` / `seller_state ~ '^[A-Z]{2}$'` | Restricts state codes to 2-letter uppercase ISO format. |
| `products` | Physical specs | `CHECK` | `weight/dimensions > 0` | Prevents invalid product dimension or weight values. |

---

### 5.2 Referential Integrity & Cascade Strategy Matrix

| Child Relation | Foreign Key Column | Parent Referenced Relation | Parent PK | ON DELETE Action | Operational Defense & Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `orders` | `user_id` | `users` | `user_id` | **`RESTRICT`** | **Audit Trail Preservation:** Prevents deletion of user records tied to historical orders for financial and legal compliance. |
| `order_items` | `product_id` | `products` | `product_id` | **`RESTRICT`** | **Catalog Traceability:** Prevents deletion of catalog products linked to historical sales. |
| `order_items` | `seller_id` | `sellers` | `seller_id` | **`RESTRICT`** | **Merchant Accountability:** Retains seller history for fulfilled orders for dispute and warranty resolution. |
| `order_items` | `order_id` | `orders` | `order_id` | **`CASCADE`** | **Subordinate Item Cleanup:** Order line items cannot exist without a parent order header. Purging an order purges associated line items. |
| `order_payments` | `order_id` | `orders` | `order_id` | **`CASCADE`** | **Settlement Record Cleanup:** Purging an uncommitted or draft order header automatically purges associated payment attempts. |

## 6. Stored Procedures & Database Business Logic (WP-02)

### 6.1 Procedure: `sp_place_order`

- **Domain:** Atomic Order Placement Engine
- **Language:** PL/pgSQL
- **Signature:** `sp_place_order(IN p_user_id UUID, IN p_estimated_delivery_date TIMESTAMPTZ, IN p_items JSONB, IN p_payments JSONB, OUT p_order_id UUID, OUT p_total_amount NUMERIC(10,2), OUT p_status VARCHAR(32))`

#### Operational Workflow & Technical Assertions:
1. **User Referential Pre-check (`SQLSTATE 23503`):** Validates that `p_user_id` exists in `users`. Raises `23503` if missing.
2. **Payload Structure Validation (`SQLSTATE 22023`):** Ensures `p_items` and `p_payments` are non-empty JSON arrays.
3. **Set-Based Items Aggregation & Boundary Verification (`SQLSTATE 23514`):** Uses `jsonb_to_recordset` to unpack cart items. Verifies non-negative pricing (`price >= 0.00`), non-negative freight (`freight_value >= 0.00`), and valid item sequence numbers (`order_item_id > 0`).
4. **Set-Based Payments Validation (`SQLSTATE 23514`):** Unpacks split payments and asserts `payment_value > 0.00`, `payment_installments >= 1`, and `payment_sequential > 0`.
5. **Double-Entry Ledger Balancing Assertion (`SQLSTATE P0001`):** Calculates gross obligation `SUM(price + freight_value)` against total payments `SUM(payment_value)`. If `gross_obligation != total_payments`, triggers exception `P0001` to abort the transaction.
6. **Atomic Write Execution:** Generates `p_order_id` via `gen_random_uuid()`, writes the order header to `orders` with initial status `'created'`, and executes vectorized bulk inserts into `order_items` and `order_payments`.

---

### 6.2 Procedure: `sp_cancel_order`

- **Domain:** Transaction State Transition Engine
- **Language:** PL/pgSQL
- **Signature:** `sp_cancel_order(IN p_order_id UUID)`

#### Operational Workflow & Technical Assertions:
1. **Pessimistic Row Locking (`SELECT ... FOR UPDATE`):** Acquires an exclusive row-level lock on the target order row in `orders` to prevent race conditions during concurrent cancellation attempts.
2. **Existential Check (`SQLSTATE 22023`):** Raises `22023` if `p_order_id` is not found.
3. **State Machine Transition Policy Enforcement (`SQLSTATE 22023`):**
   - **Allowed States:** `'created'`, `'approved'`, `'invoiced'`, `'processing'`.
   - **Forbidden States:** `'shipped'`, `'delivered'` (Raises `22023` as orders in transit or fulfilled cannot be canceled).
   - **Idempotency Check:** Rejects cancellation if the order is already `'canceled'`.
4. **Soft Audit Preservation:** Executes `UPDATE orders SET order_status = 'canceled'` without removing line items or financial ledger entries from `order_items` and `order_payments`.