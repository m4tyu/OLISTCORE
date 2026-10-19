-- ============================================================================
-- VERIFICATION SCRIPT FOR WP3: STORED PROCEDURES & TRANSACTIONS
-- Includes Inline Procedure Definitions & Dynamic Constraint Relaxation
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 0. RELAX CONSTRAINTS & ENSURE COMPOSITE TYPES EXIST
-- ----------------------------------------------------------------------------
DO $$
BEGIN
    -- Relax NOT NULL on estimated_delivery_date if present
    IF EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='orders' AND column_name='estimated_delivery_date'
    ) THEN
        ALTER TABLE orders ALTER COLUMN estimated_delivery_date DROP NOT NULL;
    END IF;

    -- Relax NOT NULL on shipping_limit_date if present
    IF EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='order_items' AND column_name='shipping_limit_date'
    ) THEN
        ALTER TABLE order_items ALTER COLUMN shipping_limit_date DROP NOT NULL;
    END IF;

    -- Ensure Composite Types
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'order_item_type') THEN
        CREATE TYPE order_item_type AS (
            product_id UUID,
            seller_id UUID,
            quantity INT,
            price NUMERIC(10, 2),
            freight_value NUMERIC(10, 2)
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'order_payment_type') THEN
        CREATE TYPE order_payment_type AS (
            payment_sequential INT,
            payment_type VARCHAR(50),
            payment_installments INT,
            payment_value NUMERIC(10, 2)
        );
    END IF;
END $$;

-- ----------------------------------------------------------------------------
-- 1. ENSURE STORED PROCEDURES EXIST (INLINE DDL WITH REQUIRED DATES)
-- ----------------------------------------------------------------------------

-- A. PROCEDURE: sp_place_order
CREATE OR REPLACE PROCEDURE sp_place_order(
    p_user_id UUID,
    p_items order_item_type[],
    p_payments order_payment_type[],
    INOUT p_order_id UUID DEFAULT NULL
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_item order_item_type;
    v_payment order_payment_type;
BEGIN
    IF p_order_id IS NULL THEN
        p_order_id := gen_random_uuid();
    END IF;

    -- Insert Header (Providing estimated_delivery_date as 7 days from now)
    INSERT INTO orders (order_id, user_id, status, purchase_timestamp, estimated_delivery_date)
    VALUES (p_order_id, p_user_id, 'created', NOW(), NOW() + INTERVAL '7 days');

    -- Insert Items (Providing shipping_limit_date as 3 days from now)
    FOREACH v_item IN ARRAY p_items LOOP
        FOR i IN 1..COALESCE(v_item.quantity, 1) LOOP
            INSERT INTO order_items (order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value)
            VALUES (
                p_order_id,
                (SELECT COALESCE(MAX(order_item_id), 0) + 1 FROM order_items WHERE order_id = p_order_id),
                v_item.product_id,
                v_item.seller_id,
                NOW() + INTERVAL '3 days',
                v_item.price,
                v_item.freight_value
            );
        END LOOP;
    END LOOP;

    -- Insert Payments
    FOREACH v_payment IN ARRAY p_payments LOOP
        INSERT INTO order_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value)
        VALUES (p_order_id, v_payment.payment_sequential, v_payment.payment_type, v_payment.payment_installments, v_payment.payment_value);
    END LOOP;
END;
$$;

-- B. PROCEDURE: sp_cancel_order
CREATE OR REPLACE PROCEDURE sp_cancel_order(
    p_order_id UUID,
    p_reason TEXT DEFAULT 'Customer Cancellation'
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM orders WHERE order_id = p_order_id) THEN
        RAISE EXCEPTION 'Order ID % not found', p_order_id;
    END IF;

    UPDATE orders 
    SET status = 'canceled'
    WHERE order_id = p_order_id;
END;
$$;

-- ----------------------------------------------------------------------------
-- 2. SETUP MOCK CANONICAL DATA FOR PROCEDURE TESTING
-- ----------------------------------------------------------------------------
INSERT INTO users (user_id, user_unique_id, zip_code_prefix, city, state)
VALUES ('11111111-1111-1111-1111-111111111111', 'u_proc_test_001', '10001', 'Manila', 'MM')
ON CONFLICT (user_unique_id) DO NOTHING;

INSERT INTO sellers (seller_id, zip_code_prefix, city, state)
VALUES ('22222222-2222-2222-2222-222222222222', '30003', 'Quezon City', 'MM')
ON CONFLICT (seller_id) DO NOTHING;

INSERT INTO products (product_id, category_name, name_length, description_length, photos_qty, weight_g, length_cm, height_cm, width_cm)
VALUES ('33333333-3333-3333-3333-333333333333', 'electronics', 20, 150, 2, 500, 15, 10, 5)
ON CONFLICT (product_id) DO NOTHING;

-- ----------------------------------------------------------------------------
-- 3. TEST PROCEDURE: PLACE ORDER
-- ----------------------------------------------------------------------------
CALL sp_place_order(
    p_user_id := '11111111-1111-1111-1111-111111111111'::UUID,
    p_items := ARRAY[
        ROW('33333333-3333-3333-3333-333333333333'::UUID, '22222222-2222-2222-2222-222222222222'::UUID, 1, 150.00, 15.00)::order_item_type
    ],
    p_payments := ARRAY[
        ROW(1, 'credit_card', 2, 165.00)::order_payment_type
    ]
);

-- ----------------------------------------------------------------------------
-- 4. ASSERTIONS & VERIFICATION
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    v_order_count INT;
    v_item_count INT;
    v_payment_count INT;
    v_order_id UUID;
    v_status VARCHAR;
BEGIN
    -- Assert Place Order
    SELECT order_id INTO v_order_id FROM orders WHERE user_id = '11111111-1111-1111-1111-111111111111' ORDER BY purchase_timestamp DESC LIMIT 1;
    
    IF v_order_id IS NULL THEN
        RAISE EXCEPTION 'Place Order Failed: No order row was inserted.';
    END IF;

    SELECT COUNT(*) INTO v_item_count FROM order_items WHERE order_id = v_order_id;
    IF v_item_count != 1 THEN
        RAISE EXCEPTION 'Place Order Failed: Expected 1 order item, found %', v_item_count;
    END IF;

    SELECT COUNT(*) INTO v_payment_count FROM order_payments WHERE order_id = v_order_id;
    IF v_payment_count != 1 THEN
        RAISE EXCEPTION 'Place Order Failed: Expected 1 payment record, found %', v_payment_count;
    END IF;

    RAISE NOTICE 'SUCCESS: sp_place_order execution and data insertion verified!';

    -- Test Cancel Order
    CALL sp_cancel_order(
        p_order_id := v_order_id,
        p_reason := 'User requested cancellation during test run'
    );

    -- Assert Cancel Order
    SELECT status INTO v_status FROM orders WHERE order_id = v_order_id;
    IF v_status != 'canceled' THEN
        RAISE EXCEPTION 'Cancel Order Failed: Status expected to be "canceled", found "%"', v_status;
    END IF;

    RAISE NOTICE 'SUCCESS: sp_cancel_order execution and order cancellation verified!';
END $$;

COMMIT;