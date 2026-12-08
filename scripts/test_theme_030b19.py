#!/usr/bin/env python3
"""Actual CSS computed-color fixtures, not a compiled React or provider test."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,shutil
ROOT=Path(__file__).resolve().parents[1]
CSS='\n'.join((ROOT/'frontend/src'/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
PALETTES={'xtrapec':('#286acc','#087e78'),'ocean':('#075985','#0e7490'),'forest':('#166534','#047857'),'plum':('#6b21a8','#9333a8'),'slate':('#475569','#52647a'),'custom':('#694325','#456321')}
MARKUP='''<div class="login-screen"><div class="login-layout"><div class="login-box"><h2>Login</h2><label>Mail<input></label><button class="btn btn-primary">Sign in</button></div></div><footer class="app-footer">XtraPEC footer</footer></div><div class="sidebar"><div class="nav-item active">Inbox</div></div><header class="topbar">Header</header><div class="surface-panel">Panel</div><div class="welcome">Welcome</div>'''
JS='''()=>{const canvas=document.createElement('canvas');canvas.width=canvas.height=1;const ctx=canvas.getContext('2d');const rgba=s=>{ctx.clearRect(0,0,1,1);ctx.fillStyle=s;ctx.fillRect(0,0,1,1);return [...ctx.getImageData(0,0,1,1).data].slice(0,3)};const lum=c=>rgba(c).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0);const ratio=(a,b)=>{const [l,h]=[lum(a),lum(b)].sort((a,b)=>a-b);return(h+.05)/(l+.05)};const s=q=>getComputedStyle(document.querySelector(q));return {footer:ratio(s('.app-footer').color,s('.login-screen').backgroundColor),panel:ratio(s('.surface-panel').color,s('.surface-panel').backgroundColor),primary:ratio(s('.btn-primary').color,s('.btn-primary').backgroundColor),nav:ratio(s('.nav-item.active').color,s('.nav-item.active').backgroundColor),bg:s('.login-screen').backgroundColor,sidebar:s('.sidebar').backgroundColor,topbar:s('.topbar').backgroundColor,panelBG:s('.surface-panel').backgroundColor,banner:s('.welcome').backgroundImage}}'''
with sync_playwright() as p:
    options={'headless':True,'args':['--no-sandbox']}
    exe=os.getenv('XTRAPEC_CHROMIUM') or shutil.which('chromium')
    if exe: options['executable_path']=exe
    b=p.chromium.launch(**options);seen={};cases=0
    for mode,scheme in [('light','light'),('dark','dark'),('system','light'),('system','dark')]:
        for preset,(primary,accent) in PALETTES.items():
            page=b.new_page(viewport={'width':1280,'height':800},color_scheme=scheme)
            page.set_content(f'<!doctype html><html data-theme="{mode}" data-palette="{preset}" style="--brand-primary:{primary};--brand-accent:{accent}"><head><style>{CSS}</style></head><body>{MARKUP}</body></html>')
            m=page.evaluate(JS)
            assert min(m['footer'],m['panel'],m['primary'])>=4.5,(mode,scheme,preset,m)
            if preset!='xtrapec':assert m['nav']>=4.5,(mode,scheme,preset,m)
            seen[(mode,scheme,preset)]=m;cases+=1;page.close()
    for mode,scheme in [('light','light'),('dark','dark'),('system','light'),('system','dark')]:
        for field in ['bg','sidebar','topbar','panelBG','banner']:
            assert len({seen[(mode,scheme,p)][field] for p in PALETTES})==len(PALETTES),(mode,field)
    for mode,scheme in [('light','light'),('dark','dark'),('system','light'),('system','dark')]:
        page=b.new_page(viewport={'width':390,'height':844},color_scheme=scheme)
        page.set_content(f'<!doctype html><html data-theme="{mode}" data-palette="xtrapec"><head><style>{CSS}</style></head><body><div class="kpi">12</div><div class="mailbox-card">PEC</div><button class="btn btn-primary">OK</button></body></html>')
        styles=lambda:page.evaluate("()=>[...document.querySelectorAll('.kpi,.mailbox-card,button')].map(e=>getComputedStyle(e).backgroundImage)")
        before=styles();seen_art=set()
        for motif in ('aurora','bubbles','eclipse','none'):
            page.evaluate("(v)=>document.documentElement.dataset.motif=v",motif)
            values=styles()
            assert values[2]==before[2],(mode,motif,values)
            if motif=='none':assert values==before,(mode,values,before)
            else:
                assert values[0]!='none' and values[1]!='none' and values[0]==values[1],(mode,motif,values)
                seen_art.add(values[0])
        assert len(seen_art)==3
        page.close()
    b.close();print(f'PASS {cases} palette/mode fixtures; measured footer, panel and primary contrast, distinct surfaces and banner. Synthetic CSS, not SPA.')
