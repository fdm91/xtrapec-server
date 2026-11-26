#!/usr/bin/env python3
"""Computed Chromium layout of the shared sidebar search result primitive, not compiled SPA."""
from pathlib import Path
from html import escape
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'frontend/src'
css='\n'.join((root/f).read_text() for f in ('styles.css','styles/tokens.css','styles/components.css'))
cases={'it':[('Firme assegnate','Amministrazione · Permessi composizione'),('Firme personali','Amministrazione · Permessi composizione'),('Confermo eliminazione e riassegnazioni','Utenti e gruppi · Elenco utenti'),('Mostra in Panoramica, In arrivo e Inviate','Caselle PEC · Preferenze personali della casella')],'en':[('Assigned signatures','Administration · Composition permissions'),('Personal signatures','Administration · Composition permissions'),('Confirm deletion and reassignment','Users and groups · User list'),('Show in Overview, Inbox and Sent','PEC mailboxes · Personal mailbox preferences')]}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('XTRAPEC_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    n=0
    for w in (320,360,375,390,412,768,1024,1920):
        for locale,labels in cases.items():
            for theme in ('light','dark'):
                page=browser.new_page(viewport={'width':w,'height':780},color_scheme=theme)
                results=''.join(f'<button class="ui-navigation-result"><span><strong>{escape(a)}</strong><small>{escape(b)}</small></span></button>' for a,b in labels*4)
                page.set_content(f'<html lang="{locale}" data-theme="{theme}"><style>{css}</style><body><aside class="sidebar sidebar-open"><div class="sidebar-group ui-navigation-search"><div class="ui-navigation-results">{results}</div></div></aside></body></html>')
                bounds=page.locator('.ui-navigation-result').evaluate_all('xs=>xs.map(x=>{const b=x.getBoundingClientRect(),c=x.firstElementChild.getBoundingClientRect();return {top:b.top,bottom:b.bottom,width:b.width,height:b.height,contentTop:c.top,contentBottom:c.bottom,scroll:x.scrollWidth,client:x.clientWidth}})')
                for i,b in enumerate(bounds):
                    assert b['height']>=44 and b['contentTop']>=b['top'] and b['contentBottom']<=b['bottom'] and b['scroll']<=b['client']+1,(w,locale,theme,b)
                    if i:assert b['top']-bounds[i-1]['bottom']>=7.9,(w,locale,theme,b)
                assert page.locator('.ui-navigation-results').evaluate('x=>x.scrollHeight>x.clientHeight && x.scrollWidth<=x.clientWidth+1')
                page.close();n+=1
    browser.close();print(f'PASS: {n} scenarios, {n*16} results, min 44px, gap >=8px, no clipping/overlap; scrolling bounded.')
