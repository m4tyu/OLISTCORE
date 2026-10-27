-- Resolve first observed eligible purchase BEFORE applying acquisition filters.
-- Canonical user_id, not checkout-specific customer_token, identifies the buyer.
WITH history AS MATERIALIZED (
 SELECT user_id,(purchase_timestamp AT TIME ZONE 'UTC')::date AS day,
        date_trunc('month',purchase_timestamp AT TIME ZONE 'UTC')::date AS month
 FROM orders WHERE status NOT IN ('canceled','unavailable')
 AND purchase_timestamp < %(stop_observation)s
), buyers AS (
 SELECT user_id,min(day) AS first_day,count(*) AS purchases
 FROM history GROUP BY user_id
), acquired AS (
 SELECT *,date_trunc('month',first_day)::date AS cohort
 FROM buyers WHERE first_day BETWEEN %(start_date)s AND %(end_date)s
), sizes AS (
 SELECT cohort,count(*) AS buyers,count(*) FILTER(WHERE purchases>1) AS repeats
 FROM acquired GROUP BY cohort
), activity AS (
 SELECT a.cohort,h.month,count(DISTINCT a.user_id) AS active
 FROM acquired a JOIN history h USING(user_id)
 WHERE h.month < a.cohort + make_interval(months => %(horizon)s)
 GROUP BY a.cohort,h.month
)
SELECT s.cohort,s.buyers,s.repeats,a.month,a.active
FROM sizes s JOIN activity a USING(cohort) ORDER BY s.cohort,a.month;
