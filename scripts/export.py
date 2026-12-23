"""Everything the page shows: results/changes.json + results/edits.json + config/verdicts.json -> web/data/study.json"""
import json,re
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[1]; J=lambda p:json.loads((R/p).read_text()); D,E,V=J('results/changes.json'),J('results/edits.json'),J('config/verdicts.json'); real=[e for e in E if e['kind']=='value']; late=[e for e in real if e['when']=='later']; A={e['model'] for e in real if e['when']=='launch'}; B={e['model'] for e in late}; assert B==set(V)
rows=[]
for m in sorted(B):
    ev=[e for e in late if e['model']==m]; q=re.search(r'from (\d+\.\d+) to (\d+\.\d+)',V[m][2]); f=next((e for e in ev if q and (e['a'],e['b'])==(float(q[1]),float(q[2]))),ev[0]); rows.append(dict(model=m,date=f['date'][:10],days=round(f['hours']/24),url=f"https://huggingface.co/{m}/commit/{f['sha']}",title=f['title'],n=len(ev),whose=V[m][0],way=V[m][1],what=V[m][2],said=V[m][3]))
bins=[(0,6,'Within 6 hours'),(6,24,'6 to 24 hours'),(24,48,'1 to 2 days'),(48,24*7,'2 to 7 days'),(24*7,1e9,'After a week')]
mm=[m for m in D['models']]; ev=[(m['id'],c['date']) for m in mm for c in m['changes']]
out=dict(asked=600,no_access=D['counts'].get('no access (401)',0),no_table=D['counts']['no benchmark table'],tables=len(mm),any=len({e['model'] for e in E}),real=len(A|B),launch_only=len(A-B),both=len(A&B),later=len(B),bins=[[n,sum(a<=e['hours']<b for e in real)] for a,b,n in bins],numbers=len(real),kinds=Counter(e['kind'] for e in E),rows=rows,own=Counter(r['way'] for r in rows if r['whose']=='own'),quiet=sum(r['said']==0 for r in rows),partly=sum(r['said']==.5 for r in rows),collected='22 and 23 December 2026')
(R/'web/data/study.json').write_text(json.dumps(out,separators=(',',':'))+'\n'); print({k:v for k,v in out.items() if k!='rows'})
