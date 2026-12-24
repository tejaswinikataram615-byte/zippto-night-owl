CREATE TABLE typed AS SELECT order_id, customer_id, store_id, rider_id, lower(trim(city)) AS city_key,
 source_system, status, CAST(gmv AS REAL) gmv, CAST(discount AS REAL) discount, CAST(delivery_fee AS REAL) delivery_fee,
 CAST(promised_minutes AS INT) promised, CAST(NULLIF(delivered_minutes,'') AS INT) delivered, upper(is_test)='TRUE' AS is_test,
 CASE WHEN source_system='legacy_pos' THEN datetime(replace(replace(created_at,'T',' '),'Z',''),'+330 minutes')
 ELSE substr(created_at,7,4)||'-'||substr(created_at,4,2)||'-'||substr(created_at,1,2)||' '||substr(created_at,12,5)||':00' END AS ts
FROM orders_raw;
CREATE TABLE city_map(city_key TEXT, city TEXT);
INSERT INTO city_map VALUES ('bengaluru','Bengaluru'),('bangalore','Bengaluru'),('blr','Bengaluru'),('mumbai','Mumbai'),('bombay','Mumbai'),
('gurugram','Gurugram'),('gurgaon','Gurugram'),('hyderabad','Hyderabad'),('hyd','Hyderabad');
CREATE TABLE dedup AS SELECT * FROM (SELECT t.*, m.city, row_number() OVER (PARTITION BY order_id ORDER BY source_system='app' DESC, ts) rn
 FROM typed t LEFT JOIN city_map m USING(city_key)) WHERE rn=1;
CREATE TABLE orders_clean AS SELECT order_id, customer_id, store_id, city, ts, CAST(substr(ts,12,2) AS INT) AS hour,
 CAST(substr(ts,12,2) AS INT)<4 AS is_night, ts>='2026-09-28 00:00:00' AS since,
 CAST((julianday(date(ts))-julianday('2026-08-03'))/7 AS INT)+1 AS week,
 gmv, discount, delivery_fee, delivered<=promised AS on_time
FROM dedup WHERE is_test=0 AND status='DELIVERED';
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') order_id, -gmv AS refund FROM dedup WHERE status='REFUNDED' AND is_test=0;
CREATE UNIQUE INDEX i1 ON orders_clean(order_id); CREATE UNIQUE INDEX i2 ON refunds(order_id);
CREATE TABLE econ AS SELECT o.*, coalesce(r.refund,0) refund,
 p.margin*(gmv-discount)+delivery_fee - c.rider - p.packaging AS contrib
FROM orders_clean o CROSS JOIN params p JOIN rider_cost c ON c.hour=o.hour LEFT JOIN refunds r USING(order_id);
CREATE TABLE grid AS WITH RECURSIVE d(n) AS (SELECT '2026-09-28' UNION ALL SELECT date(n,'+1 day') FROM d
 WHERE n<(SELECT max(date(ts)) FROM orders_clean))
 SELECT s.store_id, s.city, d.n AS night, p.store_cost AS cost FROM stores s, d, params p WHERE upper(s.night_enabled)='TRUE';
-- Q1
SELECT count(*) AS delivered_orders FROM orders_clean;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM econ WHERE since GROUP BY city ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg(is_night),4) AS night_share_pct FROM orders_clean WHERE since;
-- Q4
SELECT iif(is_night,'night','day') AS period, round(avg(gmv),2) AS aov FROM orders_clean WHERE since GROUP BY is_night ORDER BY is_night DESC;
-- Q5
SELECT iif(is_night,'night','day') AS period, round(100.0*avg(on_time),4) AS on_time_pct FROM orders_clean WHERE since GROUP BY is_night ORDER BY is_night DESC;
-- Q6
SELECT iif(is_night,'night','day') AS period, round((sum(contrib)-iif(is_night,(SELECT sum(cost) FROM grid),0))/count(*),4) AS cm_per_order FROM econ WHERE since GROUP BY is_night ORDER BY is_night DESC;
-- Q7
SELECT e.city, round((sum(contrib)-(SELECT sum(cost) FROM grid g WHERE g.city=e.city))/count(*),4) AS cm_per_night_order FROM econ e WHERE since AND is_night GROUP BY e.city ORDER BY 2;
-- Q8
SELECT round(100.0*avg(n>=2),4) AS night_repeat_pct FROM (SELECT count(*) n FROM orders_clean WHERE since AND is_night GROUP BY customer_id);
-- Q9
SELECT iif(is_night,'night','day') AS period, round(100.0*sum(refund)/sum(gmv),4) AS refund_rate_pct FROM econ WHERE since GROUP BY is_night ORDER BY is_night DESC;
-- Q10
SELECT count(*)-count(DISTINCT order_id) AS duplicate_rows_removed FROM orders_raw;
-- Q11
SELECT count(*) AS utc_rows FROM orders_raw WHERE source_system='legacy_pos';
-- Q12
SELECT experiment_group, count(*) AS users, sum(coalesce(n,0)) AS night_orders, round(1.0*sum(coalesce(n,0))/count(*),6) AS per_user
FROM experiment a LEFT JOIN (SELECT customer_id, count(*) n FROM orders_clean WHERE since AND is_night GROUP BY 1) x USING(customer_id)
GROUP BY experiment_group ORDER BY experiment_group DESC;
