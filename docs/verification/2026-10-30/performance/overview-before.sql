-- Order counts come from orders, independently of item cardinality.
-- Every eligible item contributes once; payments are deliberately not joined.
WITH selected AS MATERIALIZED (
 SELECT order_id,status,purchase_timestamp FROM orders
 WHERE purchase_timestamp >= %(start)s AND purchase_timestamp < %(stop)s
), eligible AS (
 SELECT * FROM selected WHERE status NOT IN ('canceled','unavailable')
), lines AS MATERIALIZED (
 SELECT i.product_id,i.seller_id,i.price,i.freight_value FROM eligible o JOIN order_items i USING(order_id)
), monthly AS (
 SELECT date_trunc('month',o.purchase_timestamp AT TIME ZONE 'UTC')::date AS month,
 count(DISTINCT o.order_id) AS orders,coalesce(sum(i.price),0) AS gmv
 FROM eligible o LEFT JOIN order_items i USING(order_id) GROUP BY 1
), months AS (
 SELECT generate_series(date_trunc('month',%(start)s::timestamptz AT TIME ZONE 'UTC'),
 date_trunc('month',(%(stop)s::timestamptz-interval '1 day') AT TIME ZONE 'UTC'),interval '1 month')::date AS month
)
SELECT 'total' AS section,'' AS key,(SELECT count(*) FROM selected) AS orders,
 coalesce(sum(price),0) AS gmv,coalesce(sum(freight_value),0) AS freight FROM lines
UNION ALL
SELECT 'status',status,count(*),0,0 FROM selected GROUP BY status
UNION ALL
SELECT 'month',to_char(m.month,'YYYY-MM'),coalesce(v.orders,0),coalesce(v.gmv,0),0
 FROM months m LEFT JOIN monthly v USING(month)
UNION ALL
SELECT 'category',coalesce(nullif(trim(p.category_name),''),'Uncategorized'),0,sum(l.price),0
 FROM lines l LEFT JOIN products p USING(product_id) GROUP BY 2
UNION ALL
SELECT 'region',coalesce(nullif(trim(s.state),''),'Unknown'),0,sum(l.price),0
 FROM lines l LEFT JOIN sellers s USING(seller_id) GROUP BY 2;
