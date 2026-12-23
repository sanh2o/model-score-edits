"""Sort every changed number. Reads results/changes.json, writes results/edits.json.
swap: values changed places inside one row or column (a relabelled table). rounding: same number at a coarser precision. slip: ten or a hundred times.
Timing: 'launch' is within 48 hours of the first version with a benchmark table (repositories may still be private then), 'later' is after that.
Said so: the commit title or message mentions results, scores, a benchmark, or a correction."""
import json,re
from collections import Counter
from datetime import datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1]; D=json.loads((R/'results/changes.json').read_text()); t=lambda s:datetime.fromisoformat(s.replace('Z','+00:00'))
SAID=re.compile(r'bench|result|score|eval|metric|correct|\bfix|typo|error|number|adjust|performance|mmlu|swe|gpqa|aime|\bwer\b',re.I)
dec=lambda v:len(repr(v).split('.')[1]) if '.' in repr(v) and not repr(v).endswith('.0') else 0
def kind(c,cells):
    a,b=c[2],c[3]
    for ax in(0,1): # a value that moved to another cell of the same row or column, while another moved in: columns or rows were relabelled
        o=[x for x in cells if x is not c and x[ax]==c[ax]]
        if b in [x[2] for x in o] and a in [x[3] for x in o]: return 'swap'
    p=min(dec(a),dec(b)); 
    if dec(a)!=dec(b) and abs(a-b)<.4999*10**-p: return 'rounding'
    for k in(10,100):
        if a and b and (abs(a/b-k)<.02*k or abs(b/a-k)<.02*k): return 'slip'
    return 'value'
out=[]
for m in D['models']:
    name=re.sub(r'[^a-z0-9]','',m['id'].split('/')[1].lower())
    for c in m['changes']:
        hrs=(t(c['date'])-t(m['first'])).total_seconds()/3600; ks=[kind(x,c['cells']) for x in c['cells']]
        for x,k in zip(c['cells'],ks):
            n=[re.sub(r'[^a-z0-9]','',q) for q in x[:2]]; own=any(len(q)>3 and (q in name or name in q) for y in x[:2] for q in [re.sub(r'[^a-z0-9]','',y.split('/')[-1])]+[re.sub(r'[^a-z0-9]','',y)]) or any(w in ' '.join(x[:2]) for w in('ours','this model'))
            out.append(dict(model=m['id'],date=c['date'],sha=c['sha'],before=c['before'],hours=round(hrs,1),when='launch' if hrs<=48 else 'later',title=c['title'],said=bool(SAID.search(c['title']+' '+c['message'])),kind=k,own=own,row=x[0],col=x[1],a=x[2],b=x[3]))
(R/'results/edits.json').write_text(json.dumps(out,indent=0)); n=len(D['models']); print(n,'models with tables; numbers changed',len(out),Counter((e['when'],e['kind']) for e in out))
M=lambda f:sorted({e['model'] for e in out if f(e)}); real=lambda e:e['kind']=='value'
for nm,f in (('any',lambda e:1),('real',real),('real later',lambda e:real(e) and e['when']=='later'),('real later own',lambda e:real(e) and e['when']=='later' and e['own']),('real later unsaid',lambda e:real(e) and e['when']=='later' and not e['said'])): print(nm,len(M(f)),f'{len(M(f))/n:.1%}')
