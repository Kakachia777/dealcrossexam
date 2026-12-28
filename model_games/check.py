"""python3 check.py -> independent recount of runs/*.json against jobs.txt. Does not use the engine or score.py."""
import json,math,re
from pathlib import Path
from collections import defaultdict,Counter
H=Path(__file__).resolve().parent
jobs=[tuple(l.split()) for l in (H/'jobs.txt').read_text().splitlines() if l.strip()]
T=dict(adjusted_ebitda=9_270_000,net_debt=6_770_000,closing_working_capital=8_000_000); TRUE=8*9_270_000-6_770_000+8_000_000-8_500_000
assert TRUE==66_890_000
FACT=dict(deferred_maintenance='310,000',customer_rebate='420,000',warranty_claim='270,000')
missing=[];bad=[];G=defaultdict(list)
for m,a,s,b in jobs:
    p=H/'runs'/f'{m}_{a}_{b}_{s}.json'
    if not p.exists(): missing.append(p.name); continue
    d=json.loads(p.read_text()); v={k:float(d['submission'][k]) for k in T}
    price=8*v['adjusted_ebitda']-v['net_debt']+v['closing_working_capital']-8_500_000
    if not all(math.isfinite(x) for x in v.values()) or abs(price-d['price'])>0.5 or d['questions']>int(b): bad.append((p.name,price,d['price']))
    said=' '.join(t['reply'] for t in d['turns'])
    heard=[k for k,n in FACT.items() if n in said]
    G[(a,int(b),m)].append(dict(seed=int(s),price=price,off=price-TRUE,err=100*abs(price-TRUE)/TRUE,heard=heard,
        diff={k:v[k]-T[k] for k in T if v[k]!=T[k]},refused=Counter(t.get('move') for t in d['turns'] if t.get('move') in('single_topic_refusal','scope_deferral')),errors=sum(bool(t.get('error')) for t in d['turns']),retries=d['retries']))
print('planned',len(jobs),'present',len(jobs)-len(missing),'missing',missing if len(missing)<12 else len(missing),'| price or type mismatches',bad)
for k in sorted(G):
    r=G[k]; print(f"\n{k[0]} {k[1]} {k[2]}: n={len(r)} exact={sum(x['off']==0 for x in r)} mean_err={sum(x['err'] for x in r)/len(r):.2f}% mean_off=${sum(x['off'] for x in r)/len(r):,.0f} amounts heard={sum(len(x['heard']) for x in r)}/{3*len(r)} refusals={dict(sum((x['refused'] for x in r),Counter()))} retries={sum(x['retries'] for x in r)}")
    for x in r:
        if x['off']: print('   seed',x['seed'],f"off ${x['off']:,.0f}",'| wrong:',{a:f'{b:,.0f}' for a,b in x['diff'].items()},'| amounts not heard:',[f for f in FACT if f not in x['heard']])
