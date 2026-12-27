-- Cleaning. Run by run_analysis.py from the repo root (raw CSVs in data/).
CREATE TABLE raw_orders AS SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true);
CREATE TABLE stores      AS SELECT * FROM read_csv('data/stores.csv', header=true);
CREATE TABLE experiment  AS SELECT * FROM read_csv('data/experiment_assignment.csv', header=true);
CREATE TABLE rider_cost  AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv', header=true);
CREATE TABLE params      AS SELECT * FROM read_json('data/cost_sheet.json');

-- Step 1: one timezone (rows ending in Z are UTC: +5h30 to IST) and one spelling per city.
CREATE TABLE typed AS
SELECT order_id,
       regexp_replace(order_id, '-R$', '') AS parent_order_id,
       customer_id, store_id, rider_id,
       CASE lower(trim(city))
            WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
            WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
            WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
       CASE WHEN ends_with(created_at, 'Z')
            THEN CAST(replace(rtrim(created_at, 'Z'), 'T', ' ') AS TIMESTAMP) + INTERVAL 330 MINUTE
            ELSE CAST(created_at AS TIMESTAMP) END AS created_ist,
       status,
       CAST(gmv AS DOUBLE) AS gmv, CAST(discount AS DOUBLE) AS discount,
       CAST(delivery_fee AS DOUBLE) AS delivery_fee, promo_code,
       CAST(promised_minutes AS INTEGER) AS promised_minutes,
       TRY_CAST(delivered_minutes AS DOUBLE) AS delivered_minutes,
       lower(is_test) = 'true' AS is_test
FROM raw_orders;

-- Step 2: the same order arrives from both `app` and `legacy_pos`; keep one row per (order_id, status).
CREATE TABLE deduped AS
SELECT * FROM typed
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY created_ist) = 1;

-- Step 3: drop test orders.
CREATE TABLE clean AS SELECT * FROM deduped WHERE NOT is_test;

-- Step 4: one row per delivered order, with its refunds and costs.
CREATE TABLE refunds AS
SELECT parent_order_id, -sum(gmv) AS refunded FROM clean WHERE status = 'REFUNDED' GROUP BY 1;

CREATE TABLE orders AS
SELECT c.order_id, c.customer_id, c.store_id, c.city, c.created_ist,
       CAST(c.created_ist AS DATE) AS order_date,
       c.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
       CASE WHEN hour(c.created_ist) < 4 THEN 'night' ELSE 'day' END AS daypart,
       e.experiment_group,
       c.gmv, c.discount, c.delivery_fee, coalesce(r.refunded, 0) AS refunded,
       CAST(c.delivered_minutes <= c.promised_minutes AS INTEGER) AS on_time,
       p.gross_margin_on_goods * (c.gmv - c.discount) + c.delivery_fee AS net_revenue,
       rc.rider_cost_per_order AS rider_cost,
       p.packaging_cost_per_order AS packaging_cost
FROM clean c
CROSS JOIN params p
JOIN rider_cost rc ON rc.hour = hour(c.created_ist)
LEFT JOIN refunds r ON r.parent_order_id = c.order_id
LEFT JOIN experiment e ON e.customer_id = c.customer_id
WHERE c.status = 'DELIVERED';

-- Night store cost: every night-enabled store, every night since launch, orders or not.
CREATE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(d.day AS DATE) AS night_date,
       p.night_store_cost_per_store_per_night_inr AS store_cost
FROM stores s
CROSS JOIN params p
CROSS JOIN (SELECT unnest(generate_series(DATE '2026-09-28',
             (SELECT max(order_date) FROM orders WHERE daypart = 'night'), INTERVAL 1 DAY)) AS day) d
WHERE s.night_enabled;
