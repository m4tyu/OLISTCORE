-- ============================================================================
-- VERIFICATION SCRIPT FOR WP3: STORED PROCEDURES & TRANSACTIONS
-- Description: Verifies the actual JSONB parsing procedures deployed in 002.
-- ============================================================================

BEGIN;

-- ----------------------------------------------------------------------------
-- 1. SETUP MOCK CANONICAL DATA FOR PROCEDURE TESTING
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
-- 2. TEST PROCEDURE: PLACE ORDER (Using Strict JSONB Payload)
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    v_order_id UUID;
    v_total_amount NUMERIC(10, 2);
    v_status VARCHAR(32);
    v_items JSONB := '[
        {
            "order_item_id": 1, 
            "product_id": "33333333-3333-3333-3333-333333333333", 
            "seller_id": "22222222-2222-2222-2222-222222222222", 
            "price": 150.00, 
            "freight_value": 15.00
        }
    ]'::JSONB;
    v_payments JSONB := '[
        {
            "payment_sequential": 1, 
            "payment_type": "credit_card", 
            "payment_installments": 2, 
            "payment_value": 165.00
        }
    ]'::JSONB;
BEGIN
    -- Execute Actual Deployed Stored Procedure
    CALL sp_place_order(
        p_user_id := '11111111-1111-1111-1111-111111111111'::UUID,
        p_customer_token := '55555555-5555-5555-5555-555555555555'::UUID, -- [FIX]: Passed mock session token
        p_estimated_delivery_date := NOW() + INTERVAL '7 days',
        p_items := v_items,
        p_payments := v_payments,
        p_order_id := v_order_id,
        p_total_amount := v_total_amount,
        p_status := v_status
    );

    -- 3. ASSERTIONS FOR CREATION AND LEDGER BALANCING
    IF v_order_id IS NULL THEN
        RAISE EXCEPTION 'Place Order Failed: Internal Order UUID was not generated.';
    END IF;

    IF v_total_amount != 165.00 THEN
        RAISE EXCEPTION 'Ledger Calculation Failed: Expected 165.00, got %', v_total_amount;
    END IF;

    RAISE NOTICE 'SUCCESS: sp_place_order executed and JSONB payload successfully balanced! Order ID: %', v_order_id;

    -- 4. TEST PROCEDURE: CANCEL ORDER (State Transition Check)
    CALL sp_cancel_order(
        p_order_id := v_order_id
    );

    -- 5. ASSERTIONS FOR CANCELLATION
    SELECT status INTO v_status FROM orders WHERE order_id = v_order_id;
    IF v_status != 'canceled' THEN
        RAISE EXCEPTION 'Cancel Order Failed: Status expected to be "canceled", found "%"', v_status;
    END IF;

    RAISE NOTICE 'SUCCESS: sp_cancel_order happy path verified; parallel locking requires separate sessions.';
END $$;

ROLLBACK;