// cube row: [city, store, week, hour, group, orders, gmv, on_time, margin_before_store, refunds]
const BANDS={all:[0,23],night:[0,3],early:[4,5],day:[6,21],late:[22,23]};
function rows(D,f){const [a,b]=BANDS[f.band];return D.cube.filter(r=>(f.city=="all"||r[0]==f.city)&&(!f.store||r[1]==f.store)&&
 (f.week=="all"||r[2]==+f.week)&&(!f.since||r[2]>=9)&&r[3]>=a&&r[3]<=b&&(f.group=="all"||r[4]==f.group));}
function kpis(D,f){const R=rows(D,f),s=i=>R.reduce((t,r)=>t+r[i],0),n=s(5);
 let cost=0;const night=f.band=="all"||f.band=="night";
 if(night&&f.group=="all"){const stores=D.night_stores.filter(x=>R.length&&(!f.store||x==f.store)&&(f.city=="all"||D.cube.some(r=>r[1]==x&&r[0]==f.city)));
  const weeks=f.week=="all"?8:(+f.week>=9?1:0);cost=stores.length*weeks*7*2300;}
 return {n,gmv:s(6),net:s(6)-s(9),aov:s(6)/n,ontime:100*s(7)/n,margin:(s(8)-cost)/n,cost};}
if(typeof module!="undefined")module.exports={kpis};
