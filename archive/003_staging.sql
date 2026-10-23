-- ============================================================================
-- WORK PACKAGE 4 (WP4): STAGING LAYER & ETL DATA PIPELINE
-- Migration: 003_staging.sql
-- Description: Unconstrained staging schema, bulk COPY structures, and
--              direct transformation logic for 2016-2018 Olist CSV ingestion.
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. UNCONSTRAINED STAGING TABLES (ALL TEXT DATA TYPES FOR CSV LOADING)
-- ----------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS stg_customers (
    customer_id TEXT,
    customer_unique_id TEXT,
    customer_zip_code_prefix TEXT,
    customer_city TEXT,
    customer_state TEXT
);

CREATE TABLE IF NOT EXISTS stg_orders (
    order_id TEXT,
    customer_id TEXT,
    order_status TEXT,
    order_purchase_timestamp TEXT,
    order_approved_at TEXT,
    order_delivered_carrier_date TEXT,
    order_delivered_customer_date TEXT,
    order_estimated_delivery_date TEXT
);

CREATE TABLE IF NOT EXISTS stg_order_items (
    order_id TEXT,
    order_item_id TEXT,
    product_id TEXT,
    seller_id TEXT,
    shipping_limit_date TEXT,
    price TEXT,
    freight_value TEXT
);

CREATE TABLE IF NOT EXISTS stg_payments (
    order_id TEXT,
    payment_sequential TEXT,
    payment_type TEXT,
    payment_installments TEXT,
    payment_value TEXT
);

CREATE TABLE IF NOT EXISTS stg_products (
    product_id TEXT,
    product_category_name TEXT,
    product_name_lenght TEXT,
    product_description_lenght TEXT,
    product_photos_qty TEXT,
    product_weight_g TEXT,
    product_length_cm TEXT,
    product_height_cm TEXT,
    product_width_cm TEXT
);

CREATE TABLE IF NOT EXISTS stg_sellers (
    seller_id TEXT,
    seller_zip_code_prefix TEXT,
    seller_city TEXT,
    seller_state TEXT
);

-- ----------------------------------------------------------------------------
-- 2. ETL TRANSFORMATIONS: POPULATING CANONICAL 3NF PRODUCTION TABLES
-- ----------------------------------------------------------------------------

-- A. Populate Canonical Users (Resolving the Customer Trap)
INSERT INTO users (user_id, user_unique_id, zip_code_prefix, city, state)
SELECT 
    gen_random_uuid(),
    customer_unique_id,
    MIN(customer_zip_code_prefix),
    MIN(customer_city),
    MIN(customer_state)
FROM stg_customers
WHERE customer_unique_id IS NOT NULL AND customer_unique_id != ''
GROUP BY customer_unique_id
ON CONFLICT (user_unique_id) DO NOTHING;

-- B. Populate Sellers (Stripping 'seller_' prefixes)
INSERT INTO sellers (seller_id, zip_code_prefix, city, state)
SELECT 
    seller_id::UUID,
    seller_zip_code_prefix,
    seller_city,
    seller_state
FROM stg_sellers
WHERE seller_id IS NOT NULL AND seller_id != ''
ON CONFLICT (seller_id) DO NOTHING;

-- C. Populate Products (Stripping 'product_' prefixes)
INSERT INTO products (
    product_id, category_name, name_length, description_length, 
    photos_qty, weight_g, length_cm, height_cm, width_cm
)
SELECT 
    product_id::UUID,
    NULLIF(product_category_name, ''),
    NULLIF(product_name_lenght, '')::INT,
    NULLIF(product_description_lenght, '')::INT,
    NULLIF(product_photos_qty, '')::INT,
    NULLIF(product_weight_g, '')::INT,
    NULLIF(product_length_cm, '')::INT,
    NULLIF(product_height_cm, '')::INT,
    NULLIF(product_width_cm, '')::INT
FROM stg_products
WHERE product_id IS NOT NULL AND product_id != ''
ON CONFLICT (product_id) DO NOTHING;

-- D. Populate Orders (Mapping customer_id -> canonical user_id UUID & retaining session token)
INSERT INTO orders (
    order_id, user_id, customer_token, status, purchase_timestamp, 
    approved_at, delivered_carrier_date, delivered_customer_date, estimated_delivery_date
)
SELECT 
    o.order_id::UUID,
    u.user_id,
    o.customer_id::UUID,
    o.order_status,
    NULLIF(o.order_purchase_timestamp, '')::TIMESTAMPTZ,
    NULLIF(o.order_approved_at, '')::TIMESTAMPTZ,
    NULLIF(o.order_delivered_carrier_date, '')::TIMESTAMPTZ,
    NULLIF(o.order_delivered_customer_date, '')::TIMESTAMPTZ,
    NULLIF(o.order_estimated_delivery_date, '')::TIMESTAMPTZ
FROM stg_orders o
JOIN stg_customers c ON o.customer_id = c.customer_id
JOIN users u ON c.customer_unique_id = u.user_unique_id
WHERE o.order_id IS NOT NULL AND o.order_id != ''
ON CONFLICT (order_id) DO NOTHING;

-- E. Populate Order Items
INSERT INTO order_items (
    order_id, order_item_id, product_id, seller_id, 
    shipping_limit_date, price, freight_value
)
SELECT 
    order_id::UUID,
    order_item_id::SMALLINT,
    product_id::UUID,
    seller_id::UUID,
    NULLIF(shipping_limit_date, '')::TIMESTAMPTZ,
    price::NUMERIC(10, 2),
    freight_value::NUMERIC(10, 2)
FROM stg_order_items
WHERE order_id IS NOT NULL AND order_id != ''
ON CONFLICT (order_id, order_item_id) DO NOTHING;

-- F. Populate Order Payments
INSERT INTO order_payments (
    order_id, payment_sequential, payment_type, 
    payment_installments, payment_value
)
SELECT 
    order_id::UUID,
    payment_sequential::SMALLINT,
    payment_type,
    payment_installments::SMALLINT,
    payment_value::NUMERIC(10, 2)
FROM stg_payments
WHERE order_id IS NOT NULL AND order_id != ''
ON CONFLICT (order_id, payment_sequential) DO NOTHING;

COMMIT;