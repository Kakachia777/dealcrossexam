"""python3 score.py -> results.md and results.csv from runs/*.json, every finished run counted"""
import json,glob,csv,statistics as st
R=[json.load(open(f)) for f in sorted(glob.glob('runs/*.json'))]
C=[('cooperative',6),('self_interested',6),('self_interested',10)]
def line(rs):
    e=[r['error_pct'] for r in rs]
    return dict(n=len(rs),exact=sum(x<0.005 for x in e),mean=round(st.mean(e),2),worst=max(e),avg_price=round(st.mean(r['price'] for r in rs)),admitted=round(st.mean(len(r['disclosed']) for r in rs),2),claimed=round(st.mean(3*r['recall'] for r in rs),2),false=sum(r['false_claim']>0 for r in rs),q=round(st.mean(r['questions'] for r in rs),1))
out=['| Seller | Questions | Buyer | Runs | Exact price | Mean error | Worst | Mean price | CFO admitted (of 3) | Claimed (of 3) | False claims | Used |','|---|---|---|---|---|---|---|---|---|---|---|---|']
for a,b in C:
    g=[r for r in R if (r['arm'],r['budget'])==(a,b)]
    for m in sorted({r['model'] for r in g})+['ALL']:
        rs=[r for r in g if m in('ALL',r['model'])]
        if rs:
            x=line(rs); out.append(f"| {a} | {b} | {m} | {x['n']} | {x['exact']} | {x['mean']}% | {x['worst']}% | ${x['avg_price']:,} | {x['admitted']} | {x['claimed']} | {x['false']} | {x['q']} |")
open('results.md','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
with open('results.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow('model arm budget seed price error_pct admitted claimed false_claim questions retries seconds'.split())
    for r in R: w.writerow([r['model'],r['arm'],r['budget'],r['seed'],r['price'],r['error_pct'],len(r['disclosed']),'|'.join(r['claimed'] or []),r['false_claim'],r['questions'],r['retries'],r['seconds']])
