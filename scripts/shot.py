"""Look at the page on a wide and a narrow screen and report browser errors. usage: shot.py OUT_DIR"""
import subprocess,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
W=Path(__file__).resolve().parents[1]/'web'; O=Path(sys.argv[1]); s=subprocess.Popen([sys.executable,'-m','http.server','8879','--bind','127.0.0.1','-d',str(W)],stdout=-3,stderr=-3); time.sleep(.8)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(); err=[]
        for n,w,dark in (('wide',1200,0),('phone',390,1)):
            g=b.new_page(viewport=dict(width=w,height=900),color_scheme='dark' if dark else 'light'); g.on('console',lambda m:err.append(m.text) if m.type=='error' else 0); g.on('pageerror',lambda e:err.append(str(e))); g.goto('http://127.0.0.1:8879/'); g.wait_for_selector('body[data-ready]',timeout=9000); g.screenshot(path=str(O/f'{n}.png'),full_page=True); print(n,'overflow',g.evaluate('document.documentElement.scrollWidth-innerWidth'),g.inner_text('h1'))

        print('errors',err)
finally: s.terminate()
