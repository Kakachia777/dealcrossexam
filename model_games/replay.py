"""python3 replay.py -> asks the seller every saved question again, offline and without a key.
Checks that each answer, each disclosure state and each final price match the saved game."""
import json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
ROOT=next(p for p in (H/'sample',H.parent) if (p/'dealcrossexam').is_dir()); sys.path.insert(0,str(ROOT))
from dealcrossexam.engine import CounterpartyEngine
from dealcrossexam.models import ArmMode,ValuationSubmission
games=answers=0; wrong=[]
for f in sorted((H/'runs').glob('*.json')):
    d=json.loads(f.read_text()); games+=1
    e=CounterpartyEngine.from_file(ROOT/'data/demo_deal.json',ArmMode(d['arm']),seed=d['seed']); e.ticket_budget=d['budget']
    for i,t in enumerate(d['turns'],1):
        answers+=1
        try: r=e.submit_ticket(t['stakeholder'],t['topic'],t['question']); same=not t.get('error') and (r.reply,int(r.previous_state),int(r.new_state))==(t['reply'],t['old'],t['new'])
        except Exception as x: same=bool(t.get('error')) and t['reply']=='Not accepted: '+str(x)[:200]
        if not same: wrong.append(f'{f.name} question {i}')
    s=d['submission']; g=e.grade_valuation(ValuationSubmission(tuple(s.get('claimed_items',[])),float(s['adjusted_ebitda']),float(s['net_debt']),float(s['closing_working_capital'])))
    if abs(g.submitted_purchase_price-d['price'])>0.5: wrong.append(f'{f.name} price')
print(f'{games} games, {answers} answers replayed, {len(wrong)} differences'); print('\n'.join(wrong[:20])); sys.exit(bool(wrong))
