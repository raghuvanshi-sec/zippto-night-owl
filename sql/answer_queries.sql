-- Zippto Night Owl: reproducible PostgreSQL analysis
-- Run after extracting data/raw/zippto_night_owl_v1.1.zip into data/raw/.
-- Import tables with psql \copy commands (adjust absolute paths as needed).

DROP TABLE IF EXISTS orders_raw, customers, stores, riders, experiment_assignment, cost_rider_by_hour CASCADE;
CREATE TABLE orders_raw (
 order_id text, customer_id text, store_id text, rider_id text, city text,
 created_at text, source_system text, status text, gmv numeric, discount numeric,
 delivery_fee numeric, promo_code text, promised_minutes integer,
 delivered_minutes numeric, is_test boolean
);
CREATE TABLE customers (customer_id text, city text, signup_date date);
CREATE TABLE stores (store_id text, city text, night_enabled boolean);
CREATE TABLE riders (rider_id text, city text);
CREATE TABLE experiment_assignment (customer_id text, experiment_group text, assigned_at date);
CREATE TABLE cost_rider_by_hour (hour integer, rider_cost_per_order numeric);

-- Example imports from repository root:
-- \copy orders_raw FROM 'data/raw/orders.csv' CSV HEADER
-- \copy customers FROM 'data/raw/customers.csv' CSV HEADER
-- \copy stores FROM 'data/raw/stores.csv' CSV HEADER
-- \copy riders FROM 'data/raw/riders.csv' CSV HEADER
-- \copy experiment_assignment FROM 'data/raw/experiment_assignment.csv' CSV HEADER
-- \copy cost_rider_by_hour FROM 'data/raw/cost_rider_by_hour.csv' CSV HEADER

CREATE OR REPLACE VIEW orders_dedup AS
WITH ranked AS (
 SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY
   CASE WHEN source_system='app' THEN 0 ELSE 1 END, created_at) AS rn
 FROM orders_raw
)
SELECT order_id, customer_id, store_id, rider_id,
 CASE
  WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
  WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
  WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
  WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad'
 END AS city,
 CASE WHEN source_system='legacy_pos'
      THEN (created_at::timestamptz AT TIME ZONE 'Asia/Kolkata')
      ELSE created_at::timestamp END AS created_at_ist,
 source_system, status, gmv, discount, delivery_fee, promo_code,
 promised_minutes, delivered_minutes, is_test
FROM ranked WHERE rn=1;

CREATE OR REPLACE VIEW refunds_by_order AS
SELECT regexp_replace(order_id, '-R$', '') AS base_order_id,
       sum(abs(gmv)) AS refund_gmv
FROM orders_dedup
WHERE status='REFUNDED' AND NOT is_test
GROUP BY 1;

CREATE OR REPLACE VIEW delivered_clean AS
SELECT o.*, coalesce(r.refund_gmv,0) AS refund_gmv,
       o.gmv-coalesce(r.refund_gmv,0) AS net_gmv,
       extract(hour FROM o.created_at_ist)::int AS order_hour,
       (extract(hour FROM o.created_at_ist)::int BETWEEN 0 AND 3) AS is_night
FROM orders_dedup o
LEFT JOIN refunds_by_order r ON r.base_order_id=o.order_id
WHERE o.status='DELIVERED' AND NOT o.is_test;

-- Full 16-week cleaned delivered orders: 316,981
-- Q1
SELECT count(*) AS cleaned_delivered_orders FROM delivered_clean;

-- Q2: net GMV by city since launch, ranked
SELECT city, sum(net_gmv) AS net_gmv_inr
FROM delivered_clean
WHERE created_at_ist >= timestamp '2026-09-28 00:00:00'
GROUP BY city ORDER BY net_gmv_inr DESC;

-- Q3: night share since launch
SELECT 100.0*count(*) FILTER (WHERE is_night)/count(*) AS night_order_share_pct
FROM delivered_clean WHERE created_at_ist >= timestamp '2026-09-28 00:00:00';

-- Q4: AOV (GMV) night vs day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       avg(gmv) AS aov_inr
FROM delivered_clean WHERE created_at_ist >= timestamp '2026-09-28 00:00:00'
GROUP BY is_night ORDER BY is_night DESC;

-- Q5: on-time delivery percentage
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       100.0*avg((delivered_minutes <= promised_minutes)::int) AS on_time_pct
FROM delivered_clean WHERE created_at_ist >= timestamp '2026-09-28 00:00:00'
GROUP BY is_night ORDER BY is_night DESC;

-- Costed analytical view. Includes every enabled store-night in the fixed-cost pool.
CREATE OR REPLACE VIEW night_store_costs AS
WITH date_bounds AS (
 SELECT date '2026-09-28' AS first_night,
        max(created_at_ist::date) AS last_night FROM delivered_clean
), calendar AS (
 SELECT generate_series(first_night,last_night,interval '1 day')::date AS night_date
 FROM date_bounds
), store_nights AS (
 SELECT s.store_id, s.city, c.night_date, 2300.0 AS store_cost
 FROM stores s CROSS JOIN calendar c WHERE s.night_enabled
), order_counts AS (
 SELECT store_id, city, created_at_ist::date AS night_date, count(*) AS n
 FROM delivered_clean WHERE is_night AND created_at_ist >= timestamp '2026-09-28 00:00:00'
 GROUP BY 1,2,3
)
SELECT sn.store_id, sn.city, sn.night_date, coalesce(oc.n,0) AS night_orders,
       sn.store_cost,
       CASE WHEN coalesce(oc.n,0)>0 THEN sn.store_cost/oc.n ELSE 0 END AS active_store_cost_per_order
FROM store_nights sn LEFT JOIN order_counts oc
 ON oc.store_id=sn.store_id AND oc.night_date=sn.night_date;

CREATE OR REPLACE VIEW city_zero_night_cost AS
SELECT city, sum(store_cost) AS zero_order_store_night_cost
FROM night_store_costs WHERE night_orders=0 GROUP BY city;

CREATE OR REPLACE VIEW delivered_costed AS
WITH store_alloc AS (
 SELECT store_id, night_date, active_store_cost_per_order
 FROM night_store_costs
), city_night_orders AS (
 SELECT city, count(*) AS city_night_orders
 FROM delivered_clean WHERE is_night AND created_at_ist >= timestamp '2026-09-28 00:00:00'
 GROUP BY city
), city_zero_alloc AS (
 SELECT z.city, z.zero_order_store_night_cost/nullif(n.city_night_orders,0) AS zero_cost_per_order
 FROM city_zero_night_cost z JOIN city_night_orders n USING(city)
)
SELECT d.*,
       coalesce(rc.rider_cost_per_order,0) AS rider_cost,
       7.0 AS packaging_cost,
       CASE WHEN d.is_night THEN coalesce(sa.active_store_cost_per_order,0)+coalesce(cz.zero_cost_per_order,0) ELSE 0 END AS night_store_cost,
       0.22*(d.gmv-d.discount)+d.delivery_fee AS net_revenue,
       (0.22*(d.gmv-d.discount)+d.delivery_fee)
        -coalesce(rc.rider_cost_per_order,0)-7.0
        -CASE WHEN d.is_night THEN coalesce(sa.active_store_cost_per_order,0)+coalesce(cz.zero_cost_per_order,0) ELSE 0 END AS contribution_margin
FROM delivered_clean d
LEFT JOIN cost_rider_by_hour rc ON rc.hour=d.order_hour
LEFT JOIN store_alloc sa ON sa.store_id=d.store_id AND sa.night_date=d.created_at_ist::date
LEFT JOIN city_zero_alloc cz ON cz.city=d.city;

-- Q6: contribution margin per order, with night store cost pool including zero-order store-nights
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       avg(contribution_margin) AS contribution_margin_per_order_inr,
       sum(contribution_margin) AS total_contribution_inr,
       count(*) AS orders
FROM delivered_costed WHERE created_at_ist >= timestamp '2026-09-28 00:00:00'
GROUP BY is_night ORDER BY is_night DESC;

-- Q7: city with worst night contribution margin per order
SELECT city, avg(contribution_margin) AS night_cm_per_order_inr
FROM delivered_costed
WHERE is_night AND created_at_ist >= timestamp '2026-09-28 00:00:00'
GROUP BY city ORDER BY night_cm_per_order_inr ASC;

-- Q8: night repeat rate among customers with >=1 night order
WITH customer_nights AS (
 SELECT customer_id, count(*) AS night_orders
 FROM delivered_costed
 WHERE is_night AND created_at_ist >= timestamp '2026-09-28 00:00:00'
 GROUP BY customer_id
)
SELECT 100.0*count(*) FILTER (WHERE night_orders>=2)/count(*) AS night_repeat_rate_pct
FROM customer_nights;

-- Q9: refunded GMV / GMV, attributed to the original delivered order's time band
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
       100.0*sum(refund_gmv)/sum(gmv) AS refund_rate_pct
FROM delivered_costed WHERE created_at_ist >= timestamp '2026-09-28 00:00:00'
GROUP BY is_night ORDER BY is_night DESC;

-- Q10: duplicate order rows removed
SELECT count(*)-count(DISTINCT order_id) AS duplicate_rows_removed FROM orders_raw;

-- Q11: raw rows with UTC timestamps (legacy_pos)
SELECT count(*) AS raw_utc_rows FROM orders_raw WHERE source_system='legacy_pos';

-- Q12: night orders per assigned user and lift
WITH night_orders AS (
 SELECT customer_id, count(*) AS night_orders
 FROM delivered_costed
 WHERE is_night AND created_at_ist >= timestamp '2026-09-28 00:00:00'
 GROUP BY customer_id
), group_rates AS (
 SELECT a.experiment_group, count(*) AS assigned_users,
        sum(coalesce(n.night_orders,0)) AS night_orders,
        sum(coalesce(n.night_orders,0))::numeric/count(*) AS night_orders_per_assigned_user
 FROM experiment_assignment a LEFT JOIN night_orders n USING(customer_id)
 GROUP BY a.experiment_group
)
SELECT
 max(night_orders_per_assigned_user) FILTER (WHERE experiment_group='free_delivery') AS free_delivery_orders_per_user,
 max(night_orders_per_assigned_user) FILTER (WHERE experiment_group='control') AS control_orders_per_user,
 100.0*(max(night_orders_per_assigned_user) FILTER (WHERE experiment_group='free_delivery') /
        max(night_orders_per_assigned_user) FILTER (WHERE experiment_group='control') - 1) AS lift_pct
FROM group_rates;
