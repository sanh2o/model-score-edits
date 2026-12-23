"""Second detector, sharing no code with scripts/analyse.py: ignore headers, take any table row whose words are identical in two consecutive
versions, with the same number of numbers, and at least one number different. Compares the models it finds after 48 hours with the study's."""
import glob,gzip,json,re,sys
from datetime import datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1]; t=lambda s:datetime.fromisoformat(s.replace('Z','+00:00')); B=re.compile(r'mmlu|gpqa|gsm8k|aime|humaneval|mbpp|swe-?bench|mmmu|livecode|ifeval|bfcl|terminal-?bench|textvqa|docvqa|hellaswag|truthfulqa|mathvista|c-?eval|browsecomp|arc',re.I)
def rows(card):
    o={}; s=re.sub(r'\n(?!\s*\|)',' ',re.sub(r'<tr',r'\n|<tr',card,flags=re.I)); 
    for l in s.split('\n'):
        l=l.strip()
        if not l.startswith('|'): continue
        l=l.split('</tr>')[0]; txt=re.sub(r'\s+',' ',re.sub(r'<[^>]+>|[*`_|]',' ',re.sub(r'\]\([^)]*\)','] ',l))); n=re.findall(r'(?<![\w.-])\d+\.\d+(?![\w.])',txt); w=re.sub(r'\s+',' ',re.sub(r'(?<![\w.-])\d+\.\d+(?![\w.])','#',txt)).strip()
        if n and len(re.sub(r'[^A-Za-z]','',w))>=3: o[w]=None if w in o else n
    return o
late={}; S=json.loads((R/'results/changes.json').read_text()); first={m['id']:m['first'] for m in S['models']}
for f in glob.glob(str(R/'raw/cards/*.gz')):
    d=json.loads(gzip.decompress(Path(f).read_bytes())); i=d['model']['id']
    if i not in first: continue
    prev=None
    for v in d['versions']:
        r=rows(d['cards'][v['card']])
        if prev is not None and (t(v['date'])-t(first[i])).total_seconds()>48*3600:
            for k in r:
                if r[k] and prev.get(k) and len(r[k])==len(prev[k]) and [float(x) for x in r[k]]!=[float(x) for x in prev[k]] and B.search(d['cards'][v['card']]): late.setdefault(i,[]).append((v['date'][:10],v['title'][:40],k[:70],[(a,b) for a,b in zip(prev[k],r[k]) if a!=b][:3]))
        prev=r
mine={r['model'] for r in json.loads((R/'web/data/study.json').read_text())['rows']}; extra=set(late)-mine; print('second detector',len(late),'| in both',len(set(late)&mine),'| only study',len(mine-set(late)),sorted(mine-set(late)),'| only second',len(extra))
if '-v' in sys.argv:
    for i in sorted(extra): print(' ',i,len(late[i]),late[i][:3])
# Everything the second detector finds must be in the study or on this list, read by hand and found not to be a changed score.
OK={'Nanbeige/Nanbeige4.3-33B':'two columns swapped','vikhyatk/moondream2':'rounding','moonshotai/Kimi-VL-A3B-Thinking':'recommended temperature','nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4':'software setting','caveman-so/caveling-2-mini':'relative token figures'}
print('unexplained:',sorted(extra-set(OK))); assert not extra-set(OK); assert len(set(late)&mine)>=10
