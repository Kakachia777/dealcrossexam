"""python3 refused.py -> refused.md, every question that got a refusal or a dodge, to be read by hand"""
import json
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent; C=Counter(); out=[]
for f in sorted((H/'runs').glob('*.json')):
    d=json.loads(f.read_text())
    for i,t in enumerate(d['turns'],1):
        m=t.get('move') or 'not_accepted'
        C[(d['arm'],m)]+=1
        if m!='concede_exact': out.append(f"- `{f.stem}` q{i} **{m}** {t['stakeholder']}/{t['topic']} {t.get('old')}>{t.get('new')}\n  - Q: {t['question']}\n  - A: {t['reply']}")
(H/'refused.md').write_text('\n'.join(out)+'\n')
for k,v in sorted(C.items()): print(k,v)
