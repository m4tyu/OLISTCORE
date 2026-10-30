-- Four-table workload. Stream payment-key deduplication over the existing primary key.
-- DISTINCT ON preserves split-payment semantics without a large hash aggregate.
-- Booked GMV excludes freight and canceled/unavailable orders; UTC purchase month.
WITH paid AS (SELECT DISTINCT ON (order_id) order_id FROM order_payments ORDER BY order_id),
monthly AS (
 SELECT date_trunc('month',o.purchase_timestamp AT TIME ZONE 'UTC') AS month,
        i.seller_id,count(DISTINCT o.order_id) AS order_count,
        sum(i.price) AS gmv,sum(i.freight_value) AS allocated_freight
 FROM orders o JOIN order_items i USING(order_id) JOIN paid p USING(order_id)
 WHERE o.status NOT IN ('canceled','unavailable')
 GROUP BY 1,i.seller_id
)
SELECT m.month,s.seller_id,s.city,m.order_count,m.gmv,m.allocated_freight
FROM monthly m JOIN sellers s USING(seller_id) ORDER BY m.month,s.seller_id;
