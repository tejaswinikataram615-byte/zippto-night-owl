import json, subprocess, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JS=r"""const fs=require('fs');global.D=JSON.parse(fs.readFileSync('02_dashboard/data.js','utf8').slice(8,-1));
eval(fs.readFileSync('02_dashboard/extra.js','utf8'));const {kpis}=require('./02_dashboard/calc.js');let n=0,bad=0;
for(const city of ['all','Bengaluru','Gurugram','Hyderabad','Mumbai'])for(const band of ['all','night','early','day','late'])
for(const week of ['all',...Array.from({length:16},(_,i)=>''+(i+1))])for(const group of ['all','free_delivery','control'])for(const since of [true,false]){
 const k=kpis(D,{city,band,week,group,since});n++;if(k.n&&![k.gmv,k.aov,k.ontime,k.margin].every(Number.isFinite))bad++;}
console.log(JSON.stringify({n,bad,repeat:D.repeat['all|night|all|all|1'],
 city:D.answers.Q7.map(r=>[kpis(D,{city:r.city,band:'night',week:'all',group:'all',since:true}).margin,r.cm_per_night_order])}))"""
class Dashboard(unittest.TestCase):
    def test_all_filters_and_reconciliation(self):
        r=json.loads(subprocess.check_output(["node","-e",JS],cwd=ROOT))
        A=json.loads((ROOT/"04_analysis_outputs/results.json").read_text())["answers"]
        self.assertEqual((r["n"],r["bad"]),(2550,0))
        self.assertAlmostEqual(r["repeat"],A["Q8"][0]["night_repeat_pct"],places=1)
        for got,want in r["city"]: self.assertAlmostEqual(got,want,places=2)
if __name__=="__main__": unittest.main()
