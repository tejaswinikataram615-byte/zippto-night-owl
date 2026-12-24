"""Run: DATA_DIR=<raw data folder> python -m unittest discover -s 06_tests -v"""
import json, os, subprocess, sys, unittest
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; DATA=Path(os.environ.get("DATA_DIR",ROOT/"data"))
R=json.loads((ROOT/"04_analysis_outputs/results.json").read_text()); A=R["answers"]

class CrossCheck(unittest.TestCase):
    """Recomputes the answers in pandas, independently of the SQL."""
    @classmethod
    def setUpClass(cls):
        o=pd.read_csv(DATA/"orders.csv")
        utc=o.source_system=="legacy_pos"
        o["ts"]=pd.Series(pd.NaT,index=o.index,dtype="datetime64[us]")
        o.loc[utc,"ts"]=pd.to_datetime(o.loc[utc,"created_at"],format="%Y-%m-%dT%H:%M:%SZ")+pd.Timedelta("330min")
        o.loc[~utc,"ts"]=pd.to_datetime(o.loc[~utc,"created_at"],format="%d-%m-%Y %H:%M")
        cls.raw=o
        u=o.assign(app=~utc).sort_values(["app","ts"],ascending=[False,True]).drop_duplicates("order_id")
        u=u[~u.is_test]
        d=u[u.status=="DELIVERED"].copy()
        f=u[u.status=="REFUNDED"]
        d["refund"]=d.order_id.map(dict(zip(f.order_id.str.removesuffix("-R"),-f.gmv))).fillna(0)
        d["night"]=d.ts.dt.hour<4
        d["city"]=d.city.str.strip().str.lower().map({"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru","mumbai":"Mumbai","bombay":"Mumbai","gurugram":"Gurugram","gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"})
        cls.all=d; s=d[d.ts>="2026-09-28"].copy()
        rate=pd.read_csv(DATA/"cost_rider_by_hour.csv").set_axis(["h","r"],axis=1).set_index("h").r
        s["cm"]=0.22*(s.gmv-s.discount)+s.delivery_fee-s.ts.dt.hour.map(rate)-7
        cls.s=s
        st=pd.read_csv(DATA/"stores.csv"); days=(d.ts.max().normalize()-pd.Timestamp("2026-09-28")).days+1
        cls.cost=st[st.night_enabled].groupby("city").size()*days*2300
    def eq(self,a,b): self.assertAlmostEqual(float(a),float(b),places=1)
    def test_q1_q10_q11(self):
        self.eq(len(self.all),A["Q1"][0]["delivered_orders"])
        self.eq(self.raw.order_id.duplicated().sum(),A["Q10"][0]["duplicate_rows_removed"])
        self.eq((self.raw.source_system=="legacy_pos").sum(),A["Q11"][0]["utc_rows"])
    def test_q2(self):
        g=self.s.groupby("city")[["gmv","refund"]].sum()
        for r in A["Q2"]: self.eq(g.gmv[r["city"]]-g.refund[r["city"]],r["net_gmv"])
    def test_q3_q4_q5_q9(self):
        self.eq(100*self.s.night.mean(),A["Q3"][0]["night_share_pct"])
        for i,n in enumerate([True,False]):
            x=self.s[self.s.night==n]
            self.eq(x.gmv.mean(),A["Q4"][i]["aov"])
            self.eq(100*(x.delivered_minutes<=x.promised_minutes).mean(),A["Q5"][i]["on_time_pct"])
            self.eq(100*x.refund.sum()/x.gmv.sum(),A["Q9"][i]["refund_rate_pct"])
    def test_q6_q7(self):
        n,d=self.s[self.s.night],self.s[~self.s.night]
        self.eq((n.cm.sum()-self.cost.sum())/len(n),A["Q6"][0]["cm_per_order"])
        self.eq(d.cm.mean(),A["Q6"][1]["cm_per_order"])
        for r in A["Q7"]:
            x=n[n.city==r["city"]]; self.eq((x.cm.sum()-self.cost[r["city"]])/len(x),r["cm_per_night_order"])
    def test_q8_q12(self):
        c=self.s[self.s.night].customer_id.value_counts()
        self.eq(100*(c>=2).mean(),A["Q8"][0]["night_repeat_pct"])
        g=pd.read_csv(DATA/"experiment_assignment.csv"); g["n"]=g.customer_id.map(c).fillna(0)
        for r in A["Q12"]: self.assertAlmostEqual(g[g.experiment_group==r["experiment_group"]].n.mean(),r["per_user"],places=5)

class Outputs(unittest.TestCase):
    def test_reconciles(self): self.assertTrue(R["data_quality"]["reconciles"]); self.assertEqual(R["data_quality"]["unmatched_refunds"],0)
    def test_dashboard_matches_answers(self):
        js="""eval(require('fs').readFileSync('02_dashboard/data.js','utf8').replace('const D=','global.D='));const {kpis}=require('./02_dashboard/calc.js');
        console.log(JSON.stringify(['night','all'].map(b=>kpis(D,{city:'all',band:b,week:'all',group:'all',since:true}))))"""
        night,_=json.loads(subprocess.check_output(["node","-e",js],cwd=ROOT))
        self.assertAlmostEqual(night["margin"],A["Q6"][0]["cm_per_order"],places=2)
        self.assertAlmostEqual(night["aov"],A["Q4"][0]["aov"],places=2)
        self.assertAlmostEqual(night["ontime"],A["Q5"][0]["on_time_pct"],places=2)
    def test_memo_has_margin(self):
        from docx import Document
        t=" ".join(p.text for p in Document(ROOT/"05_reports/CFO_memo.docx").paragraphs)
        self.assertIn(f'{A["Q6"][0]["cm_per_order"]:.2f}',t)

if __name__=="__main__": unittest.main()
