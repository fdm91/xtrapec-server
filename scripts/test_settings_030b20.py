#!/usr/bin/env python3
"""Computed CSS + native disclosure fixture; not the compiled React app."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'frontend/src'
css='\n'.join((root/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('XTRAPEC_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    n=0
    for width in (320,375,768,1440):
        for mode in ('light','dark'):
            page=b.new_page(viewport={'width':width,'height':800});page.set_content(f'''<html data-theme="{mode}"><style>{css}</style><div class="page-stack"><details class="ui-disclosure" id="ldap"><summary>LDAP</summary><div class="ui-disclosure-body"><section class="ui-embedded-panel"><label class="field"><span>Host</span><input value="ldap.example.org"></label><button class="btn btn-primary">Save</button></section></div></details><details class="ui-disclosure"><summary>Profile</summary><div class="ui-disclosure-body"><section class="ui-embedded-panel"><label class="field"><span>Language</span><select><option>Italiano</option></select></label></section></div></details></div></html>''')
            assert not page.locator('#ldap input').is_visible();page.locator('#ldap summary').click();assert page.locator('#ldap input').is_visible()
            r=page.locator('#ldap .ui-embedded-panel').evaluate('e=>{const s=getComputedStyle(e),p=getComputedStyle(e.parentElement);return [s.borderLeftWidth,s.paddingLeft,p.paddingLeft,e.getBoundingClientRect().width,e.parentElement.getBoundingClientRect().width]}')
            assert r[0]=='0px' and r[1]=='0px' and r[2] in ('16px','24px') and r[3]<r[4],r
            page.locator('#ldap input').fill('new.example.org');page.locator('#ldap summary').click();page.locator('#ldap summary').click();assert page.locator('#ldap input').input_value()=='new.example.org'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.close();n+=1
    b.close();print(f'PASS {n} settings CSS/disclosure fixtures')
