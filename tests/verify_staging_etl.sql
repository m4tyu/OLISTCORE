-- ============================================================================
-- VERIFICATION SCRIPT FOR WP4: STAGING LAYER & ETL TRANSFORMATIONS
-- ============================================================================

BEGIN;

-- 1. CLEANUP PREVIOUS STAGING DATA FOR TESTING
TRUNCATE TABLE stg_customers, stg_orders, stg_order_items, stg_payments, stg_products, stg_sellers CASCADE;

-- 2. INSERT MOCK RAW STAGING DATA (Simulating unformatted CSV rows)
INSERT INTO stg_customers (customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state)
VALUES 
    ('c_raw_001', 'u_unique_100', '10001', 'Manila', 'MM'),
    ('c_raw_002', 'u_unique_100', '10001', 'Manila', 'MM'), -- Same user, different customer_id (Customer Trap)
    ('c_raw_003', 'u_unique_200', '20002', 'Tanay', 'RI');

INSERT INTO stg_sellers (seller_id, seller_zip_code_prefix, seller_city, seller_state)
VALUES ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', '30003', 'Quezon City', 'MM');

INSERT INTO stg_products (product_id, product_category_name, product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm)
VALUES ('c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a33', 'electronics', '20', '150', '2', '500', '15', '10', '5');

INSERT INTO stg_orders (order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date)
VALUES 
    ('d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44', 'c_raw_001', 'delivered', '2026-10-01 10:00:00', '2026-10-01 10:05:00', '2026-10-02 12:00:00', '2026-10-04 15:00:00', '2026-10-10 00:00:00'),
    ('e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a55', 'c_raw_002', 'delivered', '2026-10-05 11:00:00', '2026-10-05 11:10:00', '', '', '2026-10-15 00:00:00'); -- Testing empty timestamp string handling

INSERT INTO stg_order_items (order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value)
VALUES 
    ('d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44', '1', 'c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a33', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', '2026-10-05 00:00:00', '200.00', '20.00'),
    ('e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a55', '1', 'c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a33', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', '2026-10-10 00:00:00', '100.00', '10.00');

INSERT INTO stg_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value)
VALUES 
    ('d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44', '1', 'credit_card', '2', '220.00'),
    ('e0eebc99-9c0b-4ef8-bb6d-6bb9bd380a55', '1', 'boleto', '1', '110.00');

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

INSERT INTO orders (order_id, user_id, status, purchase_timestamp, approved_at, delivered_carrier_date, delivered_customer_date, estimated_delivery_date)
SELECT o.order_id::UUID, u.user_id, o.order_status, NULLIF(o.order_purchase_timestamp, '')::TIMESTAMPTZ, NULLIF(o.order_approved_at, '')::TIMESTAMPTZ, NULLIF(o.order_delivered_carrier_date, '')::TIMESTAMPTZ, NULLIF(o.order_delivered_customer_date, '')::TIMESTAMPTZ, NULLIF(o.order_estimated_delivery_date, '')::TIMESTAMPTZ
FROM stg_orders o JOIN stg_customers c ON o.customer_id = c.customer_id JOIN users u ON c.customer_unique_id = u.user_unique_id
WHERE o.order_id IS NOT NULL AND o.order_id != '' ON CONFLICT (order_id) DO NOTHING;

INSERT INTO order_items (order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value)
SELECT order_id::UUID, order_item_id::INT, product_id::UUID, seller_id::UUID, NULLIF(shipping_limit_date, '')::TIMESTAMPTZ, price::NUMERIC(10, 2), freight_value::NUMERIC(10, 2)
FROM stg_order_items WHERE order_id IS NOT NULL AND order_id != '' ON CONFLICT (order_id, order_item_id) DO NOTHING;

INSERT INTO order_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value)
SELECT order_id::UUID, payment_sequential::INT, payment_type, payment_installments::INT, payment_value::NUMERIC(10, 2)
FROM stg_payments WHERE order_id IS NOT NULL AND order_id != '' ON CONFLICT (order_id, payment_sequential) DO NOTHING;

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
        RAISE EXCEPTION 'Null Date Handling Failed: Empty timestamp was not converted to NULL';
    END IF;

    RAISE NOTICE 'SUCCESS: WP4 Staging Layer & ETL Pipeline Verification Passed!';
END $$;

COMMIT;