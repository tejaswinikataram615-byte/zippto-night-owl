"""Run: python 01_source_code/pipeline.py --data <folder with raw CSV/JSON files>"""
import argparse, json, re, sqlite3
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "04_analysis_outputs"

def load(data):
    db = sqlite3.connect(":memory:")
    for table, name in [("orders_raw","orders"),("stores","stores"),("experiment","experiment_assignment")]:
        pd.read_csv(data/f"{name}.csv", dtype=str, keep_default_na=False).to_sql(table, db, index=False)
    pd.read_csv(data/"cost_rider_by_hour.csv").set_axis(["hour","rider"], axis=1).to_sql("rider_cost", db, index=False)
    c = json.load(open(data/"cost_sheet.json"))
    pd.DataFrame([{"margin":c["gross_margin_on_goods"], "packaging":c["packaging_cost_per_order"],
                   "store_cost":c["night_store_cost_per_store_per_night_inr"]}]).to_sql("params", db, index=False)
    db.executescript((ROOT/"01_source_code/queries_clean.sql").read_text())
    return db

def questions(db):
    text = (ROOT/"01_source_code/queries_questions.sql").read_text()
    parts = re.split(r"^-- (Q\d+)\n", text, flags=re.M)[1:]
    return {q: pd.read_sql(sql, db).to_dict("records") for q, sql in zip(parts[::2], parts[1::2])}

def experiment(db, data):
    rng = np.random.default_rng(42)
    u = pd.read_sql("SELECT customer_id, experiment_group g FROM experiment", db).set_index("customer_id")
    e = pd.read_sql("SELECT customer_id, is_night, since, week, gmv, contrib, delivery_fee FROM econ", db)
    night, pre = e[(e.since==1)&(e.is_night==1)], e[e.since==0]
    a = night.groupby("customer_id").agg(n=("gmv","size"), gmv=("gmv","sum"), cm=("contrib","sum"))
    p = pre.groupby("customer_id").agg(pre_n=("gmv","size"), pre_aov=("gmv","mean"))
    u = u.join(a).join(p).join(pd.read_csv(data/"customers.csv").set_index("customer_id"))
    u[["n","gmv","cm","pre_n"]] = u[["n","gmv","cm","pre_n"]].fillna(0)
    u["conv"] = (u.n>0).astype(float)
    T, C = u[u.g=="free_delivery"], u[u.g=="control"]
    metrics = {"Conversion (share with a night order)":("conv",None), "Night orders per user":("n",None),
               "Night order value (Rs)":("gmv","n"), "Margin per user before store cost (Rs)":("cm",None)}
    rows = []
    for label,(num,den) in metrics.items():
        def arr(d): return d[num].to_numpy(), (d[den].to_numpy() if den else np.ones(len(d)))
        (tn,td),(cn,cd) = arr(T), arr(C)
        boot = []
        for _ in range(2000):
            i = rng.integers(0,len(tn),len(tn)); j = rng.integers(0,len(cn),len(cn))
            boot.append(tn[i].sum()/td[i].sum() - cn[j].sum()/cd[j].sum())
        t, c = tn.sum()/td.sum(), cn.sum()/cd.sum()
        pv = stats.norm.sf(abs(t-c)/np.std(boot, ddof=1))*2
        lo, hi = np.percentile(boot,[2.5,97.5])
        rows.append(dict(metric=label, free_delivery=t, control=c, difference=t-c, lift_pct=100*(t/c-1), ci_low=lo, ci_high=hi, p_raw=pv))
    running = 0
    for k, r in enumerate(sorted(rows, key=lambda r: r["p_raw"])):
        running = max(running, min(1, (len(rows)-k)*r["p_raw"])); r["p_holm"] = running
    balance = {}
    for col in ["pre_n","pre_aov"]:
        x, y = T[col].dropna(), C[col].dropna()
        balance[col] = dict(free=x.mean(), control=y.mean(), std_diff=(x.mean()-y.mean())/np.sqrt((x.var()+y.var())/2), p=stats.ttest_ind(x,y,equal_var=False).pvalue)
    balance["split_p"] = stats.binomtest(len(T), len(u)).pvalue
    balance["city_p"] = stats.chi2_contingency(pd.crosstab(u.g,u.city))[1]
    s = pd.to_datetime(u.signup_date, format="%d-%m-%Y").map(pd.Timestamp.toordinal)
    balance["signup_p"] = stats.ttest_ind(s[u.g=="free_delivery"], s[u.g=="control"]).pvalue
    ng = night.join(u.g, on="customer_id")
    comp = {g: float((d.delivery_fee==0).mean()) for g,d in ng.groupby("g")}
    wk = ng.groupby(["week","g"]).size().unstack()
    weekly = [dict(week=int(w), lift_pct=100*((r.free_delivery/len(T))/(r.control/len(C))-1)) for w,r in wk.iterrows()]
    slope = stats.linregress([w["week"] for w in weekly],[w["lift_pct"] for w in weekly])
    return dict(users={"free_delivery":len(T),"control":len(C)}, outcomes=rows, balance=balance, share_night_orders_with_zero_fee=comp,
                weekly=weekly, weekly_trend=dict(slope_points_per_week=slope.slope, p=slope.pvalue))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", type=Path, required=True)
    data = ap.parse_args().data; OUT.mkdir(exist_ok=True)
    db = load(data); q = questions(db)
    one = lambda s: db.execute(s).fetchone()[0]
    raw = one("SELECT count(*) FROM orders_raw")
    dq = dict(raw_rows=raw, duplicates_removed=q["Q10"][0]["duplicate_rows_removed"],
        test_rows=one("SELECT count(*) FROM dedup WHERE is_test=1"),
        cancelled_rows=one("SELECT count(*) FROM dedup WHERE is_test=0 AND status='CANCELLED'"),
        refund_rows=one("SELECT count(*) FROM refunds"), delivered_orders=one("SELECT count(*) FROM orders_clean"),
        utc_rows_converted=q["Q11"][0]["utc_rows"], unmapped_city_rows=one("SELECT count(*) FROM dedup WHERE city IS NULL"),
        unmatched_refunds=one("SELECT count(*) FROM refunds WHERE order_id NOT IN (SELECT order_id FROM orders_clean)"),
        refund_rows_stamped_night_before_launch=one("SELECT count(*) FROM dedup WHERE status='REFUNDED' AND substr(ts,12,2)<'04' AND ts<'2026-09-28'"),
        delivered_night_orders_before_launch=one("SELECT count(*) FROM orders_clean WHERE is_night AND NOT since"))
    dq["reconciles"] = raw == sum(dq[k] for k in ["duplicates_removed","test_rows","cancelled_rows","refund_rows","delivered_orders"])
    pd.DataFrame(dq.items(), columns=["check","value"]).to_csv(OUT/"M1_data_quality_log.csv", index=False)
    pd.read_sql("SELECT city_key raw_spelling, count(*) row_count FROM typed GROUP BY 1", db).to_csv(OUT/"M1_city_spellings.csv", index=False)
    pd.read_sql("""SELECT city, CASE WHEN hour<4 THEN '1 night 00-03' WHEN hour<6 THEN '2 early 04-05' WHEN hour<22 THEN '3 day 06-21' ELSE '4 late 22-23' END band,
      count(*) orders, sum(contrib) margin_before_store FROM econ WHERE since GROUP BY 1,2""", db).assign(
      store_cost=lambda d: [one(f"SELECT sum(cost) FROM grid WHERE city='{c}'") if b.startswith('1') else 0 for c,b in zip(d.city,d.band)]
      ).assign(margin_per_order=lambda d:(d.margin_before_store-d.store_cost)/d.orders).round(2).to_csv(OUT/"M2_unit_economics.csv", index=False)
    base, nights = db.execute("SELECT sum(contrib), count(*) FROM econ WHERE since AND is_night").fetchone()
    cost = one("SELECT sum(cost) FROM grid")
    used = one("SELECT count(*)*2300.0 FROM (SELECT DISTINCT e.store_id, date(ts) FROM econ e JOIN grid g ON g.store_id=e.store_id AND g.night=date(ts) WHERE is_night)")
    refunded = one("SELECT sum(refund) FROM econ WHERE since AND is_night")
    sens = {"Headline": (base-cost)/nights, "Refunded value also deducted": (base-cost-refunded)/nights,
            "Empty store-nights not charged": (base-used)/nights, "No night store cost at all": base/nights}
    pd.DataFrame(sens.items(), columns=["variant","night_margin_per_order"]).round(2).to_csv(OUT/"M2_sensitivity.csv", index=False)
    pd.DataFrame([dict(question=k, answer=json.dumps(v)) for k,v in q.items()]).to_csv(OUT/"M3_answers.csv", index=False)
    x = experiment(db, data)
    pd.DataFrame(x["outcomes"]).round(5).to_csv(OUT/"M4_experiment_outcomes.csv", index=False)
    res = dict(answers=q, data_quality=dq, sensitivity=sens, experiment=x, store_nights=one("SELECT count(*) FROM grid"),
               idle_store_cost=cost-used, night_orders=nights)
    (OUT/"results.json").write_text(json.dumps(res, indent=1, default=float))
    # dashboard data: aggregates only, no customer or order identifiers
    cube = pd.read_sql("""SELECT city, store_id, week, hour, experiment_group grp, count(*) n, round(sum(gmv),2) gmv,
      sum(on_time) ot, round(sum(contrib),2) cm, round(sum(refund),2) rf FROM econ LEFT JOIN experiment USING(customer_id) GROUP BY 1,2,3,4,5""", db)
    ns = [r[0] for r in db.execute("SELECT DISTINCT store_id FROM grid")]
    payload = dict(res, cube=cube.values.tolist(), night_stores=ns)
    (ROOT/"02_dashboard/data.js").write_text("const D="+json.dumps(payload, default=float, separators=(",",":"))+";")
    print(json.dumps({k:res[k] for k in ["answers","data_quality","sensitivity","experiment","idle_store_cost"]}, default=float))

if __name__ == "__main__": main()
