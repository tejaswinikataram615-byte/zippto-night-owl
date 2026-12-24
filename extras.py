"""Run after pipeline.py: SDD extras (checks, M4 completion, bonus, dashboard data).  --data <folder>"""
import argparse, json
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
import pipeline as P
ap=argparse.ArgumentParser(); ap.add_argument("--data",type=P.Path,required=True); data=ap.parse_args().data
ROOT,OUT=P.ROOT,P.OUT; db=P.load(data); rng=np.random.default_rng(7)
q=lambda s:pd.read_sql(s,db); one=lambda s:db.execute(s).fetchone()[0]
R=json.loads((OUT/"results.json").read_text())
(ROOT/"outputs/m3/queries.sql").write_text("".join((ROOT/f"01_source_code/{n}").read_text() for n in ["queries_clean.sql","queries_questions.sql"]))
# M1 log in the SDD 5.2 layout
d=R["data_quality"]; n=d["raw_rows"]; log=[]
for issue,how,fix,k in [("Duplicates","order_id repeated","keep app row","duplicates_removed"),("Test orders","is_test TRUE","remove","test_rows"),
  ("Cancelled","status","exclude","cancelled_rows"),("Refund rows","status REFUNDED","move to refunds table","refund_rows")]:
    log.append((issue,how,fix,d[k],n,n-d[k])); n-=d[k]
log+=[("UTC timestamps","legacy_pos","add 330 minutes",d["utc_rows_converted"],d["raw_rows"],d["raw_rows"]),
 ("City spellings","13 raw values","map to 4 cities",d["raw_rows"],d["raw_rows"],d["raw_rows"])]
pd.DataFrame(log,columns=["issue","detection","fix","rows_affected","rows_before","rows_after"]).to_csv(OUT/"M1_dq_log.csv",index=False)
chk={"delivered_discount_above_gmv":one("SELECT count(*) FROM orders_clean WHERE discount>gmv"),
 "delivered_nonpositive_gmv":one("SELECT count(*) FROM orders_clean WHERE gmv<=0"),
 "delivered_missing_minutes":one("SELECT count(*) FROM dedup WHERE status='DELIVERED' AND delivered IS NULL"),
 "refund_above_order_gmv":one("SELECT count(*) FROM econ WHERE refund>gmv+0.01"),
 "orphan_customers":one(f"SELECT count(*) FROM orders_clean WHERE customer_id NOT IN ({','.join(repr(x) for x in pd.read_csv(data/'customers.csv').customer_id)})")}
for f,col,key in [("stores","store_id","store_id"),("riders","rider_id","rider_id")]:
    ids=set(pd.read_csv(data/f"{f}.csv")[col]); chk[f"orphan_{f}"]=int((~q(f"SELECT {key} FROM dedup WHERE is_test=0")[key].isin(ids)).sum())
wp=data/"orders_working.xlsx"
if wp.exists():
    import openpyxl
    chk["orders_working_rows"]=sum(1 for _ in openpyxl.load_workbook(wp,read_only=True).active.rows)-1
    chk["orders_csv_rows"]=d["raw_rows"]
pd.DataFrame(chk.items(),columns=["check","rows"]).to_csv(OUT/"M1_extra_checks.csv",index=False)
# M2
e=q("SELECT e.*,a.experiment_group grp,x.rider_id,x.promo FROM econ e LEFT JOIN experiment a USING(customer_id) LEFT JOIN (SELECT d.order_id,d.rider_id,r.promo_code promo FROM dedup d JOIN (SELECT DISTINCT order_id,promo_code FROM orders_raw) r USING(order_id)) x USING(order_id)")
night=e[(e.since==1)&(e.is_night==1)]; g=q("SELECT * FROM grid")
S=R["sensitivity"]; base=night.contrib.sum()
S["D2: grid ends one night earlier"]=(base-g[g.night<g.night.max()].cost.sum())/len(night)
off=night[~night.store_id.isin(g.store_id)]; S["D3: drop night orders at non-night stores"]=(base-off.contrib.sum()-g.cost.sum())/(len(night)-len(off))
pd.DataFrame(S.items(),columns=["variant","night_margin_per_order"]).round(2).to_csv(OUT/"M2_sensitivity.csv",index=False)
cnt=night.assign(night=night.ts.str[:10]).groupby(["store_id","night"]).size().rename("orders")
sn=g.join(cnt,on=["store_id","night"]).fillna({"orders":0}); sn.assign(idle_cost=np.where(sn.orders==0,sn.cost,0)).groupby(["city","night"])[["orders","cost","idle_cost"]].sum().to_csv(OUT/"M2_store_nights.csv")
# M4 completion
X=R["experiment"]; u=q("SELECT customer_id,experiment_group grp FROM experiment").set_index("customer_id")
T=u.grp=="free_delivery"
def per_user(x,col=None):
    s=x.groupby("customer_id").size() if col is None else x.groupby("customer_id")[col].sum(); return s.reindex(u.index).fillna(0).to_numpy(float)
def boot(a,b,B=1000):
    v=[rng.choice(a,len(a)).mean()-rng.choice(b,len(b)).mean() for _ in range(B)]; return [float(z) for z in np.percentile(v,[2.5,97.5])]
def compare(v):
    a,b=v[T],v[~T]; return dict(free=a.mean(),control=b.mean(),diff=a.mean()-b.mean(),ci=boot(a,b),p=stats.ttest_ind(a,b,equal_var=False).pvalue)
X["placebo_pre_launch_orders"]=compare(per_user(e[e.since==0]))
n_,m_=per_user(night),per_user(night,"contrib"); tv=T.to_numpy()
ratio=lambda i:m_[i].sum()/n_[i].sum(); A,B=np.where(tv)[0],np.where(~tv)[0]
v=[ratio(rng.choice(A,len(A)))-ratio(rng.choice(B,len(B))) for _ in range(1000)]
X["margin_per_night_order"]=dict(free=ratio(A),control=ratio(B),diff=ratio(A)-ratio(B),ci=[float(z) for z in np.percentile(v,[2.5,97.5])])
obs=n_[tv].mean()-n_[~tv].mean(); perm=[]
for _ in range(2000):
    z=rng.permutation(tv); perm.append(n_[z].mean()-n_[~z].mean())
X["permutation_p_frequency"]=(1+sum(abs(x)>=abs(obs) for x in perm))/2001
X["night15_share"]={k:float((v.promo=="NIGHT15").mean()) for k,v in night.groupby("grp")}
for w in X["weekly"]:
    c=compare(per_user(night[night.week==w["week"]])); w["ci_low_pct"],w["ci_high_pct"]=[100*z/c["control"] for z in c["ci"]]
city=pd.read_csv(data/"customers.csv").set_index("customer_id").city.reindex(u.index)
X["city_std_diff"]={}
for c in sorted(city.unique()):
    a,b=(city[T]==c).mean(),(city[~T]==c).mean(); X["city_std_diff"][c]=(a-b)/np.sqrt((a*(1-a)+b*(1-b))/2)
# bonus: day orders
day=e[e.is_night==0]; isn=u.index.isin(night.customer_id)
pre,post=per_user(day[day.since==0]),per_user(day[day.since==1])
B_={"night_users":dict(users=int(isn.sum()),pre=pre[isn].mean(),post=post[isn].mean()),
    "other_users":dict(users=int((~isn).sum()),pre=pre[~isn].mean(),post=post[~isn].mean()),"randomised_day_orders":compare(post)}
B_["difference_in_differences"]=(post[isn].mean()-pre[isn].mean())-(post[~isn].mean()-pre[~isn].mean())
# bonus: 28-day forecast, rolling-origin choice between two simple models
daily=night.assign(d=pd.to_datetime(night.ts.str[:10])).groupby(["d","city"]).size().unstack().asfreq("D").fillna(0)
def naive(h,H): return np.array([h.iloc[-7+i%7] for i in range(H)])
def level(h,H): return np.full(H,h.iloc[-14:].mean())
F={}
for c in daily:
    s=daily[c]; err={}
    for name,f in [("same weekday last week",naive),("14-day average",level)]:
        err[name]=np.concatenate([s.iloc[o:o+7].to_numpy()-f(s.iloc[:o],7) for o in (len(s)-21,len(s)-14,len(s)-7)])
    best=min(err,key=lambda k:np.abs(err[k]).mean()); f=(naive if best.startswith("same") else level)(s,28)
    lo,hi=np.percentile(err[best],[10,90])
    F[c]=dict(model=best,mae=float(np.abs(err[best]).mean()),weeks=[dict(week=17+i,forecast=float(f[i*7:i*7+7].sum()),low=float(np.maximum(f[i*7:i*7+7]+lo,0).sum()),high=float((f[i*7:i*7+7]+hi).sum())) for i in range(4)])
B_["forecast"]=F; R["bonus"]=B_
(OUT/"results.json").write_text(json.dumps(R,indent=1,default=float))
(OUT/"bonus.json").write_text(json.dumps(B_,indent=1,default=float))
# charts and experiment report
def bar(name,labels,vals,title):
    plt.figure(figsize=(7,3.2)); plt.bar(labels,vals,color="#e0782f"); plt.axhline(0,color="k",lw=.6); plt.title(title); plt.tight_layout(); plt.savefig(OUT/name,dpi=130); plt.close()
bar("chart_city_margin.png",[r["city"] for r in R["answers"]["Q7"]],[r["cm_per_night_order"] for r in R["answers"]["Q7"]],"Night margin per order by city (Rs)")
bar("chart_weekly_lift.png",[str(w["week"]) for w in X["weekly"]],[w["lift_pct"] for w in X["weekly"]],"Free delivery: night order lift by study week (%)")
f3=lambda c:f"free {c['free']:.3f}, control {c['control']:.3f}, difference {c['diff']:.3f} (95% {c['ci'][0]:.3f} to {c['ci'][1]:.3f})"
md="# M4 experiment report\n\n| Outcome | Free | Control | 95% CI of difference | Holm p |\n|---|---|---|---|---|\n"
md+="".join(f"| {o['metric']} | {o['free_delivery']:.3f} | {o['control']:.3f} | {o['ci_low']:.3f} to {o['ci_high']:.3f} | {o['p_holm']:.2g} |\n" for o in X["outcomes"])
md+=f"\nMargin per night order (before store cost): {f3(X['margin_per_night_order'])}.\n\nPlacebo, pre-launch orders per user: {f3(X['placebo_pre_launch_orders'])}, p = {X['placebo_pre_launch_orders']['p']:.3f}.\n\nPermutation p for night orders per user: {X['permutation_p_frequency']:.4f}.\n\nShare of night orders with NIGHT15: {X['night15_share']}.\n\nSignup-date balance p = {X['balance']['signup_p']:.3f} (imbalance to disclose).\n\n## Weekly lift\n"
md+="".join(f"- Week {w['week']}: {w['lift_pct']:.1f}% (95% {w['ci_low_pct']:.1f} to {w['ci_high_pct']:.1f})\n" for w in X["weekly"])
md+="\nIntervals per week use the control mean as a fixed base.\n\n## Limitations\nNovelty fade, signup-date imbalance, eight weeks only, possible interference between customers, margin excludes store cost in group comparisons.\n"
(ROOT/"05_reports/experiment_report.md").write_text(md)
# dashboard data (aggregates only)
rep={}; cities=sorted(e.city.unique()); bands=dict(all=(0,23),night=(0,3),early=(4,5),day=(6,21),late=(22,23))
for band,(a,b) in bands.items():
  for since in (0,1):
    base_=e[e.hour.between(a,b)&((e.since==1) if since else True)]
    for week in ["all"]+list(range(1,17)):
      w=base_ if week=="all" else base_[base_.week==week]
      for grp in ["all","free_delivery","control"]:
        x=w if grp=="all" else w[w.grp==grp]
        key=f"|{band}|{week}|{grp}|{since}"
        c=x.customer_id.value_counts()
        if len(c): rep["all"+key]=round(100*(c>=2).mean(),2)
        for col in ["city","store_id"]:
            cc=x.groupby([col,"customer_id"]).size()
            for k,val in (cc>=2).groupby(level=0).mean().items(): rep[k+key]=round(100*val,2)
rid=e[e.since==1].groupby(["store_id","rider_id"]).agg(n=("gmv","size"),ot=("on_time","mean")).reset_index()
extra=dict(repeat=rep,riders=[[r.store_id,r.rider_id,int(r.n),round(100*r.ot,1)] for r in rid.itertuples()],bonus=B_,sensitivity=S,experiment=X)
(ROOT/"02_dashboard/extra.js").write_text("Object.assign(D,"+json.dumps(extra,default=float,separators=(",",":"))+");")
# optional local order list: never published (.gitignore)
e[["city","store_id","week","hour","grp","since","ts","gmv","on_time"]].to_json(ROOT/"02_dashboard/orders_local.json",orient="values")
(ROOT/"02_dashboard/orders_local.js").write_text("window.ORDERS="+(ROOT/"02_dashboard/orders_local.json").read_text()+";"); (ROOT/"02_dashboard/orders_local.json").unlink()
print(json.dumps(dict(chk=chk,S=S,placebo=X["placebo_pre_launch_orders"],mpo=X["margin_per_night_order"],perm=X["permutation_p_frequency"],n15=X["night15_share"],bonus=B_),default=float))
