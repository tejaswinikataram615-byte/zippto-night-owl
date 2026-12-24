"""Edge cases on a tiny hand-made fixture (never used in reported results)."""
import sqlite3, unittest
from pathlib import Path
import pandas as pd
SQL=(Path(__file__).resolve().parents[1]/"01_source_code/queries_clean.sql").read_text()

class Edges(unittest.TestCase):
    def test_boundaries_dedupe_refund_margin(self):
        db=sqlite3.connect(":memory:")
        base=dict(customer_id="c",store_id="S",rider_id="r",city=" BLR ",status="DELIVERED",gmv="100",discount="0",delivery_fee="25",promised_minutes="15",delivered_minutes="15",is_test="FALSE")
        rows=[dict(base,order_id="a",created_at="28-09-2026 03:59",source_system="app"),
              dict(base,order_id="a",created_at="2026-09-27T22:29:00Z",source_system="legacy_pos"),
              dict(base,order_id="b",created_at="2026-09-27T22:30:00Z",source_system="legacy_pos"),
              dict(base,order_id="a-R",created_at="28-09-2026 09:59",source_system="app",status="REFUNDED",gmv="-40")]
        pd.DataFrame(rows).to_sql("orders_raw",db,index=False)
        pd.DataFrame([{"store_id":"S","city":"Bengaluru","night_enabled":"True"}]).to_sql("stores",db,index=False)
        pd.DataFrame([{"hour":3,"rider":58},{"hour":4,"rider":42}]).to_sql("rider_cost",db,index=False)
        pd.DataFrame([{"margin":0.22,"packaging":7,"store_cost":2300}]).to_sql("params",db,index=False)
        db.executescript(SQL)
        got=db.execute("SELECT order_id,city,is_night,on_time,refund,round(contrib,2) FROM econ ORDER BY 1").fetchall()
        self.assertEqual(got,[("a","Bengaluru",1,1,40.0,-18.0),("b","Bengaluru",0,1,0,-2.0)])
if __name__=="__main__": unittest.main()
