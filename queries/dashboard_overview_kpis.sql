WITH selected AS (
 SELECT order_id,status FROM orders
 WHERE purchase_timestamp >= %(start)s AND purchase_timestamp < %(stop)s
)
SELECT count(*),count(*) FILTER(WHERE status NOT IN ('canceled','unavailable')),
 count(*) FILTER(WHERE status='canceled'),
 (SELECT coalesce(sum(i.price),0) FROM order_items i JOIN selected o USING(order_id)
 WHERE o.status NOT IN ('canceled','unavailable'))
FROM selected;
