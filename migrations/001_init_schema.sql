-- ============================================================================
-- 001_init_schema.sql
-- Description: Core 3NF Relational Schema for Olist E-commerce
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_unique_id VARCHAR(64) UNIQUE,
    zip_code_prefix CHAR(5) CHECK (zip_code_prefix ~ '^[0-9]{5}$'),
    city VARCHAR(64),
    state CHAR(2) CHECK (state ~ '^[A-Z]{2}$')
);

-- 2. SELLERS TABLE
CREATE TABLE IF NOT EXISTS sellers (
    seller_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zip_code_prefix CHAR(5) CHECK (zip_code_prefix ~ '^[0-9]{5}$'),
    city VARCHAR(64),
    state CHAR(2) CHECK (state ~ '^[A-Z]{2}$')
);

-- 3. PRODUCTS TABLE
CREATE TABLE IF NOT EXISTS products (
    product_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category_name VARCHAR(64),
    name_length INT CHECK (name_length >= 0),
    description_length INT CHECK (description_length >= 0),
    photos_qty INT CHECK (photos_qty >= 0),
    weight_g INT CHECK (weight_g > 0),
    length_cm INT CHECK (length_cm > 0),
    height_cm INT CHECK (height_cm > 0),
    width_cm INT CHECK (width_cm > 0)
);

-- 4. ORDERS TABLE
CREATE TABLE IF NOT EXISTS orders (
    order_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE RESTRICT,
    customer_token UUID NOT NULL,
    status VARCHAR(32) NOT NULL CHECK (status IN ('delivered', 'shipped', 'processing', 'canceled', 'unavailable', 'invoiced', 'approved', 'created')),
    purchase_timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at TIMESTAMPTZ,
    delivered_carrier_date TIMESTAMPTZ,
    delivered_customer_date TIMESTAMPTZ,
    estimated_delivery_date TIMESTAMPTZ
);

-- 5. ORDER ITEMS TABLE (Weak Entity)
CREATE TABLE IF NOT EXISTS order_items (
    order_id UUID NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    order_item_id SMALLINT NOT NULL CHECK (order_item_id > 0),
    product_id UUID NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    seller_id UUID NOT NULL REFERENCES sellers(seller_id) ON DELETE RESTRICT,
    shipping_limit_date TIMESTAMPTZ DEFAULT (CURRENT_TIMESTAMP + INTERVAL '3 days'), 
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0.00),
    freight_value NUMERIC(10, 2) NOT NULL CHECK (freight_value >= 0.00),
    PRIMARY KEY (order_id, order_item_id)
);

-- 6. ORDER PAYMENTS TABLE (Weak Entity)
CREATE TABLE IF NOT EXISTS order_payments (
    order_id UUID NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    payment_sequential SMALLINT NOT NULL CHECK (payment_sequential > 0),
    payment_type VARCHAR(32) NOT NULL CHECK (payment_type IN ('credit_card', 'boleto', 'voucher', 'debit_card', 'not_defined')),
    payment_installments SMALLINT NOT NULL CHECK (payment_installments >= 1),
    payment_value NUMERIC(10, 2) NOT NULL CHECK (payment_value >= 0.00),
    PRIMARY KEY (order_id, payment_sequential)
);

-- INDEXES
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product_id ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_order_items_seller_id ON order_items(seller_id);
CREATE INDEX IF NOT EXISTS idx_order_payments_payment_type ON order_payments(payment_type);