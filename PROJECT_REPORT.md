# Zippto Night Owl: project report

## Summary
Stop free night delivery now and do not expand night delivery. Pause night service in Hyderabad and Gurugram, and give Bengaluru and Mumbai four weeks to reach break-even before deciding on them.

## Method
Raw CSV files are loaded into SQLite, timestamps converted to IST, city spellings mapped, duplicates, test and cancelled rows removed, and refunds linked to their orders. Night is 00:00-04:00 IST; launch is 28 September 2026. All night store costs are charged.

## The 12 answers
| Q | Metric | Answer |
|---|---|---|
| 1 | Delivered orders (16 weeks) | 316,981 |
| 2 | Net GMV by city since launch | 1. Bengaluru Rs 32,123,771.74; 2. Mumbai Rs 29,164,027.49; 3. Gurugram Rs 17,017,372.66; 4. Hyderabad Rs 16,815,852.52 |
| 3 | Night share of orders | 16.89% |
| 4 | Average order value | night: Rs 475.08; day: Rs 575.30 |
| 5 | On-time deliveries | night: 80.31%; day: 66.58% |
| 6 | Contribution margin per order | night: Rs -21.52; day: Rs 97.17 |
| 7 | Night margin per order by city (most negative first) | Hyderabad Rs -52.14; Gurugram Rs -50.65; Mumbai Rs -9.41; Bengaluru Rs -1.77 |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate | night: 2.72%; day: 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows stamped in UTC | 102,224 |
| 12 | Experiment: night orders per assigned user | free delivery 0.7467; control 0.6501; lift 14.86% |

## CFO memo

### Decision
Stop free night delivery now and do not expand night delivery. Pause night service in Hyderabad and Gurugram, and give Bengaluru and Mumbai four weeks to reach break-even before deciding on them.

### 1. Night orders lose money
Since 28 September 2026 a night order has contributed Rs -21.52 against Rs 97.17 for a day order. By city: Hyderabad Rs -52.14, Gurugram Rs -50.65, Mumbai Rs -9.41, Bengaluru Rs -1.77. Deducting refunded value as well gives Rs -34.44. Without the night store cost it would be Rs 48.71, so store cost drives the loss.

### 2. Free delivery adds orders but loses margin
Night orders per user rose 14.9% (difference 0.097, 95% interval 0.068 to 0.125). Margin per user before store cost fell 31.0%, or Rs 12.48. The weekly order lift fell from 36.6% in week 9 to 0.0% in week 16.

### 3. Habit is real but does not pay yet
85.7% of night customers ordered at night two or more times. The night refund rate is 2.72% against 1.81% by day, and night order value is Rs 475.08 against Rs 575.30.

### Risks and limits
Ending free delivery alone is not shown to reach break-even. Pausing cities may also cost daytime orders from night users; this was not tested. The experiment ran for eight weeks, and the groups differ slightly on signup date (p = 0.009). Break-even targets assume the cost sheet rates stay the same.

## Bonus
See the dashboard Bonus and Ask the data pages. The order-level list stays local.

## AI use
Claude (an AI assistant) wrote the pipeline, SQL, dashboard, tests, report and memo wording, and SDD Section 17, using the supplied data, questions and SDD. Reported numbers come from executed code.
