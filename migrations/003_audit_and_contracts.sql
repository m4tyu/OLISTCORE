-- Forward migration: audit, retention, pending liabilities and procedure contracts.
-- Applied atomically by scripts/migrate.py; run manually inside a transaction if needed.
DROP PROCEDURE IF EXISTS sp_place_order(uuid,timestamptz,jsonb,jsonb);
ALTER TABLE order_items DROP CONSTRAINT IF EXISTS order_items_order_id_fkey;
ALTER TABLE order_items ADD CONSTRAINT order_items_order_id_fkey FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE RESTRICT;
ALTER TABLE order_payments DROP CONSTRAINT IF EXISTS order_payments_order_id_fkey;
ALTER TABLE order_payments ADD CONSTRAINT order_payments_order_id_fkey FOREIGN KEY(order_id) REFERENCES orders(order_id) ON DELETE RESTRICT;

CREATE TABLE order_status_events (
    event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id UUID NOT NULL REFERENCES orders(order_id) ON DELETE RESTRICT,
    old_status VARCHAR(32), new_status VARCHAR(32) NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    reason TEXT, actor_user_id UUID REFERENCES users(user_id) ON DELETE RESTRICT,
    database_actor TEXT NOT NULL DEFAULT session_user
);
CREATE INDEX idx_order_events_history ON order_status_events(order_id,changed_at,event_id);
CREATE TABLE order_liabilities (
    order_id UUID NOT NULL,
    payment_sequential SMALLINT NOT NULL,
    amount NUMERIC(10,2) NOT NULL CHECK(amount >= 0),
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','settled','voided')),
    voided_at TIMESTAMPTZ,
    PRIMARY KEY(order_id,payment_sequential),
    FOREIGN KEY(order_id,payment_sequential) REFERENCES order_payments(order_id,payment_sequential) ON DELETE RESTRICT,
    CHECK ((status='voided') = (voided_at IS NOT NULL))
);
CREATE FUNCTION record_order_status() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP='INSERT' OR OLD.status IS DISTINCT FROM NEW.status THEN
        INSERT INTO order_status_events(order_id,old_status,new_status,reason,actor_user_id)
        VALUES (NEW.order_id, CASE WHEN TG_OP='INSERT' THEN NULL ELSE OLD.status END,
            NEW.status, nullif(current_setting('olist.cancel_reason',true),''),
            nullif(current_setting('olist.actor_user_id',true),'')::uuid);
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER order_status_audit AFTER INSERT OR UPDATE OF status ON orders
FOR EACH ROW EXECUTE FUNCTION record_order_status();
CREATE FUNCTION prevent_order_delete() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Order history cannot be deleted; use cancellation' USING ERRCODE='22023'; END $$;
CREATE TRIGGER retain_orders BEFORE DELETE ON orders FOR EACH ROW EXECUTE FUNCTION prevent_order_delete();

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
SECURITY DEFINER
SET search_path = pg_catalog, public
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

    IF p_items IS NULL OR jsonb_typeof(p_items) <> 'array' THEN
        RAISE EXCEPTION 'Items must be an array' USING ERRCODE='22023';
    END IF;
    IF jsonb_array_length(p_items) NOT BETWEEN 1 AND 1000 THEN
        RAISE EXCEPTION 'EMPTY_CART: Order checkout requires a non-empty array of items.'
            USING ERRCODE = '22023';
    END IF;

    IF p_payments IS NULL OR jsonb_typeof(p_payments) <> 'array' THEN
        RAISE EXCEPTION 'Payments must be an array' USING ERRCODE='22023';
    END IF;
    IF jsonb_array_length(p_payments) NOT BETWEEN 1 AND 100 THEN
        RAISE EXCEPTION 'ZERO_PAYMENT: Order checkout requires a non-empty array of payments.'
            USING ERRCODE = '22023';
    END IF;

    IF EXISTS (SELECT 1 FROM jsonb_array_elements(p_items) AS e
        WHERE jsonb_typeof(e) <> 'object'
        OR (e->>'price')::numeric <> trunc((e->>'price')::numeric, 2)
        OR (e->>'freight_value')::numeric <> trunc((e->>'freight_value')::numeric, 2)
        OR (e->>'price') IN ('NaN','Infinity','-Infinity')
        OR (e->>'freight_value') IN ('NaN','Infinity','-Infinity'))
       OR EXISTS (SELECT 1 FROM jsonb_array_elements(p_payments) AS e
        WHERE jsonb_typeof(e) <> 'object'
        OR (e->>'payment_value')::numeric <> trunc((e->>'payment_value')::numeric, 2)
        OR (e->>'payment_value') IN ('NaN','Infinity','-Infinity')) THEN
        RAISE EXCEPTION 'Invalid money precision or nonfinite value' USING ERRCODE='22023';
    END IF;

    -- 3. Set-Based Item Validation and Aggregation
    SELECT 
        COALESCE(SUM(i.price), 0.00),
        COALESCE(SUM(i.freight_value), 0.00),
        COUNT(*) FILTER (WHERE i.price IS NULL OR i.freight_value IS NULL OR i.product_id IS NULL OR i.seller_id IS NULL OR i.order_item_id IS NULL OR i.price < 0.00 OR i.freight_value < 0.00 OR i.order_item_id < 1)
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
        COUNT(*) FILTER (WHERE p.payment_value IS NULL OR p.payment_type IS NULL OR p.payment_installments IS NULL OR p.payment_sequential IS NULL OR p.payment_value < 0.00 OR p.payment_installments < 1 OR p.payment_sequential < 1)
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

    INSERT INTO order_liabilities(order_id, payment_sequential, amount)
    SELECT order_id, payment_sequential, payment_value FROM order_payments WHERE order_id=p_order_id;

    -- 10. Successful Return Assignment
    p_total_amount := v_total_obligation;
    p_status := 'COMMITTED';
END;
$$;


CREATE OR REPLACE PROCEDURE sp_cancel_order(p_order_id UUID, p_reason TEXT, p_actor UUID)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE current_status text; owner_id uuid;
BEGIN
    SELECT status,user_id INTO current_status,owner_id FROM orders WHERE order_id=p_order_id FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'ORDER_NOT_FOUND' USING ERRCODE='P0002'; END IF;
    IF p_actor IS NOT NULL AND p_actor<>owner_id THEN RAISE EXCEPTION 'ORDER_NOT_FOUND' USING ERRCODE='P0002'; END IF;
    IF p_reason IS NULL OR length(btrim(p_reason)) NOT BETWEEN 1 AND 500 THEN
        RAISE EXCEPTION 'Cancellation reason required (1-500 characters)' USING ERRCODE='22023';
    END IF;
    IF current_status IN ('shipped','delivered') THEN
        RAISE EXCEPTION 'CANNOT_CANCEL' USING ERRCODE='22023';
    ELSIF current_status='canceled' THEN
        RAISE EXCEPTION 'ALREADY_CANCELED' USING ERRCODE='22023';
    ELSIF current_status NOT IN ('created','approved','invoiced','processing') THEN
        RAISE EXCEPTION 'INVALID_STATE' USING ERRCODE='22023';
    END IF;
    PERFORM set_config('olist.cancel_reason',btrim(p_reason),true);
    PERFORM set_config('olist.actor_user_id',coalesce(p_actor::text,''),true);
    UPDATE orders SET status='canceled' WHERE order_id=p_order_id;
    UPDATE order_liabilities SET status='voided',voided_at=clock_timestamp()
      WHERE order_id=p_order_id AND status='pending';
    PERFORM set_config('olist.cancel_reason','',true);
    PERFORM set_config('olist.actor_user_id','',true);
END $$;
-- Compatibility for SQL callers: reason is explicitly marked as legacy/unspecified.
CREATE OR REPLACE PROCEDURE sp_cancel_order(p_order_id UUID)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
BEGIN CALL sp_cancel_order(p_order_id,'Unspecified reason (legacy SQL caller)',NULL); END $$;

DO $$ BEGIN
    IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='olist_app_role') THEN CREATE ROLE olist_app_role NOLOGIN; END IF;
    IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='olist_ingest_role') THEN CREATE ROLE olist_ingest_role NOLOGIN; END IF;
    IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='olist_analyst_role') THEN CREATE ROLE olist_analyst_role NOLOGIN; END IF;
END $$;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO olist_app_role,olist_ingest_role,olist_analyst_role;
GRANT SELECT ON users,orders,order_items,order_payments,sellers,products,order_status_events,order_liabilities
 TO olist_app_role,olist_ingest_role,olist_analyst_role;
GRANT INSERT ON users,sellers,products,orders,order_items,order_payments TO olist_ingest_role;
GRANT INSERT ON order_status_events TO olist_ingest_role;
GRANT USAGE ON SEQUENCE order_status_events_event_id_seq TO olist_ingest_role;
REVOKE ALL ON PROCEDURE sp_place_order(uuid,uuid,timestamptz,jsonb,jsonb) FROM PUBLIC;
REVOKE ALL ON PROCEDURE sp_cancel_order(uuid),sp_cancel_order(uuid,text,uuid) FROM PUBLIC;
GRANT EXECUTE ON PROCEDURE sp_place_order(uuid,uuid,timestamptz,jsonb,jsonb),sp_cancel_order(uuid,text,uuid) TO olist_app_role;
-- Legacy one-argument cancellation remains available to migration owners only.
