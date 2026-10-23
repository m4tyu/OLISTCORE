-- Profile history access path; evaluate against representative measurements.
CREATE INDEX idx_orders_profile_history ON orders(user_id,purchase_timestamp DESC,order_id);
-- Existing orders receive a baseline only; this does not invent past transitions.
INSERT INTO order_status_events(order_id,old_status,new_status,reason)
SELECT o.order_id,NULL,o.status,'Baseline at migration; prior transitions unknown'
FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_status_events e WHERE e.order_id=o.order_id);
