-- name: weekly_lift
-- Night orders per assigned user by week and experiment group
WITH u AS (SELECT experiment_group, count(*) AS users FROM experiment GROUP BY 1),
w AS (SELECT CAST(floor(date_diff('day', DATE '2026-09-28', order_date) / 7) + 1 AS INTEGER) AS week,
             experiment_group, count(*) AS orders
      FROM orders WHERE since_launch AND daypart = 'night' GROUP BY ALL),
p AS (SELECT week, experiment_group, orders * 1.0 / users AS per_user FROM w JOIN u USING (experiment_group))
SELECT f.week, f.per_user AS free_delivery, c.per_user AS control,
       100 * (f.per_user / c.per_user - 1) AS lift_pct
FROM p f JOIN p c ON f.week = c.week AND f.experiment_group = 'free_delivery' AND c.experiment_group = 'control'
ORDER BY 1;

-- name: retention
-- Customers whose first night order was in weeks 1-2: share still ordering at night in weeks 5-8
WITH f AS (SELECT customer_id, experiment_group, min(order_date) AS first_night
           FROM orders WHERE since_launch AND daypart = 'night' GROUP BY ALL)
SELECT experiment_group, count(*) AS early_adopters,
       100 * avg(CAST(EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = f.customer_id
           AND o.daypart = 'night' AND o.order_date >= DATE '2026-10-26') AS INTEGER)) AS active_weeks_5_8_pct
FROM f WHERE first_night < DATE '2026-10-12' GROUP BY 1 ORDER BY 1;

-- name: city_scenarios
-- 8-week night P&L by city if EVERY customer got one arm's experience (scales that arm to all assigned users)
WITH s AS (SELECT city, sum(store_cost) AS store_cost, count(*) AS store_nights FROM store_nights GROUP BY 1),
o AS (SELECT city, experiment_group, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm
      FROM orders WHERE since_launch AND daypart = 'night' GROUP BY ALL),
u AS (SELECT c.city, e.experiment_group, count(*) AS users
      FROM experiment e JOIN read_csv('data/customers.csv') c USING (customer_id) GROUP BY ALL),
t AS (SELECT city, sum(users) AS all_users FROM u GROUP BY 1)
SELECT experiment_group AS scenario, city,
       cm / n AS cm_before_store_per_order,
       n * 1.0 / users * all_users / store_nights AS orders_per_store_night,
       store_cost / (cm / n) / store_nights AS breakeven_orders_per_store_night,
       cm / users * all_users - store_cost AS night_pl_inr
FROM o JOIN u USING (city, experiment_group) JOIN t USING (city) JOIN s USING (city)
ORDER BY 1, 2;
