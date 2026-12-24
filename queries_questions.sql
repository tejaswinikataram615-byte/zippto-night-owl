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
