"""Builds the CFO memo, project report (md + public html) from results.json. Run after pipeline.py."""
import json, html
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/"04_analysis_outputs"; REP=ROOT/"05_reports"
R=json.loads((OUT/"results.json").read_text()); A=R["answers"]; X=R["experiment"]; S=R["sensitivity"]
o={r["metric"].split()[0]:r for r in X["outcomes"]}; freq=X["outcomes"][1]; mar=X["outcomes"][3]
city={r["city"]:r["cm_per_night_order"] for r in A["Q7"]}
night,day=A["Q6"][0]["cm_per_order"],A["Q6"][1]["cm_per_order"]; W=X["weekly"]
memo=[("Decision",f"Stop free night delivery now and do not expand night delivery. Pause night service in Hyderabad and Gurugram, and give Bengaluru and Mumbai four weeks to reach break-even before deciding on them."),
("1. Night orders lose money",f"Since 28 September 2026 a night order has contributed Rs {night:.2f} against Rs {day:.2f} for a day order. By city: Hyderabad Rs {city['Hyderabad']:.2f}, Gurugram Rs {city['Gurugram']:.2f}, Mumbai Rs {city['Mumbai']:.2f}, Bengaluru Rs {city['Bengaluru']:.2f}. Deducting refunded value as well gives Rs {S['Refunded value also deducted']:.2f}. Without the night store cost it would be Rs {S['No night store cost at all']:.2f}, so store cost drives the loss."),
("2. Free delivery adds orders but loses margin",f"Night orders per user rose {freq['lift_pct']:.1f}% (difference {freq['difference']:.3f}, 95% interval {freq['ci_low']:.3f} to {freq['ci_high']:.3f}). Margin per user before store cost fell {abs(mar['lift_pct']):.1f}%, or Rs {abs(mar['difference']):.2f}. The weekly order lift fell from {W[0]['lift_pct']:.1f}% in week 9 to {round(W[-1]['lift_pct'],1)+0.0:.1f}% in week 16."),
("3. Habit is real but does not pay yet",f"{A['Q8'][0]['night_repeat_pct']:.1f}% of night customers ordered at night two or more times. The night refund rate is {A['Q9'][0]['refund_rate_pct']:.2f}% against {A['Q9'][1]['refund_rate_pct']:.2f}% by day, and night order value is Rs {A['Q4'][0]['aov']:.2f} against Rs {A['Q4'][1]['aov']:.2f}."),
("Risks and limits",f"Ending free delivery alone is not shown to reach break-even. Pausing cities may also cost daytime orders from night users; this was not tested. The experiment ran for eight weeks, and the groups differ slightly on signup date (p = {X['balance']['signup_p']:.3f}). Break-even targets assume the cost sheet rates stay the same.")]
d=Document(); s=d.styles["Normal"]; s.font.name="Calibri"; s.font.size=Pt(11)
for sec in d.sections: sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Inches(0.8)
d.add_heading("CFO memo: Zippto Night Owl",1); d.add_paragraph("To: Chief Financial Officer. Basis: 16 weeks of cleaned order data.")
for h,t in memo: d.add_heading(h,2); d.add_paragraph(t)
d.save(REP/"CFO_memo.docx")
names=["Delivered orders (16 weeks)","Net GMV by city since launch","Night share of orders","Average order value","On-time deliveries","Contribution margin per order","Night margin per order by city (most negative first)","Night repeat rate","Refund rate","Duplicate rows removed","Raw rows stamped in UTC","Experiment: night orders per assigned user"]
def two(q,k,f): return "; ".join(f"{r['period']}: {f.format(r[k])}" for r in A[q])
F12=A["Q12"]; lift=100*(F12[0]["per_user"]/F12[1]["per_user"]-1)
vals=[f"{A['Q1'][0]['delivered_orders']:,}",
 "; ".join(f"{i+1}. {r['city']} Rs {r['net_gmv']:,.2f}" for i,r in enumerate(A["Q2"])),
 f"{A['Q3'][0]['night_share_pct']:.2f}%", two("Q4","aov","Rs {:.2f}"), two("Q5","on_time_pct","{:.2f}%"), two("Q6","cm_per_order","Rs {:.2f}"),
 "; ".join(f"{r['city']} Rs {r['cm_per_night_order']:.2f}" for r in A["Q7"]),
 f"{A['Q8'][0]['night_repeat_pct']:.2f}%", two("Q9","refund_rate_pct","{:.2f}%"), f"{A['Q10'][0]['duplicate_rows_removed']:,}", f"{A['Q11'][0]['utc_rows']:,}",
 f"free delivery {F12[0]['per_user']:.4f}; control {F12[1]['per_user']:.4f}; lift {lift:.2f}%"]
ans=[(i+1,n,v) for i,(n,v) in enumerate(zip(names,vals))]
md="# Zippto Night Owl: project report\n\n## Summary\n"+memo[0][1]+"\n\n## Method\nRaw CSV files are loaded into SQLite, timestamps converted to IST, city spellings mapped, duplicates, test and cancelled rows removed, and refunds linked to their orders. Night is 00:00-04:00 IST; launch is 28 September 2026. All night store costs are charged.\n\n## The 12 answers\n| Q | Metric | Answer |\n|---|---|---|\n"+"".join(f"| {a} | {b} | {c} |\n" for a,b,c in ans)+"\n## CFO memo\n"+"".join(f"\n### {h}\n{t}\n" for h,t in memo)+"\n## Bonus\nSee the dashboard Bonus and Ask the data pages. The order-level list stays local.\n"
md+="\n## AI use\nClaude (an AI assistant) wrote the pipeline, SQL, dashboard, tests, report and memo wording, and SDD Section 17, using the supplied data, questions and SDD. Reported numbers come from executed code.\n"
(REP/"PROJECT_REPORT.md").write_text(md)
e=html.escape
body="<h1>Zippto Night Owl: project report</h1><p><a href='Zippto_Night_Owl_Final_Report.pdf'>Full report (PDF)</a> · <a href='CFO_memo.pdf'>CFO memo (PDF)</a> · <a href='CFO_memo.docx'>CFO memo (Word)</a> · <a href='../02_dashboard/'>Dashboard</a></p>"
body+="".join(f"<h2>{e(h)}</h2><p>{e(t)}</p>" for h,t in memo)+"<h2>The 12 answers</h2><table>"+"".join(f"<tr><td>Q{a}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a,b,c in ans)+"</table>"
body+="<h2>AI use</h2><p>Claude (an AI assistant) wrote the pipeline, SQL, dashboard, tests, report and memo wording, and SDD Section 17, using the supplied data, questions and SDD. Reported numbers come from executed code.</p>"
(REP/"index.html").write_text("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Night Owl report</title><style>body{font-family:system-ui;max-width:760px;margin:auto;padding:16px;line-height:1.5}td{border-bottom:1px solid #8885;padding:6px;vertical-align:top}table{border-collapse:collapse}</style>"+body)

# dashboard report tab, and the final PDF report
import re
sql=re.split(r"^-- Q\d+\n",(ROOT/"01_source_code/queries_questions.sql").read_text(),flags=re.M)[1:]
p=ROOT/"02_dashboard/extra.js"; p.write_text(p.read_text().split("\nD.memo=")[0]+f"\nD.memo={json.dumps(memo)};D.report={json.dumps(ans)};D.sql={json.dumps(sql)};")
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,Image,Spacer
from reportlab.lib.styles import getSampleStyleSheet
st=getSampleStyleSheet(); st["Heading2"].keepWithNext=1; P=lambda t,k="BodyText":Paragraph(e(str(t)),st[k])
F=[P("Zippto Night Owl: final project report","Title"),P("Method","Heading2"),P(md.split("## Method\n")[1].split("\n\n")[0])]
for h,t in memo: F+=[P(h,"Heading2"),P(t)]
F+=[P("The 12 answers","Heading2"),Table([[P(f"Q{a}"),P(b),P(c)] for a,b,c in ans],colWidths=[38,140,292],style=[("GRID",(0,0),(-1,-1),.4,"grey"),("VALIGN",(0,0),(-1,-1),"TOP")])]
for n in ["chart_city_margin.png","chart_weekly_lift.png"]: F+=[Spacer(1,10),Image(str(OUT/n),width=440,height=201)]
B=R["bonus"]; X_=X; F+=[P("Experiment checks","Heading2"),P(f"Placebo (pre-launch) difference {X_['placebo_pre_launch_orders']['diff']:.3f}, p = {X_['placebo_pre_launch_orders']['p']:.3f}. Permutation p for night orders per user {X_['permutation_p_frequency']:.4f}. Margin per night order before store cost: free Rs {X_['margin_per_night_order']['free']:.2f}, control Rs {X_['margin_per_night_order']['control']:.2f}."),
P("Bonus","Heading2"),P(f"Day orders: difference-in-differences for night users {B['difference_in_differences']:.3f} per user (not causal). Randomised difference {B['randomised_day_orders']['diff']:.3f}. City forecasts for the next four weeks are on the dashboard."),
P("AI use","Heading2"),P("Claude (an AI assistant) wrote the pipeline, SQL, dashboard, tests, report and memo wording, and SDD Section 17, using the supplied data, questions and SDD. Reported numbers come from executed code. The 12 answers were recomputed in pandas. See the M7 AI judgment note."),P("Limits","Heading2"),P("orders_working.xlsx has the same 336,547 order IDs and matching values as orders.csv, with 1,340 fewer duplicate copies; orders.csv is the source. Bonus forecast is a simple model. The order list is not published. Public rules do not mention publishing data or order lists.")]
SimpleDocTemplate(str(REP/"Zippto_Night_Owl_Final_Report.pdf")).build(F)
