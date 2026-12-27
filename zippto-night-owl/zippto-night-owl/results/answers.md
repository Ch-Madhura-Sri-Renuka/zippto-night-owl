# Answer table

## Q01. Delivered orders after cleaning, all 16 weeks

| delivered_orders |
|---|
| 316981 |

```sql
SELECT count(*) AS delivered_orders FROM orders;
```

## Q02. Net GMV by city since launch, ranked

| rank | city | net_gmv |
|---|---|---|
| 1 | Bengaluru | 32123771.74 |
| 2 | Mumbai | 29164027.49 |
| 3 | Gurugram | 17017372.66 |
| 4 | Hyderabad | 16815852.52 |

```sql
SELECT rank() OVER (ORDER BY sum(gmv - refunded) DESC) AS rank, city,
       round(sum(gmv - refunded), 2) AS net_gmv
FROM orders WHERE since_launch GROUP BY city ORDER BY rank;
```

## Q03. Night share of orders since launch

| night_share_pct |
|---|
| 16.89 |

```sql
SELECT round(100.0 * count(*) FILTER (WHERE daypart = 'night') / count(*), 2) AS night_share_pct
FROM orders WHERE since_launch;
```

## Q04. Average order value since launch

| daypart | aov_inr |
|---|---|
| night | 475.08 |
| day | 575.3 |

```sql
SELECT daypart, round(avg(gmv), 2) AS aov_inr FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q05. On-time % since launch

| daypart | on_time_pct |
|---|---|
| night | 80.31 |
| day | 66.58 |

```sql
SELECT daypart, round(100.0 * avg(on_time), 2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q06. Contribution margin per order since launch

| daypart | cm_per_order_inr |
|---|---|
| night | -21.52 |
| day | 97.17 |

```sql
WITH o AS (
  SELECT daypart, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm_before_store
  FROM orders WHERE since_launch GROUP BY 1),
s AS (SELECT 'night' AS daypart, sum(store_cost) AS store_cost FROM store_nights)
SELECT daypart, round((cm_before_store - coalesce(store_cost, 0)) / n, 2) AS cm_per_order_inr
FROM o LEFT JOIN s USING (daypart) ORDER BY daypart DESC;
```

## Q07. Night contribution margin per order by city (most negative first)

| city | night_cm_per_order_inr |
|---|---|
| Hyderabad | -52.14 |
| Gurugram | -50.65 |
| Mumbai | -9.41 |
| Bengaluru | -1.77 |

```sql
WITH o AS (
  SELECT city, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS cm_before_store
  FROM orders WHERE since_launch AND daypart = 'night' GROUP BY 1),
s AS (SELECT city, sum(store_cost) AS store_cost FROM store_nights GROUP BY 1)
SELECT city, round((cm_before_store - store_cost) / n, 2) AS night_cm_per_order_inr
FROM o JOIN s USING (city) ORDER BY 2;
```

## Q08. Night repeat rate

| night_customers | repeaters | repeat_rate_pct |
|---|---|---|
| 8968 | 7687 | 85.72 |

```sql
WITH c AS (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND daypart = 'night' GROUP BY 1)
SELECT count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS repeaters,
       round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct
FROM c;
```

## Q09. Refunded GMV as % of GMV since launch (refunds follow the parent order's daypart)

| daypart | refund_rate_pct |
|---|---|
| night | 2.72 |
| day | 1.81 |

```sql
SELECT daypart, round(100.0 * sum(refunded) / sum(gmv), 2) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10. Duplicate rows removed (deduplication runs before the test-order filter)

| duplicate_rows_removed |
|---|
| 3702 |

```sql
SELECT (SELECT count(*) FROM typed) - (SELECT count(*) FROM deduped) AS duplicate_rows_removed;
```

## Q11. Raw rows stamped in UTC

| utc_rows |
|---|
| 102224 |

```sql
SELECT count(*) AS utc_rows FROM raw_orders WHERE ends_with(created_at, 'Z');
```

## Q12. Night orders per ASSIGNED user since launch (users with zero orders count in the denominator)

| experiment_group | users | night_orders | night_orders_per_user | lift_pct |
|---|---|---|---|---|
| control | 20902 | 13589 | 0.6501 | 0.0 |
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |

```sql
WITH u AS (SELECT experiment_group, count(*) AS users FROM experiment GROUP BY 1),
o AS (SELECT experiment_group, count(*) AS night_orders FROM orders
      WHERE since_launch AND daypart = 'night' GROUP BY 1),
r AS (SELECT experiment_group, users, night_orders, night_orders * 1.0 / users AS per_user
      FROM u JOIN o USING (experiment_group))
SELECT experiment_group, users, night_orders, round(per_user, 4) AS night_orders_per_user,
       round(100 * (per_user / (SELECT per_user FROM r WHERE experiment_group = 'control') - 1), 2) AS lift_pct
FROM r ORDER BY experiment_group;
```
