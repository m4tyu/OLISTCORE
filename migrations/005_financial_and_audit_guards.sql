-- Finite exact money and restricted audit writes.
ALTER TABLE order_items ADD CONSTRAINT finite_item_money CHECK(price <> 'NaN'::numeric AND freight_value <> 'NaN'::numeric);
ALTER TABLE order_payments ADD CONSTRAINT finite_payment_money CHECK(payment_value <> 'NaN'::numeric);
ALTER TABLE order_liabilities ADD CONSTRAINT finite_liability_money CHECK(amount <> 'NaN'::numeric);
ALTER FUNCTION record_order_status() SECURITY DEFINER;
ALTER FUNCTION record_order_status() SET search_path=pg_catalog,public;
REVOKE INSERT ON order_status_events FROM olist_ingest_role;
REVOKE USAGE ON SEQUENCE order_status_events_event_id_seq FROM olist_ingest_role;
