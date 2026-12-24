## 7. Unit economics engine (M2)

### 7.1 Margin build-up (per order, from `cost_sheet.json` and `cost_rider_by_hour.csv`)

| Step | Formula | Source |
|---|---|---|
| GMV | order `gmv` | orders |
| Net revenue after discounts | 0.22 x (GMV - discount) + delivery fee | cost sheet note |
| Rider cost | rate for the order's IST hour | rider cost by hour |
| Packaging | Rs 7 per order | cost sheet |
| Night store cost | Rs 2,300 per night-enabled store per night since launch, spread over that store-night's orders | cost sheet |
| **Contribution margin** | net revenue - rider - packaging - night store cost | derived |

### 7.2 Store-night grid and idle cost

The cost sheet charges every night-enabled store for every night since launch, including nights with no orders. So the engine builds a grid of (night-enabled store x calendar night) and treats it as the cost pool:

- **Order level:** each store-night's cost is spread across that store-night's night orders.
- **Idle cost:** the cost of store-nights with zero orders has no order to carry it. It is kept as a separate line by city and date, so aggregates still include it and nothing is silently dropped.
- **Aggregate rule:** night contribution margin per order = (sum of order contribution before store cost - total of all store-night costs in scope) divided by night orders. This is exactly the quantity Q6 and Q7 ask for.

### 7.3 Hour bands (used in M2 and the dashboard)

The rider cost file defines natural bands: Night 00 to 03 (Rs 58), Early and late shoulder 04 to 05 and 22 to 23 (Rs 42), Day 06 to 21 (Rs 34). M2 reports margin by these bands and by city, plus the night versus day split that the questions use.

### 7.4 Sensitivity table (to answer "could the margin result be wrong?")

M2 reports the headline margin together with variants for the open decisions D1 (refund treatment), D2 (last night in the grid) and D3 (night orders at non-night stores). If the conclusion (positive or negative) does not change across variants, that is stated; if it does, that is stated too.

### 7.5 SQL

```sql
CREATE OR REPLACE TABLE store_night_grid AS
SELECT s.store_id, s.city, CAST(g.d AS DATE) AS night_date,
       (SELECT night_store_cost FROM cost_params) AS store_night_cost
FROM stores s CROSS JOIN generate_series(DATE '2026-09-28',
     (SELECT max(order_date) FROM orders_clean), INTERVAL 1 DAY) AS g(d)
WHERE s.night_enabled;

CREATE OR REPLACE TABLE order_economics AS
SELECT o.*, p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
       rc.rider_cost_per_order AS rider_cost, p.packaging_cost_per_order AS packaging_cost
FROM orders_clean o CROSS JOIN cost_params p
JOIN cost_rider_by_hour rc ON rc.hour = o.hour_ist;
```

## 8. Business questions and SQL (M3)

All queries run on `orders_clean`, `refunds_clean`, `order_economics`, `store_night_grid` and `experiment_assignment`, with the official definitions of night and since launch. Each result is written to `answer_table` with its query text. The final queries (with extra columns) are in `outputs/m3/queries.sql`.

| Q | Metric | Note |
|---|---|---|
| 1 | Delivered orders after cleaning, all 16 weeks | Count of `orders_clean` |
| 2 | Net GMV by city since launch, ranked | Delivered GMV minus linked refunds |
| 3 | Night share of orders since launch | Over delivered orders |
| 4 | AOV night and day | Mean GMV of delivered orders |
| 5 | On-time % night and day | Delivered minutes at most promised minutes |
| 6 | Contribution margin per order night and day | Includes idle store-night cost |
| 7 | City with the most negative night margin per order | Same build as Q6, by city |
| 8 | Night repeat rate | Customers with 2 or more night orders among those with at least one |
| 9 | Refund rate night and day | Refunded GMV divided by GMV; refund takes the night/day flag of its original order |
| 10 | Duplicate rows removed | From raw data (D5) |
| 11 | Raw rows stamped in UTC | From raw data |
| 12 | Night orders per assigned user by group, and lift | Denominator is all assigned users, including those with zero night orders |

```sql
-- Q1
SELECT count(*) AS q1_delivered_orders FROM orders_clean;
-- Q2
SELECT o.city, sum(o.gmv) - coalesce(sum(r.refund_gmv),0) AS net_gmv,
       rank() OVER (ORDER BY sum(o.gmv) - coalesce(sum(r.refund_gmv),0) DESC) AS rnk
FROM orders_clean o LEFT JOIN refunds_clean r USING (order_id)
WHERE o.is_since_launch GROUP BY o.city ORDER BY rnk;
-- Q3
SELECT 100.0 * avg(is_night::INT) AS night_share_pct FROM orders_clean WHERE is_since_launch;
-- Q4
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, avg(gmv) AS aov
FROM orders_clean WHERE is_since_launch GROUP BY is_night;
-- Q5
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, 100.0*avg(on_time::INT) AS on_time_pct
FROM orders_clean WHERE is_since_launch GROUP BY is_night;
-- Q6
WITH base AS (
  SELECT is_night, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS contrib_before_store
  FROM order_economics WHERE is_since_launch GROUP BY is_night)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, n,
  (contrib_before_store - CASE WHEN is_night THEN (SELECT sum(store_night_cost) FROM store_night_grid) ELSE 0 END) / n AS cm_per_order
FROM base;
-- Q7
WITH b AS (SELECT city, count(*) n, sum(net_revenue - rider_cost - packaging_cost) c
           FROM order_economics WHERE is_since_launch AND is_night GROUP BY city),
     s AS (SELECT city, sum(store_night_cost) sc FROM store_night_grid GROUP BY city)
SELECT b.city, (b.c - s.sc)/b.n AS cm_per_night_order FROM b JOIN s USING (city) ORDER BY 2 LIMIT 1;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders_clean WHERE is_night AND is_since_launch GROUP BY 1)
SELECT 100.0 * avg((n >= 2)::INT) AS night_repeat_pct FROM c;
-- Q9
SELECT CASE WHEN o.is_night THEN 'night' ELSE 'day' END AS period,
       100.0 * coalesce(sum(r.refund_gmv),0) / sum(o.gmv) AS refund_rate_pct
FROM orders_clean o LEFT JOIN refunds_clean r USING (order_id)
WHERE o.is_since_launch GROUP BY o.is_night;
-- Q10 and Q11 (on raw data, before cleaning)
SELECT count(*) - count(DISTINCT order_id) AS q10_duplicate_rows_removed FROM orders_raw;
SELECT count(*) AS q11_utc_rows FROM orders_typed WHERE ts_was_utc;
-- Q12
WITH n AS (SELECT customer_id, count(*) AS n FROM orders_clean WHERE is_night AND is_since_launch GROUP BY 1),
g AS (SELECT a.experiment_group, count(*) AS users, coalesce(sum(n.n),0) AS night_orders
      FROM experiment_assignment a LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT f.night_orders*1.0/f.users AS free_per_user, c.night_orders*1.0/c.users AS ctrl_per_user,
       100.0*((f.night_orders*1.0/f.users)/(c.night_orders*1.0/c.users) - 1) AS lift_pct
FROM g f, g c WHERE f.experiment_group='free_delivery' AND c.experiment_group='control';
```

## 9. Experiment analysis module (M4)

**Design question:** did free night delivery change night behaviour and margin, and could the result be wrong?

### 9.1 Steps

1. **Randomisation check.** Test the group split against 50/50. Compare the groups on pre-assignment traits: city, signup date, and behaviour in the pre-launch weeks (3 August to 27 September): order count and AOV. Report standardised differences and p-values; flag any imbalance.
2. **Compliance check.** Cross-tab group against the night delivery fee (observed values 0 and 25) and against the `NIGHT15` promo, to confirm who actually received free delivery and whether the promo is balanced across groups.
3. **Outcomes** (all on assigned users since launch):
   - Conversion: share with at least one night order
   - Frequency: night orders per assigned user (this is Q12)
   - AOV of night orders
   - Contribution margin per night order and per assigned user (free delivery waives the fee, so volume gains must be weighed against margin)
4. **Inference.** Two-proportion test with confidence interval for conversion. For frequency, AOV and margin, customer-level bootstrap confidence intervals (orders are clustered within customers). Report effect sizes and intervals, not only p-values. Apply a Holm correction across the four outcomes and show raw and adjusted values.
5. **Novelty check.** Effect by week since launch (weeks 9 to 16 of the study), with intervals, and a test of whether the effect shrinks over time.
6. **Placebo check.** Run the same comparison on the pre-launch period, where no group difference is expected, to validate the method.
7. **Limitations.** Note what could make the result wrong: imbalance, non-compliance, novelty, interference between customers, small effects relative to noise, multiple outcomes.

**Outputs:** `experiment_report.md`, a results JSON for the memo and dashboard, and charts.

## 10. Interactive dashboard design (M5)

**Stack:** Streamlit and Plotly over the prepared tables, using the same logic as M3.

| Element | Specification |
|---|---|
| KPIs | Orders, GMV, AOV, margin per order, repeat rate, on-time % |
| Filters | City (4), hour band (Night 00 to 03, Early 04 to 05, Day 06 to 21, Late 22 to 23), study week (1 to 16, launch is week 9), experiment group (free delivery, control, all), plus a since-launch toggle |
| Pages | Overview, Unit economics, Experiment, Drill-down, Data quality (plus Bonus and Ask the data, added in Section 17) |
| Drill-down | City, then store, then hour, then order list |
| Margin KPI | Default includes idle store-night cost, so totals match Q6 and Q7 |
| Repeat rate | Share of customers in the filtered slice with 2 or more orders; with night band and since-launch selected it equals Q8 |

**Reconciliation rule:** with the official definitions selected, every dashboard KPI must equal its M3 answer. A test enforces this.

## 11. CFO memo generation (M6) and AI judgment process (M7)

### 11.1 CFO memo (one page)

- **Inputs:** `answer_table`, the M2 margin tables and the M4 results JSON. No number is typed by hand.
- **Structure:** the decision; three pieces of evidence (the margin result with its sensitivity, the experiment result with its uncertainty, and the habit evidence from repeat and refund rates); the risks.
- **Generation:** a template fills figures from the results JSON; a check compares every number in the final text against the results.
- **Length check:** render the document and confirm it fits one page.
- **Decision rule:** the recommendation is written only after M2 and M4 are complete.

### 11.2 AI judgment and validation (M7)

- **AI log** (`docs/ai_log.csv`): date, task, what AI produced, how it was checked, outcome, and whether it was wrong.
- **Verification methods:** recompute each AI-written query independently; reconcile row counts; spot-check raw rows; compare against `questions.md` definitions; sanity-check statistics with a permutation test.
- **Guardrail:** AI never supplies a reported number; every figure comes from an executed query.
- **The "one place AI was wrong" entry** is taken from real errors caught during the build; see the log.

## 12. Module dependencies and testing strategy

### 12.1 Dependencies

```
config.yaml
    v
M1 cleaning --> orders_clean, refunds_clean, dq_log
    |--> M2 economics --> order_economics, store_night_grid
    |        |--> M3 answer table (Q6, Q7 need M2)
    |--> M3 answer table (all other questions)
    |--> M4 experiment (needs orders_clean, M2 margin, experiment_assignment)
M2 + M3 + M4 --> M5 dashboard --> reconciliation test vs M3
M2 + M3 + M4 --> M6 CFO memo (reads results JSON)
M7 AI log runs alongside every module
```

### 12.2 Tests

| Level | What is tested |
|---|---|
| Unit | Timestamp conversion at the edges (03:59:59 versus 04:00:00); city map completeness; dedupe keeps exactly one row per id; refund link strips `-R` correctly |
| Integration | Row reconciliation identity; no orphan customers, stores or riders; every refund matches one original |
| Calculation | Margin computed on a tiny hand-built fixture with known answers. Fixtures are used only in tests and never in reported results |
| Cross-engine | Each of the 12 answers recomputed independently and compared with the DuckDB result |
| Reconciliation | Dashboard KPIs equal M3 answers; memo numbers equal the results JSON |
| Statistical | Placebo test on pre-launch data; bootstrap intervals checked against analytic and permutation results |
| Regression | Frozen anchors of verified results detect accidental changes |

## 13. Mapping of PDD requirements to the SDD

| PDD item | SDD section |
|---|---|
| Objective: decide whether night orders make or lose money | 7, 9, 11.1 |
| Business requirement 1: clear decision for the CFO | 11.1 |
| Business requirement 2: night versus day, by city and hour band | 7.3, 8, 10 |
| Business requirement 3: all real costs, including empty store-nights | 7.1, 7.2 |
| Business requirement 4: test free delivery | 9 |
| Business requirement 5: test the habit claim through repeat behaviour | 8 (Q8, Q9), 9, 11.1 |
| Business requirement 6: reproducible figures | 1, 2, 3, 12 |
| Business requirement 7: interactive view | 10 |
| M1 data quality | 4, 5.2, 6 |
| M2 unit economics | 7 |
| M3 the 12 questions | 8 |
| M4 experiment readout | 9 |
| M5 dashboard | 10 |
| M6 CFO memo | 11.1 |
| M7 AI judgment | 11.2 |
| Bonus: night users' daytime orders, 4-week forecast, ask-the-data chat | 14.B and 17.2 |
| PDD risks | 4 (ordering rule), 6, 7.2, 9, 10, 11.2 |
| PDD walkthrough: cleaning decision, margin method, experiment uncertainty | 6.1, 7.4, 9.1 |
| PDD scoring weights and expected outputs | 17.1 |
| PDD open items | 14 and 16 |

## 14. Open decisions and bonus scope

### 14.A Open decisions (not settled by the files)

| ID | Decision | Default in this design |
|---|---|---|
| D1 | Do refunds reduce net revenue in the margin calculation? | Margin on delivered orders per the cost sheet note; refund effect shown as a sensitivity variant |
| D2 | Last calendar night in the store-night grid | The last IST date present in `orders_clean` |
| D3 | Night-hour orders at stores with `night_enabled` FALSE | Count as night orders; no store-night cost; shown as a variant |
| D4 | Night-hour orders before launch | Keep in Q1; excluded from since-launch answers by definition |
| D5 | Q10 counting convention | Report every duplicate row removed, and state the split |
| D6 | The 04:00 boundary | Hours 0 to 3 are night; 04:00:00 is day |
| D7 | Role of `orders_working.xlsx` and the identical second cost file | Not used |
| D8 | Which timestamp sets the rider cost hour | IST hour of order creation |
| D9 | README titles the track "Data Analyst (Build)"; the author described it as Gen AI | Keep M7 as written in the problem statement |
| D10 | Allowed tools, submission format and deadline | Proposed stack in Section 3; **pending organiser confirmation** |

### 14.B Bonus

- **Night users' daytime ordering:** compare day-order frequency of customers with night orders against others, with the randomised comparison as the causal view.
- **4-week night demand forecast:** a simple, validated model on daily night orders by city, with rolling-origin validation and intervals.
- **Ask-the-data chat:** natural-language questions routed to whitelisted SQL, with the executed query shown.

## 15. Next step (superseded by Section 17)

At design time the next step was review and approval of the defaults in Section 14. That has happened; see Section 16 for the decisions and Section 17 for the build.

## 16. Decision log (confirmed 21 December 2026) and M1 corrections

### 16.1 Decisions

| ID | Status | Decision |
|---|---|---|
| D1 | Confirmed | Margin on delivered orders per the cost sheet note. The alternative refund treatment is kept as a sensitivity check in M2 |
| D2 | Confirmed, validated in M1 | Last night in the grid is the last IST date in `orders_clean`. The rows after 22 November are all refund rows (see 16.2) |
| D3 | Confirmed | Count night-hour orders at non-night stores as night orders, no store-night cost. Check in M1 found no such delivered orders (see 16.2) |
| D4 | Confirmed | Night-hour rows before launch stay out of since-launch answers. Check in M1 found no such delivered orders (see 16.2) |
| D5 | Confirmed | Q10 reports every duplicate row removed, with the split stated |
| D6 | Confirmed | Hours 0 to 3 are night; 04:00:00 is day |
| D7 | Confirmed | `orders_working.xlsx` and `cost_rider_by_hour_1.csv` stay unused |
| D8 | Confirmed | Rider cost hour is the IST hour of order creation |
| D9 | Confirmed | Keep M7 as written in the problem statement |
| D10 | **Pending confirmation** | Allowed tools, submission format and deadline are not assumed. The Section 3 stack is a proposal only |

### 16.2 Corrections to Section 0.1 found during M1

- The 1,473 raw "pre-launch night" rows and the 1,267 raw "night at non-night store" rows are **all refund rows**. A refund row is timestamped exactly 360 minutes after its original order, so it can land in hours 0 to 3 even when the original did not. Zero delivered orders are in either group.
- Refund rows therefore take their night/day and since-launch flags from the **original** order, never from their own timestamp.
- The 36 rows on or after 23 November 2026 are all refund rows for orders placed late on 22 November. No order is placed after 22 November.
- Duplicate pairs: 1,547 are cross-system (UTC row versus app row) and agree within 59 seconds once UTC is converted, because the app records to the minute. 2,155 are same-system copies with identical timestamps.
- All night orders carry a 15-minute promise and all day orders a 10-minute promise; M3 Q5 compares on-time % against these different promises.

## 17. Build record (written 24 December 2026)

The original Section 17 text was not supplied. This section is written from the references to it elsewhere in this document and from the build. It is not a recovery of the original.

### 17.1 Expected outputs and scoring weights
Outputs: M1 data quality log, M2 margin tables, M3 answers and `outputs/m3/queries.sql`, M4 experiment report, M5 dashboard, M6 CFO memo, M7 AI judgment note. Scoring weights in the PDD were not supplied. The public rules page (https://acciojob.com/aiopen/rules) lists problem understanding, build quality, AI judgment and explanation, without weights.

### 17.2 Bonus
- Day ordering: night users against others, difference-in-differences (not causal), plus the randomised free-versus-control comparison.
- Forecast: 28 days by city, choosing between same-weekday-last-week and 14-day average by rolling-origin error. Ranges are empirical, not formal intervals.
- Ask the data: keyword matching to the 12 verified queries, with the SQL shown. It is not a generative chat.

### 17.3 As built
SQLite and pandas; static HTML dashboard; scripts `pipeline.py`, `extras.py`, `compare_working.py`, `reports.py`, run by `run_all.py`. The AI log is `03_documentation/ai_log.csv`. `python run_all.py --data <folder>` rebuilds everything.

### 17.4 Departures and findings
- `orders_working.xlsx` has 338,909 rows against 340,249 in `orders.csv`, but the same 336,547 order IDs with matching values after normalising city spelling and time format. It only holds 1,340 fewer duplicate copies (`M1_working_file_comparison.csv`). `orders.csv` stays the source, as the SDD specifies.
- The second rider cost file was not supplied for this build.
- The public dashboard has no order list; a local-only list is generated by `extras.py`.
- Riders view covers since-launch orders and ignores the other filters.
