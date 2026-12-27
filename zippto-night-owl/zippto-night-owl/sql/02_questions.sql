-- name: q01
-- Delivered orders after cleaning, all 16 weeks
SELECT count(*) AS delivered_orders FROM orders;

-- name: q02
-- Net GMV by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(gmv - refunded) DESC) AS rank, city,
       round(sum(gmv - refunded), 2) AS net_gmv
FROM orders WHERE since_launch GROUP BY city ORDER BY rank;

-- name: q03
-- Night share of orders since launch
SELECT round(100.0 * count(*) FILTER (WHERE daypart = 'night') / count(*), 2) AS night_share_pct
FROM orders WHERE since_launch;

-- name: q04
-- Average order value since launch
SELECT daypart, round(avg(gmv), 2) AS aov_inr FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- name: q05
-- On-time % since launch
SELECT daypart, round(100.0 * avg(on_time), 2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- name: q06
-- Contribution margin per order since launch
WITH o AS (
  SELECT daypart, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm_before_store
  FROM orders WHERE since_launch GROUP BY 1),
s AS (SELECT 'night' AS daypart, sum(store_cost) AS store_cost FROM store_nights)
SELECT daypart, round((cm_before_store - coalesce(store_cost, 0)) / n, 2) AS cm_per_order_inr
FROM o LEFT JOIN s USING (daypart) ORDER BY daypart DESC;

-- name: q07
-- Night contribution margin per order by city (most negative first)
WITH o AS (
  SELECT city, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm_before_store
  FROM orders WHERE since_launch AND daypart = 'night' GROUP BY 1),
s AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY 1)
SELECT city, round((cm_before_store - store_cost) / n, 2) AS night_cm_per_order_inr
FROM o JOIN s USING (city) ORDER BY 2;

-- name: q08
-- Night repeat rate
WITH c AS (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND daypart = 'night' GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeaters,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct
FROM c;

-- name: q09
-- Refunded GMV as % of GMV since launch (refunds follow the parent order's daypart)
SELECT daypart, round(100.0 * sum(refunded) / sum(gmv), 2) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;

-- name: q10
-- Duplicate rows removed (deduplication runs before the test-order filter)
SELECT (SELECT count(*) FROM typed) - (SELECT count(*) FROM deduped) AS duplicate_rows_removed;

-- name: q11
-- Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw_orders WHERE ends_with(created_at, 'Z');

-- name: q12
-- Night orders per ASSIGNED user since launch (users with zero orders count in the denominator)
WITH u AS (SELECT experiment_group, count(*) AS users FROM experiment GROUP BY 1),
o AS (SELECT experiment_group, count(*) AS night_orders FROM orders
      WHERE since_launch AND daypart = 'night' GROUP BY 1),
r AS (SELECT experiment_group, users, night_orders, night_orders * 1.0 / users AS per_user
      FROM u JOIN o USING (experiment_group))
SELECT experiment_group, users, night_orders, round(per_user, 4) AS night_orders_per_user,
       round(100 * (per_user / (SELECT per_user FROM r WHERE experiment_group = 'control') - 1), 2) AS lift_pct
FROM r ORDER BY experiment_group;
