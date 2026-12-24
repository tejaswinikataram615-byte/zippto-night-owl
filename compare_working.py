"""Compares orders_working.xlsx with orders.csv per order_id. Saves counts only, no order rows."""
import sys
from pathlib import Path
import pandas as pd
D=Path(sys.argv[1]); OUT=Path(__file__).resolve().parents[1]/"04_analysis_outputs"
a=pd.read_csv(D/"orders.csv",dtype=str,keep_default_na=False)
b=pd.read_excel(D/"orders_working.xlsx",dtype=str,keep_default_na=False)
def norm(f):
    f=f.copy(); s=f.created_at; t=pd.Series(pd.NaT,index=f.index,dtype="datetime64[us]")
    for fmt,shift in [("%Y-%m-%dT%H:%M:%SZ",330),("%d-%m-%Y %H:%M",0),("%Y-%m-%d %H:%M:%S",0)]:
        x=pd.to_datetime(s,format=fmt,errors="coerce")+pd.Timedelta(minutes=shift); t=t.fillna(x)
    f["minute"]=t.dt.floor("min")
    for c in ["gmv","discount","delivery_fee","promised_minutes","delivered_minutes"]: f[c]=pd.to_numeric(f[c],errors="coerce")
    f["city"]=f.city.str.strip().str.lower().replace({"bangalore":"bengaluru","blr":"bengaluru","bombay":"mumbai","gurgaon":"gurugram","hyd":"hyderabad"})
    f["is_test"]=f.is_test.str.upper()
    return f.assign(app=f.source_system=="app").sort_values(["order_id","app","minute"],ascending=[True,False,True],kind="stable").drop_duplicates("order_id").set_index("order_id")
x,y=norm(a),norm(b)
rows=[("rows_orders_csv",len(a)),("rows_working_xlsx",len(b)),("unique_ids_csv",len(x)),("unique_ids_xlsx",len(y)),
      ("ids_only_in_csv",len(x.index.difference(y.index))),("ids_only_in_xlsx",len(y.index.difference(x.index))),
      ("duplicate_rows_csv",len(a)-len(x)),("duplicate_rows_xlsx",len(b)-len(y))]
y=y.reindex(x.index)
for c in ["customer_id","store_id","rider_id","city","status","gmv","discount","delivery_fee","promo_code","promised_minutes","delivered_minutes","is_test","minute"]:
    diff=(x[c]!=y[c])&~(x[c].isna()&y[c].isna()); rows.append((f"orders_differing_in_{c}",int(diff.sum())))
pd.DataFrame(rows,columns=["check","value"]).to_csv(OUT/"M1_working_file_comparison.csv",index=False)
print(pd.DataFrame(rows).to_string(index=False))
