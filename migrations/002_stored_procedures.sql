-- ============================================================================
-- 002_stored_procedures.sql
-- Description: Production-Grade Transactional Logic with Enterprise Validation
-- ============================================================================

CREATE OR REPLACE PROCEDURE sp_place_order(
    IN  p_user_id                   UUID,
    IN  p_customer_token            UUID,
    IN  p_estimated_delivery_date   TIMESTAMPTZ,
    IN  p_items                     JSONB,
    IN  p_payments                  JSONB,
    OUT p_order_id                  UUID,
    OUT p_total_amount              NUMERIC(10, 2),
    OUT p_status                    VARCHAR(32)
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_total_items_cost          NUMERIC(10, 2) := 0.00;
    v_total_freight_cost        NUMERIC(10, 2) := 0.00;
    v_total_obligation          NUMERIC(10, 2) := 0.00;
    v_total_settled             NUMERIC(10, 2) := 0.00;
    v_invalid_items_count       INTEGER := 0;
    v_invalid_payments_count    INTEGER := 0;
    v_user_exists               BOOLEAN := FALSE;
BEGIN
    -- 1. Referential Integrity Pre-check: Canonical Buyer
    SELECT EXISTS (
        SELECT 1 FROM users WHERE user_id = p_user_id
    ) INTO v_user_exists;

    IF NOT v_user_exists THEN
        RAISE EXCEPTION 'USER_NOT_FOUND: User ID % does not exist in master registry.', p_user_id
            USING ERRCODE = '23503';
    END IF;

    -- 2. Payload & Parameter Structure Guards
    IF p_estimated_delivery_date IS NULL THEN
        RAISE EXCEPTION 'MISSING_DATE: Estimated delivery date must be provided.'
            USING ERRCODE = '22023';
    END IF;

    IF p_customer_token IS NULL THEN
        RAISE EXCEPTION 'MISSING_TOKEN: Customer session token is required.'
            USING ERRCODE = '22023';
    END IF;

    IF p_items IS NULL OR jsonb_typeof(p_items) <> 'array' OR jsonb_array_length(p_items) = 0 THEN
        RAISE EXCEPTION 'EMPTY_CART: Order checkout requires a non-empty array of items.'
            USING ERRCODE = '22023';
    END IF;

    IF p_payments IS NULL OR jsonb_typeof(p_payments) <> 'array' OR jsonb_array_length(p_payments) = 0 THEN
        RAISE EXCEPTION 'ZERO_PAYMENT: Order checkout requires a non-empty array of payments.'
            USING ERRCODE = '22023';
    END IF;

    -- 3. Set-Based Item Validation and Aggregation
    SELECT 
        COALESCE(SUM(i.price), 0.00),
        COALESCE(SUM(i.freight_value), 0.00),
        COUNT(*) FILTER (WHERE i.price < 0.00 OR i.freight_value < 0.00 OR i.order_item_id < 1)
    INTO 
        v_total_items_cost,
        v_total_freight_cost,
        v_invalid_items_count
    FROM jsonb_to_recordset(p_items) AS i(
        order_item_id       SMALLINT,
        product_id          UUID,
        seller_id           UUID,
        shipping_limit_date TIMESTAMPTZ,
        price               NUMERIC(10, 2),
        freight_value       NUMERIC(10, 2)
    );

    IF v_invalid_items_count > 0 THEN
        RAISE EXCEPTION 'INVALID_ITEM_BOUNDS: Items contain negative pricing, negative freight, or invalid sequence numbering.'
            USING ERRCODE = '23514';
    END IF;

    v_total_obligation := v_total_items_cost + v_total_freight_cost;

    -- 4. Set-Based Payment Validation and Aggregation
    SELECT 
        COALESCE(SUM(p.payment_value), 0.00),
        COUNT(*) FILTER (WHERE p.payment_value < 0.00 OR p.payment_installments < 1 OR p.payment_sequential < 1)
    INTO 
        v_total_settled,
        v_invalid_payments_count
    FROM jsonb_to_recordset(p_payments) AS p(
        payment_sequential   SMALLINT,
        payment_type         VARCHAR(32),
        payment_installments SMALLINT,
        payment_value        NUMERIC(10, 2)
    );

    IF v_invalid_payments_count > 0 THEN
        RAISE EXCEPTION 'INVALID_PAYMENT_BOUNDS: Payments contain negative values, installments < 1, or invalid sequence numbering.'
            USING ERRCODE = '23514';
    END IF;

    -- 5. Strict Ledger Balancing Assertion (FR-02)
    IF v_total_obligation <> v_total_settled THEN
        RAISE EXCEPTION 'LEDGER_MISMATCH: Gross obligation (%) does not balance settled payments (%). Delta: %', 
            v_total_obligation, 
            v_total_settled, 
            (v_total_obligation - v_total_settled)
            USING ERRCODE = 'P0001';
    END IF;

    -- 6. Internal Order UUID Generation
    p_order_id := gen_random_uuid();

    -- 7. Insert Order Header
    INSERT INTO orders (
        order_id,
        user_id,
        customer_token, -- [FIX]: Insert token into table
        status,
        purchase_timestamp,
        estimated_delivery_date
    ) VALUES (
        p_order_id,
        p_user_id,
        p_customer_token,
        'created',
        CURRENT_TIMESTAMP,
        p_estimated_delivery_date
    );

    -- 8. Set-Based Bulk Insert: Order Items
    INSERT INTO order_items (
        order_id,
        order_item_id,
        product_id,
        seller_id,
        shipping_limit_date,
        price,
        freight_value
    )
    SELECT 
        p_order_id,
        i.order_item_id,
        i.product_id,
        i.seller_id,
        COALESCE(i.shipping_limit_date, CURRENT_TIMESTAMP + INTERVAL '3 days'),
        i.price,
        i.freight_value
    FROM jsonb_to_recordset(p_items) AS i(
        order_item_id       SMALLINT,
        product_id          UUID,
        seller_id           UUID,
        shipping_limit_date TIMESTAMPTZ,
        price               NUMERIC(10, 2),
        freight_value       NUMERIC(10, 2)
    );

    -- 9. Set-Based Bulk Insert: Order Payments
    INSERT INTO order_payments (
        order_id,
        payment_sequential,
        payment_type,
        payment_installments,
        payment_value
    )
    SELECT 
        p_order_id,
        p.payment_sequential,
        p.payment_type,
        p.payment_installments,
        p.payment_value
    FROM jsonb_to_recordset(p_payments) AS p(
        payment_sequential   SMALLINT,
        payment_type         VARCHAR(32),
        payment_installments SMALLINT,
        payment_value        NUMERIC(10, 2)
    );

    -- 10. Successful Return Assignment
    p_total_amount := v_total_obligation;
    p_status := 'COMMITTED';
END;
$$;

-- ----------------------------------------------------------------------------
-- PROCEDURE: sp_cancel_order
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE sp_cancel_order(
    p_order_id UUID
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_current_status VARCHAR(32);
BEGIN
    -- 1. Pessimistic Row Locking via SELECT FOR UPDATE
    SELECT status INTO v_current_status
    FROM orders
    WHERE order_id = p_order_id
    FOR UPDATE;

    -- 2. Check if Order Exists
    IF NOT FOUND THEN
        -- [FIX]: Unique Error Code
        RAISE EXCEPTION 'ORDER_NOT_FOUND: Order with ID % does not exist.', p_order_id
            USING ERRCODE = 'P0002'; 
    END IF;

    -- 3. Enforce State Machine Policy 
    IF v_current_status IN ('shipped', 'delivered') THEN
        -- [FIX]: Unique Error Code
        RAISE EXCEPTION 'CANNOT_CANCEL: Cannot cancel order %. Order is already in % state.', p_order_id, v_current_status
            USING ERRCODE = 'P0003';
    ELSIF v_current_status = 'canceled' THEN
        -- [FIX]: Unique Error Code
        RAISE EXCEPTION 'ALREADY_CANCELED: Order % is already canceled (Status: %).', p_order_id, v_current_status
            USING ERRCODE = 'P0004';
    ELSIF v_current_status NOT IN ('created', 'approved', 'invoiced', 'processing') THEN
        -- [FIX]: Unique Error Code
        RAISE EXCEPTION 'INVALID_STATE: Order % cannot be canceled from current status %.', p_order_id, v_current_status
            USING ERRCODE = 'P0005';
    END IF;

    -- 4. Perform Soft Status Update
    UPDATE orders
    SET status = 'canceled'
    WHERE order_id = p_order_id;

END;
$$;