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
