-- ============================================================================
-- VERIFICATION SCRIPT FOR WP4: STAGING LAYER & ETL TRANSFORMATIONS
-- Description: Tests "Olist Customer Trap" resolution and dirty data ingestion.
-- ============================================================================

BEGIN;

-- 1. CLEANUP PREVIOUS STAGING DATA FOR TESTING
TRUNCATE TABLE stg_customers, stg_orders, stg_order_items, stg_payments, stg_products, stg_sellers CASCADE;

-- 2. INSERT MOCK RAW STAGING DATA (Simulating unformatted dirty CSV rows)
-- [FIXED]: Replaced 'c_raw_001' dummy strings with valid UUID formats for testing
INSERT INTO stg_customers (customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state)
VALUES 
    ('aaaa0000-0000-0000-0000-000000000001', 'u_unique_100', '10001', 'Manila', 'MM'),
    ('bbbb0000-0000-0000-0000-000000000002', 'u_unique_100', '10001', 'Manila', 'MM'), -- Customer Trap: Same person, different checkout ID
    ('cccc0000-0000-0000-0000-000000000003', 'u_unique_200', '20002', 'Tanay', 'RI');

INSERT INTO stg_sellers (seller_id, seller_zip_code_prefix, seller_city, seller_state)
VALUES ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', '30003', 'Quezon City', 'MM');

INSERT INTO stg_products (product_id, product_category_name, product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm)
VALUES ('c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a33', 'electronics', '20', '150', '2', '500', '15', '10', '5');

INSERT INTO stg_orders (order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date)
VALUES 
    ('d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44', 'aaaa0000-0000-0000-0000-000000000001', 'delivered', '2026-10-01 10:00:00', '2026-10-01 10:05:00', '2026-10-02 12:00:00', '2026-10-04 15:00:00', '2026-10-10 00:00:00'),
    ('e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a55', 'bbbb0000-0000-0000-0000-000000000002', 'delivered', '2026-10-05 11:00:00', '2026-10-05 11:10:00', '', '', '2026-10-15 00:00:00'); -- Testing empty string handling for timestamps

-- 3. RUN ETL TRANSFORMATIONS FROM MOCK STAGING DATA
INSERT INTO users (user_id, user_unique_id, zip_code_prefix, city, state)
SELECT gen_random_uuid(), customer_unique_id, MIN(customer_zip_code_prefix), MIN(customer_city), MIN(customer_state)
FROM stg_customers WHERE customer_unique_id IS NOT NULL AND customer_unique_id != ''
GROUP BY customer_unique_id ON CONFLICT (user_unique_id) DO NOTHING;

INSERT INTO sellers (seller_id, zip_code_prefix, city, state)
SELECT seller_id::UUID, seller_zip_code_prefix, seller_city, seller_state
FROM stg_sellers WHERE seller_id IS NOT NULL AND seller_id != '' ON CONFLICT (seller_id) DO NOTHING;

INSERT INTO products (product_id, category_name, name_length, description_length, photos_qty, weight_g, length_cm, height_cm, width_cm)
SELECT product_id::UUID, NULLIF(product_category_name, ''), NULLIF(product_name_lenght, '')::INT, NULLIF(product_description_lenght, '')::INT, NULLIF(product_photos_qty, '')::INT, NULLIF(product_weight_g, '')::INT, NULLIF(product_length_cm, '')::INT, NULLIF(product_height_cm, '')::INT, NULLIF(product_width_cm, '')::INT
FROM stg_products WHERE product_id IS NOT NULL AND product_id != '' ON CONFLICT (product_id) DO NOTHING;

INSERT INTO orders (order_id, user_id, customer_token, status, purchase_timestamp, approved_at, delivered_carrier_date, delivered_customer_date, estimated_delivery_date)
SELECT o.order_id::UUID, u.user_id, o.customer_id::UUID, o.order_status, NULLIF(o.order_purchase_timestamp, '')::TIMESTAMPTZ, NULLIF(o.order_approved_at, '')::TIMESTAMPTZ, NULLIF(o.order_delivered_carrier_date, '')::TIMESTAMPTZ, NULLIF(o.order_delivered_customer_date, '')::TIMESTAMPTZ, NULLIF(o.order_estimated_delivery_date, '')::TIMESTAMPTZ
FROM stg_orders o JOIN stg_customers c ON o.customer_id = c.customer_id JOIN users u ON c.customer_unique_id = u.user_unique_id
WHERE o.order_id IS NOT NULL AND o.order_id != '' ON CONFLICT (order_id) DO NOTHING;

-- 4. ASSERTIONS & VERIFICATION
DO $$
DECLARE
    v_user_count INT;
    v_order_count INT;
    v_null_delivered_count INT;
BEGIN
    SELECT COUNT(*) INTO v_user_count FROM users WHERE user_unique_id IN ('u_unique_100', 'u_unique_200');
    IF v_user_count != 2 THEN
        RAISE EXCEPTION 'Customer Trap Resolution Failed: Expected 2 unique users, found %', v_user_count;
    END IF;

    SELECT COUNT(*) INTO v_order_count FROM orders WHERE order_id IN ('d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44', 'e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a55');
    IF v_order_count != 2 THEN
        RAISE EXCEPTION 'Order Ingestion Failed: Expected 2 orders, found %', v_order_count;
    END IF;

    SELECT COUNT(*) INTO v_null_delivered_count FROM orders WHERE order_id = 'e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a55' AND delivered_customer_date IS NULL;
    IF v_null_delivered_count != 1 THEN
        RAISE EXCEPTION 'Null Date Handling Failed: Empty timestamp string was not correctly converted to NULL';
    END IF;

    RAISE NOTICE 'SUCCESS: WP4 Staging Layer & ETL Pipeline Verification Passed!';
END $$;

ROLLBACK;