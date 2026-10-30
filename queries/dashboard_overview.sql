-- Count order facts independently; allocate item amounts once across grouping sets.
WITH selected AS NOT MATERIALIZED (
 SELECT order_id,status,date_trunc('month',purchase_timestamp AT TIME ZONE 'UTC')::date AS month
 FROM orders WHERE purchase_timestamp >= %(start)s AND purchase_timestamp < %(stop)s
), counts AS MATERIALIZED (
 SELECT month,status,GROUPING(month,status) AS kind,count(*) AS total,
 count(*) FILTER(WHERE status NOT IN ('canceled','unavailable')) AS eligible
 FROM selected GROUP BY GROUPING SETS ((),(month),(status))
), money AS MATERIALIZED (
 SELECT o.month,coalesce(nullif(trim(p.category_name),''),'Uncategorized') AS category,
 coalesce(nullif(trim(s.state),''),'Unknown') AS state,
 GROUPING(o.month,coalesce(nullif(trim(p.category_name),''),'Uncategorized'),coalesce(nullif(trim(s.state),''),'Unknown')) AS kind,
 sum(i.price) AS gmv,sum(i.freight_value) AS freight
 FROM selected o JOIN order_items i USING(order_id)
 LEFT JOIN products p USING(product_id) LEFT JOIN sellers s USING(seller_id)
 WHERE o.status NOT IN ('canceled','unavailable')
 GROUP BY GROUPING SETS ((),(o.month),(coalesce(nullif(trim(p.category_name),''),'Uncategorized')),(coalesce(nullif(trim(s.state),''),'Unknown')))
), months AS (
 SELECT generate_series(date_trunc('month',%(start)s::timestamptz AT TIME ZONE 'UTC'),
 date_trunc('month',(%(stop)s::timestamptz-interval '1 day') AT TIME ZONE 'UTC'),interval '1 month')::date AS month
)
SELECT 'total' AS section,'' AS key,c.total AS orders,coalesce(m.gmv,0) AS gmv,coalesce(m.freight,0) AS freight
 FROM counts c CROSS JOIN money m WHERE c.kind=3 AND m.kind=7
UNION ALL
SELECT 'status',status,total,0,0 FROM counts WHERE kind=2
UNION ALL
SELECT 'month',to_char(m.month,'YYYY-MM'),coalesce(c.eligible,0),coalesce(v.gmv,0),0 FROM months m
 LEFT JOIN counts c ON c.month=m.month AND c.kind=1
 LEFT JOIN money v ON v.month=m.month AND v.kind=3
UNION ALL
SELECT 'category',category,0,gmv,0 FROM money WHERE kind=5
UNION ALL
SELECT 'region',state,0,gmv,0 FROM money WHERE kind=6;
