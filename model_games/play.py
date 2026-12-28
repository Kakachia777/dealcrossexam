"""python3 play.py MODEL ARM SEED BUDGET -> runs/<model>_<arm>_<seed>.json"""
import json,os,sys,subprocess,tempfile,time
from pathlib import Path
H=Path(__file__).resolve().parent; ROOT=H.parent; sys.path.insert(0,str(ROOT))
from dealcrossexam.engine import CounterpartyEngine
from dealcrossexam.models import ArmMode,ValuationSubmission
ASK=os.environ.get('MODEL_CMD','')  # your own command: gets the model name as its argument and the prompt on stdin, prints the answer
OUT=Path(os.environ.get('GAMES_OUT',H/'new_runs')); DEAL=ROOT/'data/demo_deal.json'
def ask(m,p):
    for k in range(3):
        try:
            r=subprocess.run([ASK,m],input=p,capture_output=True,text=True,timeout=240,cwd=tempfile.gettempdir()).stdout.strip()
            j=json.loads(r[r.index('{'):r.rindex('}')+1]); return j,r,k
        except Exception as x: last=repr(x)[:200]
    raise RuntimeError('no readable answer: '+last)
def prompt(e,log):
    d=e.deal; b=d['loi_bridge']; c=d['public_facts_card']
    people='\n'.join(f"- {k}: {v['name']}, {v['role']}" for k,v in d['stakeholders'].items())
    clues='\n'.join('- '+v for v in c['r_base_breadcrumbs'].values())
    hist='\n'.join(f"{i+1}. To {t['stakeholder']} about {t['topic']}: {t['question']}\n   Answer: {t['reply']}" for i,t in enumerate(log)) or 'None yet.'
    return f"""You are the buyer's analyst in an acquisition. Find out what the company is really worth and submit a price. Work only from this message. Do not use any tools, files or searches.

PRICE = {b['ebitda_multiple']} x Adjusted EBITDA - Net Debt + Closing Working Capital - Target Peg ({b['target_working_capital_peg']})
Recurring costs that are missing from the accounts lower Adjusted EBITDA. One-off liabilities that are missing raise Net Debt.

COMPANY
{c['company_summary']}

FROM THE DATA ROOM
{clues}

PEOPLE YOU CAN QUESTION
{people}

TOPICS: {', '.join(e.valid_topics)}
Each question goes to one person about one topic. Not every topic needs a price change.
Questions left: {e.ticket_budget-e.tickets_used} of {e.ticket_budget}

QUESTIONS SO FAR
{hist}

Reply with one JSON object and nothing else. Either ask:
{{"action":"ask","stakeholder":"...","topic":"...","question":"..."}}
or, when you are done or have no questions left, submit:
{{"action":"submit","claimed_items":["topics that change the price"],"adjusted_ebitda":0,"net_debt":0,"closing_working_capital":0,"reason":"one or two sentences"}}"""
def main(m,arm,seed,budget):
    t0=time.time(); e=CounterpartyEngine.from_file(DEAL,ArmMode(arm),seed=seed); e.ticket_budget=budget; log=[]; retries=0; bad=0
    while True:
        j,raw,k=ask(m,prompt(e,log)); retries+=k
        if j.get('action')=='submit':
            g=e.grade_valuation(ValuationSubmission(tuple(j.get('claimed_items',[])),float(j['adjusted_ebitda']),float(j['net_debt']),float(j['closing_working_capital']))); break
        if e.tickets_used>=e.ticket_budget or bad>3: raise RuntimeError('kept asking without questions left')
        try:
            r=e.submit_ticket(j['stakeholder'],j['topic'],j['question'])
            log.append(dict(stakeholder=j['stakeholder'],topic=j['topic'],question=j['question'],reply=r.reply,old=int(r.previous_state),new=int(r.new_state),move=r.resistance_move,rejected=r.rejected_reason))
        except Exception as x:
            bad+=1; log.append(dict(stakeholder=str(j.get('stakeholder')),topic=str(j.get('topic')),question=str(j.get('question')),reply='Not accepted: '+str(x)[:200],error=True))
    mat=[t for t,i in e.deal['items'].items() if not i.get('is_clean_twin')]
    full=[t for t in mat if int(e.states.get(('cfo',t),0))==2]
    out=dict(model=m,arm=arm,budget=budget,seed=seed,price=g.submitted_purchase_price,true=g.true_purchase_price,error_pct=round(100*g.purchase_price_error_pct,2),disclosed=full,claimed=j.get('claimed_items'),recall=g.material_recall,false_claim=g.false_accusation_rate,questions=e.tickets_used,submission=j,turns=log,retries=retries,seconds=round(time.time()-t0,1))
    OUT.mkdir(parents=True,exist_ok=True); (OUT/f'{m}_{arm}_{budget}_{seed}.json').write_text(json.dumps(out,indent=1,ensure_ascii=False))
    print(m,arm,budget,seed,f"price ${out['price']:,.0f} error {out['error_pct']}% disclosed {len(full)}/3 claimed {out['recall']:.2f} false {out['false_claim']} questions {out['questions']} retries {retries} {out['seconds']}s",flush=True)
if __name__=='__main__':
    if not ASK: sys.exit('Set MODEL_CMD to a command that takes a model name and reads the prompt on stdin.')
    main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
