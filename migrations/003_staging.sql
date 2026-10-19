-- ============================================================================
-- WORK PACKAGE 4 (WP4): STAGING LAYER & ETL DATA PIPELINE
-- Migration: 003_staging.sql
-- Description: Unconstrained staging schema, bulk COPY statements, and
--              transformation logic for 2016-2018 Olist CSV ingestion.
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. UNCONSTRAINED STAGING TABLES (ALL TEXT DATA TYPES)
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
-- 2. DYNAMIC SCHEMA HARMONIZATION FOR ALL CANONICAL TABLES
-- ----------------------------------------------------------------------------
DO $$
BEGIN
    -- --- A. HARMONIZE USERS TABLE ---
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='users' AND column_name='user_unique_id'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='customer_unique_id'
        ) THEN
            ALTER TABLE users RENAME COLUMN customer_unique_id TO user_unique_id;
        ELSE
            ALTER TABLE users ADD COLUMN user_unique_id VARCHAR(64) UNIQUE;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='users' AND column_name='zip_code_prefix'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='users' AND column_name='zip_code'
        ) THEN
            ALTER TABLE users RENAME COLUMN zip_code TO zip_code_prefix;
        ELSE
            ALTER TABLE users ADD COLUMN zip_code_prefix VARCHAR(10);
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='users' AND column_name='city'
    ) THEN
        ALTER TABLE users ADD COLUMN city VARCHAR(100);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='users' AND column_name='state'
    ) THEN
        ALTER TABLE users ADD COLUMN state VARCHAR(10);
    END IF;

    -- RELAX LEGACY NOT NULL CONSTRAINTS ON USERS TABLE
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='customer_zip_code_prefix') THEN
        ALTER TABLE users ALTER COLUMN customer_zip_code_prefix DROP NOT NULL;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='customer_city') THEN
        ALTER TABLE users ALTER COLUMN customer_city DROP NOT NULL;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='users' AND column_name='customer_state') THEN
        ALTER TABLE users ALTER COLUMN customer_state DROP NOT NULL;
    END IF;

    -- --- B. HARMONIZE SELLERS TABLE ---
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='sellers' AND column_name='zip_code_prefix'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='sellers' AND column_name='zip_code'
        ) THEN
            ALTER TABLE sellers RENAME COLUMN zip_code TO zip_code_prefix;
        ELSE
            ALTER TABLE sellers ADD COLUMN zip_code_prefix VARCHAR(10);
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='sellers' AND column_name='city'
    ) THEN
        ALTER TABLE sellers ADD COLUMN city VARCHAR(100);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='sellers' AND column_name='state'
    ) THEN
        ALTER TABLE sellers ADD COLUMN state VARCHAR(10);
    END IF;

    -- RELAX LEGACY NOT NULL CONSTRAINTS ON SELLERS TABLE
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='sellers' AND column_name='seller_zip_code_prefix') THEN
        ALTER TABLE sellers ALTER COLUMN seller_zip_code_prefix DROP NOT NULL;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='sellers' AND column_name='seller_city') THEN
        ALTER TABLE sellers ALTER COLUMN seller_city DROP NOT NULL;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='sellers' AND column_name='seller_state') THEN
        ALTER TABLE sellers ALTER COLUMN seller_state DROP NOT NULL;
    END IF;

    -- --- C. HARMONIZE PRODUCTS TABLE ---
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='category_name'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_category_name'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_category_name TO category_name;
        ELSIF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='category'
        ) THEN
            ALTER TABLE products RENAME COLUMN category TO category_name;
        ELSE
            ALTER TABLE products ADD COLUMN category_name VARCHAR(255);
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='name_length'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_name_length'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_name_length TO name_length;
        ELSE
            ALTER TABLE products ADD COLUMN name_length INT;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='description_length'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_description_length'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_description_length TO description_length;
        ELSE
            ALTER TABLE products ADD COLUMN description_length INT;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='photos_qty'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_photos_qty'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_photos_qty TO photos_qty;
        ELSE
            ALTER TABLE products ADD COLUMN photos_qty INT;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='weight_g'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_weight_g'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_weight_g TO weight_g;
        ELSE
            ALTER TABLE products ADD COLUMN weight_g INT;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='length_cm'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_length_cm'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_length_cm TO length_cm;
        ELSE
            ALTER TABLE products ADD COLUMN length_cm INT;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='height_cm'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_height_cm'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_height_cm TO height_cm;
        ELSE
            ALTER TABLE products ADD COLUMN height_cm INT;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='products' AND column_name='width_cm'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='products' AND column_name='product_width_cm'
        ) THEN
            ALTER TABLE products RENAME COLUMN product_width_cm TO width_cm;
        ELSE
            ALTER TABLE products ADD COLUMN width_cm INT;
        END IF;
    END IF;

    -- --- D. HARMONIZE ORDERS TABLE ---
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='status'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='orders' AND column_name='order_status'
        ) THEN
            ALTER TABLE orders RENAME COLUMN order_status TO status;
        ELSE
            ALTER TABLE orders ADD COLUMN status VARCHAR(50);
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='purchase_timestamp'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='orders' AND column_name='order_purchase_timestamp'
        ) THEN
            ALTER TABLE orders RENAME COLUMN order_purchase_timestamp TO purchase_timestamp;
        ELSE
            ALTER TABLE orders ADD COLUMN purchase_timestamp TIMESTAMPTZ;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='approved_at'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='orders' AND column_name='order_approved_at'
        ) THEN
            ALTER TABLE orders RENAME COLUMN order_approved_at TO approved_at;
        ELSE
            ALTER TABLE orders ADD COLUMN approved_at TIMESTAMPTZ;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='delivered_carrier_date'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='orders' AND column_name='order_delivered_carrier_date'
        ) THEN
            ALTER TABLE orders RENAME COLUMN order_delivered_carrier_date TO delivered_carrier_date;
        ELSE
            ALTER TABLE orders ADD COLUMN delivered_carrier_date TIMESTAMPTZ;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='delivered_customer_date'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='orders' AND column_name='order_delivered_customer_date'
        ) THEN
            ALTER TABLE orders RENAME COLUMN order_delivered_customer_date TO delivered_customer_date;
        ELSE
            ALTER TABLE orders ADD COLUMN delivered_customer_date TIMESTAMPTZ;
        END IF;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='estimated_delivery_date'
    ) THEN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns 
            WHERE table_name='orders' AND column_name='order_estimated_delivery_date'
        ) THEN
            ALTER TABLE orders RENAME COLUMN order_estimated_delivery_date TO estimated_delivery_date;
        ELSE
            ALTER TABLE orders ADD COLUMN estimated_delivery_date TIMESTAMPTZ;
        END IF;
    END IF;

END $$;

-- ----------------------------------------------------------------------------
-- 3. ETL TRANSFORMATIONS: POPULATING CANONICAL 3NF PRODUCTION TABLES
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

-- B. Populate Sellers
INSERT INTO sellers (seller_id, zip_code_prefix, city, state)
SELECT 
    seller_id::UUID,
    seller_zip_code_prefix,
    seller_city,
    seller_state
FROM stg_sellers
WHERE seller_id IS NOT NULL AND seller_id != ''
ON CONFLICT (seller_id) DO NOTHING;

-- C. Populate Products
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

-- D. Populate Orders (Mapping customer_id -> canonical user_id UUID)
INSERT INTO orders (
    order_id, user_id, status, purchase_timestamp, 
    approved_at, delivered_carrier_date, delivered_customer_date, estimated_delivery_date
)
SELECT 
    o.order_id::UUID,
    u.user_id,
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
    order_item_id::INT,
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
    payment_sequential::INT,
    payment_type,
    payment_installments::INT,
    payment_value::NUMERIC(10, 2)
FROM stg_payments
WHERE order_id IS NOT NULL AND order_id != ''
ON CONFLICT (order_id, payment_sequential) DO NOTHING;

COMMIT;