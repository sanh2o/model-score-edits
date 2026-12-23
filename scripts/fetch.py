"""Every version of the model card (README.md) for the most-liked open text models on Hugging Face. Public endpoints only, resumable.
Stays under half of the published limits. Gated or missing cards are counted, not worked around. usage: fetch.py [N]"""
import gzip,hashlib,json,sys,time,urllib.error,urllib.parse,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'raw'; (R/'cards').mkdir(parents=True,exist_ok=True); N=int(sys.argv[1]) if len(sys.argv)>1 else 600; last={'api':0,'file':0}; GAP={'api':1.3,'file':.25}
def get(u,k):
    for t in range(5):
        time.sleep(max(0,last[k]+GAP[k]-time.time())); last[k]=time.time()
        try: q=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research script'}),timeout=40); return q.read(),q.headers
        except urllib.error.HTTPError as e:
            if e.code in(401,403,404): return None,e.code
            time.sleep(60 if e.code==429 else 5*(t+1))
        except OSError: time.sleep(5*(t+1))
    return None,'failed'
L=R/'models.json'
if not L.exists():
    out=[]
    for tag in ('text-generation','image-text-to-text'):
        u='https://huggingface.co/api/models?'+urllib.parse.urlencode(dict(pipeline_tag=tag,sort='likes',direction=-1,limit=1000,full='true')); d=json.loads(get(u,'api')[0]); print(tag,len(d))
        for m in d:
            g=m.get('tags',[]); out.append(dict(id=m['id'],likes=m['likes'],downloads=m.get('downloads'),gated=bool(m.get('gated')),created=m['createdAt'],derived=any(x.startswith(('base_model:quantized','base_model:merge')) for x in g) or 'gguf' in m['id'].lower()))
    L.write_text(json.dumps(sorted(out,key=lambda m:-m['likes'])))
M=[m for m in json.loads(L.read_text()) if not m['derived']][:N]; print(len(M),'models',sum(m['gated'] for m in M),'gated',flush=True)
for n,m in enumerate(M):
    f=R/'cards'/(m['id'].replace('/','__')+'.json.gz')
    if f.exists(): continue
    u=f"https://huggingface.co/api/models/{m['id']}/commits/main?limit=100"; C=[]; note=None
    while u and len(C)<400:
        b,h=get(u,'api')
        if b is None: note=h; break
        C+=json.loads(b); x=h.get('Link') or ''; u=x[x.find('<')+1:x.find('>')] if 'rel="next"' in x else None
    V=[]; T={}
    if note is None:
        for c in reversed(C):
            b,h=get(f"https://huggingface.co/{m['id']}/raw/{c['id']}/README.md",'file')
            if b is None:
                if h in(401,403,'failed'): note=h; break
                continue
            k=hashlib.sha1(b).hexdigest()[:12]
            if V and V[-1]['card']==k: continue
            T[k]=b.decode('utf8','replace'); V.append(dict(card=k,sha=c['id'],date=c['date'],title=c['title'],message=c.get('message','')[:400]))
    f.write_bytes(gzip.compress(json.dumps(dict(model=m,note=note,commits=len(C),truncated=bool(u and len(C)>=400),versions=V,cards=T)).encode()))
    if n%20==0 or n<6: print(time.strftime('%H:%M'),n,m['id'],'commits',len(C),'card versions',len(V),note or '',flush=True)
