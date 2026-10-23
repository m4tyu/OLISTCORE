-- One buyer only: aggregate payments separately so split payments do not multiply items.
SELECT u.user_id,u.user_unique_id,u.zip_code_prefix,u.city,u.state,
       coalesce(h.lifetime_spend,0) AS lifetime_spend,
       coalesce(h.orders,'[]'::jsonb) AS orders
FROM users u
LEFT JOIN LATERAL (
 SELECT sum(CASE WHEN o.status NOT IN ('canceled','unavailable') THEN coalesce(p.total,0) ELSE 0 END) AS lifetime_spend,
        jsonb_agg(jsonb_build_object('order_id',o.order_id,'status',o.status,
          'purchase_timestamp',o.purchase_timestamp,'allocated_payments',coalesce(p.total,0),
          'delivered_customer_date',o.delivered_customer_date)
          ORDER BY o.purchase_timestamp,o.order_id) AS orders
 FROM orders o
 LEFT JOIN LATERAL (SELECT sum(payment_value) AS total FROM order_payments WHERE order_id=o.order_id) p ON true
 WHERE o.user_id=u.user_id
) h ON true
WHERE u.user_unique_id=%s;
