-- One row per seller; aggregate items before any other joins to avoid fan-out.
WITH selected AS (
 SELECT order_id FROM orders
 WHERE purchase_timestamp >= %(start)s AND purchase_timestamp < %(stop)s
 AND status NOT IN ('canceled','unavailable')
), totals AS (
 SELECT i.seller_id, count(DISTINCT i.order_id) AS order_count,
        sum(i.price) AS gmv, sum(i.freight_value) AS freight
 FROM order_items i JOIN selected o USING(order_id) GROUP BY i.seller_id
)
SELECT s.seller_id,s.city,s.state,t.order_count,t.gmv,t.freight
FROM totals t JOIN sellers s USING(seller_id)
ORDER BY t.gmv DESC,s.seller_id;
