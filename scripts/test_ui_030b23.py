#!/usr/bin/env python3
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path(__file__).resolve().parents[1]/'frontend/src'
css='\n'.join((root/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('XTRAPEC_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']);n=0
    for width in (320,375,768,1024,1440):
        for theme in ('light','dark'):
            for locale in ('it','en'):
                page=browser.new_page(viewport={'width':width,'height':900})
                label='Server LDAP' if locale=='it' else 'LDAP server'
                page.set_content(f'''<html data-theme="{theme}" lang="{locale}"><style>{css}</style><main class="content"><div class="page-stack"><section class="surface-panel ui-panel"><div class="ui-grid-two"><div class="field ui-field"><div class="ui-field-label"><label for="with">{label}</label><button class="ui-help-trigger" type="button">i</button></div><input id="with"/></div><label class="field ui-field"><span>Username</span><input id="without"/></label></div></section><div class="surface-panel table-panel"><div class="toolbar"><input id="search" placeholder="Search"/></div><div class="table-wrap" id="results"><table class="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader">Name</th></tr></thead><tbody role="rowgroup"><tr role="row" id="record"><td role="cell" data-mobile-cell="primary" data-label="Name">Example</td></tr></tbody></table></div></div><div><button class="btn btn-secondary btn-sm ui-recipient-suggestion" id="suggest">Example – verylongcontactname@example.org</button></div></div></main></html>''')
                a=page.locator('#with').bounding_box();b=page.locator('#without').bounding_box()
                if width>768:assert abs(a['y']-b['y'])<=1,(width,a,b)
                else:assert b['y']>=a['y']+a['height'],(width,a,b)
                gap=page.locator('#record').bounding_box()['y']-page.locator('.toolbar').bounding_box()['y']-page.locator('.toolbar').bounding_box()['height']
                if width<=768:assert gap>=15.99,(width,gap)
                assert page.locator('#suggest').evaluate('e=>getComputedStyle(e).textAlign')=='left'
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,locale,theme)
                page.close();n+=1
    browser.close();print(f'PASS {n} mixed label/helper, mobile table gap and suggestion CSS fixtures; not compiled SPA')
