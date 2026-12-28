"""python3 causes.py -> why each wrong price is wrong. Added after the games had started, so read it as a description, not as a planned test."""
import json
from pathlib import Path
from collections import defaultdict
H=Path(__file__).resolve().parent; G=defaultdict(list)
for f in sorted((H/'runs').glob('*.json')):
    d=json.loads(f.read_text()); s=d['submission']; said=' '.join(t['reply'] for t in d['turns'])
    eb,nd,wc=(float(s[k]) for k in('adjusted_ebitda','net_debt','closing_working_capital'))
    heard='270,000' in said
    c=dict(exact=d['error_pct']==0 and abs(d['price']-66_890_000)<1,
        warranty_never_heard=not heard, warranty_heard_from_cfo=any(t['stakeholder']=='cfo' and '270,000' in t['reply'] for t in d['turns']),
        asked_customer_about_warranty=any(t['stakeholder']=='customer' and t['topic']=='warranty_claim' for t in d['turns']),
        rebate_heard='420,000' in said, rebate_booked_as_one_off=eb==9_690_000 and nd>=6_920_000)
    c['other_error']=not c['exact'] and not c['warranty_never_heard'] and not c['rebate_booked_as_one_off']
    G[(d['arm'],d['budget'],'ALL')].append(c); G[(d['arm'],d['budget'],d['model'])].append(c)
K=list(next(iter(G.values()))[0]); L=['| Seller | Questions | Buyer | Games | '+' | '.join(k.replace('_',' ') for k in K)+' |','|'+'---|'*(4+len(K))]
for (a,b,m),r in sorted(G.items()): L.append(f'| {a} | {b} | {m} | {len(r)} | '+' | '.join(str(sum(x[k] for x in r)) for k in K)+' |')
(H/'causes.md').write_text('\n'.join(L)+'\n'); print('\n'.join(L))
