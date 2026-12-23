"""Find benchmark numbers that changed in place: same row label and same column label in consecutive versions of a card, different number.
Tables are Markdown pipe tables and HTML tables. A table counts as a benchmark table if its text names a known benchmark."""
import glob,gzip,html,json,re,sys
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[1]
BENCH=re.compile(r'\b(\w*bench\w*|\w*vqa\w*|video-?mme\w*|slake|intelligence index|mmlu|gpqa|gsm-?8k|math(?:-?500|-?vista|-?verse|-?vision)?|aime|human-?eval\+?|mbpp|hellaswag|arc[- ]?(?:c|e|challenge|easy|agi)|winogrande|truthfulqa|bbh|big-?bench|ifeval|livecodebench|swe-?bench|mt-?bench|c-?eval|cmmlu|agieval|triviaqa|boolq|piqa|squad|drop|mmmu|chartqa|docvqa|ocrbench|textvqa|mmbench|aider|terminal-?bench|tau-?bench|τ-?bench|bfcl|humanity|hle|alpacaeval|arena-?hard|simpleqa|musr|mgsm|medqa|pubmedqa|ruler|browsecomp|perplexity)\b',re.I)
NOT=re.compile(r'\b(kl|param\w*|size|memory|vram|speed|latency|tokens?|tok/s|throughput|price|cost|context|length|downloads?|layers?|gb|ms|seconds?|time|date|year|temperature|top[-_ ]?p|epochs?|batch|learning rate)\b',re.I) # columns that are not scores
TAG=re.compile(r'<[^>]+>'); clean=lambda s:re.sub(r'\s+',' ',html.unescape(TAG.sub(' ',re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',s)))).replace('*','').replace('`','').replace('_',' ').replace('\\','').strip(' :').strip()
NUM=re.compile(r'^[~≈]?\s*(-?\d+(?:\.\d+)?)\s*%?(?:\s*(?:±|\+/-|\(|/|†|‡|[*#^]).*)?$')
num=lambda s:float(m.group(1)) if (m:=NUM.match(s.replace(',',''))) else None
def tables(t):
    cur=[]; out=[]; code=False
    for l in t.split('\n')+['']:
        if l.strip().startswith('```'): code=not code
        if not code and l.count('|')>=2:
            c=re.split(r'(?<!\\)\|',l.strip().strip('|')); cur.append([clean(x) for x in c])
        else:
            if len(cur)>2 and all(re.fullmatch(r'[-: ]*',x) for x in cur[1]): out.append([cur[0]]+cur[2:])
            cur=[]
    for h in re.findall(r'<table.*?</table>',t,re.S|re.I):
        g=[]; span={}
        for r,row in enumerate(re.findall(r'<tr.*?(?=<tr|</table>)',h,re.S|re.I)):
            o=[]; 
            for a,x in re.findall(r'<t[dh]([^>]*)>(.*?)(?=<t[dh][\s>]|</tr>|$)',row,re.S|re.I):
                while (r,len(o)) in span: o.append(span[(r,len(o))])
                cs=int((re.search(r'colspan\s*=\s*["\']?(\d+)',a) or [0,1])[1]); rs=int((re.search(r'rowspan\s*=\s*["\']?(\d+)',a) or [0,1])[1]); v=clean(x)
                for _ in range(min(cs,40)):
                    for q in range(1,min(rs,60)): span[(r+q,len(o))]=v
                    o.append(v)
            while (r,len(o)) in span: o.append(span[(r,len(o))])
            g.append(o)
        if len(g)>1: out.append(g)
    return out
def cells(t,deep=False):
    """(row label, column label) -> number, for benchmark tables. Labels that occur twice are dropped: they cannot be told apart."""
    o={}; dup=set()
    for g in tables(t):
        if not BENCH.search(' '.join(' '.join(r) for r in g)): continue
        head=list(g[0]); start=1
        while deep and start<min(len(g),4) and all(num(x) is None for x in g[start]) and len({x for x in g[start] if x})>1: # header over several rows
            head=[' '.join(dict.fromkeys(q for q in (h,x) if q)) for h,x in zip(head,g[start])] if len(g[start])==len(head) else head; start+=1
        for r in g[start:]:
            lab=[]; 
            for x in r:
                if num(x) is None and x not in('','-','–','—','N/A'): lab.append(x)
                else: break
            if not lab: continue
            for j,x in enumerate(r):
                v=num(x)
                if v is None or j>=len(head) or not head[j]: continue
                k=(' / '.join(lab).lower(),head[j].lower())
                if NOT.search(k[0]) or NOT.search(k[1]): continue
                if k in o or k in dup: dup.add(k); o.pop(k,None)
                else: o[k]=v
    return o
if __name__=='__main__':
    rows=[]; why=Counter()
    for f in sorted(glob.glob(str(R/'raw/cards/*.gz'))):
        d=json.loads(gzip.decompress(Path(f).read_bytes())); m=d['model']
        if d['note'] is not None: why[f"no access ({d['note']})"]+=1; continue
        if not d['versions']: why['no card']+=1; continue
        C={k:cells(t) for k,t in d['cards'].items()}; C2={k:cells(t,True) for k,t in d['cards'].items()}; V=d['versions']; first=next((i for i,v in enumerate(V) if C[v['card']] or C2[v['card']]),None)
        if first is None: why['no benchmark table']+=1; continue
        why['has benchmark table']+=1; ch=[]
        for a,b in zip(V[first:],V[first+1:]):
            A,B=C[a['card']],C[b['card']]; dif=[(k,A[k],B[k]) for k in A if k in B and A[k]!=B[k]]; A2,B2=C2[a['card']],C2[b['card']]; have={(k[0],x,y) for k,x,y in dif}; dif+=[(k,A2[k],B2[k]) for k in A2 if k in B2 and A2[k]!=B2[k] and (k[0],A2[k],B2[k]) not in have]; # tables with a one-row and a many-row header
            kept=sum(k in B for k in A)
            if dif: ch.append(dict(sha=b['sha'],before=a['sha'],date=b['date'],title=b['title'],message=b['message'],n=len(dif),kept=kept,cells=[(k[0],k[1],x,y) for k,x,y in dif][:400]))
        rows.append(dict(id=m['id'],likes=m['likes'],versions=len(V)-first,first=V[first]['date'],cells=len(C[V[first]['card']]),last=len(C[V[-1]['card']]),changes=ch))
    print(dict(why)); n=len(rows); c=[r for r in rows if r['changes']]; print(n,'with tables;',len(c),'changed a number in place')
    (R/'results/changes.json').write_text(json.dumps(dict(counts=why,models=rows),indent=0))
    for r in c: print(r['id'],[(x['date'][:10],x['title'][:50],f"{x['n']}/{x['kept']}",[(q[0][:28],q[1][:28],q[2],q[3]) for q in x['cells'][:2]]) for x in r['changes'][:3]])
