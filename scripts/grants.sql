-- Reapply approved privileges after a --no-privileges restore. Requires provisioned group roles.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO olist_app_role,olist_ingest_role,olist_analyst_role;
GRANT SELECT ON users,orders,order_items,order_payments,sellers,products,order_status_events,order_liabilities
 TO olist_app_role,olist_ingest_role,olist_analyst_role;
GRANT INSERT ON users,sellers,products,orders,order_items,order_payments TO olist_ingest_role;
REVOKE INSERT ON order_status_events FROM olist_ingest_role;
REVOKE USAGE ON SEQUENCE order_status_events_event_id_seq FROM olist_ingest_role;
REVOKE ALL ON PROCEDURE sp_place_order(uuid,uuid,timestamptz,jsonb,jsonb) FROM PUBLIC;
REVOKE ALL ON PROCEDURE sp_cancel_order(uuid),sp_cancel_order(uuid,text,uuid) FROM PUBLIC;
GRANT EXECUTE ON PROCEDURE sp_place_order(uuid,uuid,timestamptz,jsonb,jsonb),sp_cancel_order(uuid,text,uuid) TO olist_app_role;
-- Legacy one-argument cancellation remains available to migration owners only.
