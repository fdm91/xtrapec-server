#!/usr/bin/env python3
"""Computed CSS contract, isolated synthetic fixtures, not compiled SPA."""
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
        search='Cerca utenti' if locale=='it' else 'Search users';remove='Elimina tutte' if locale=='it' else 'Dismiss all'
        page.set_content(f'''<html data-theme="{theme}" lang="{locale}"><style>{css}</style><main class="page-stack ui-section-stack"><section class="surface-panel ui-panel"><div class="ui-grid-two"><label class="field ui-field"><span>{search}</span><span class="search-box" id="a"><svg width="17" height="17"/><input type="search" placeholder="Example"/></span></label></div></section><section class="surface-panel ui-panel"><div class="ui-grid-two"><label class="field ui-field"><span>Groups</span><span class="search-box" id="b"><svg width="17" height="17"/><input type="search" placeholder="Example"/></span></label></div></section><article class="mailbox-card mailbox-disabled selected-card" id="box"><span class="sync-indicator">Disabled</span></article><div class="notification-shell"><div class="notification-popover"><div class="panel-head"><h3>Notifications</h3><div class="ui-notification-toolbar"><button class="btn btn-secondary btn-sm">{remove}</button></div></div><div class="ui-notification-list"><div class="ui-notification-row unread"><button class="notification-item"><strong>Very long sample notification text with no actual PEC data</strong></button><button class="icon-button" aria-label="Dismiss">×</button></div></div><nav class="pagination"><span class="pagination-summary">126–150 / 650</span><div class="pagination-pages">{''.join('<button>26</button>' for _ in range(9))}</div></nav></div></div><footer class="app-footer"><span>Developed by FDM91</span><a class="footer-donation" href="#example">Donate me</a></footer></main></html>''')
        styles=page.evaluate('''()=>{const metrics=e=>{const s=getComputedStyle(e);return [e.getBoundingClientRect().width,e.getBoundingClientRect().height,s.backgroundColor,s.borderColor,s.borderRadius,s.paddingLeft]};return [metrics(document.querySelector('#a')),metrics(document.querySelector('#b')),getComputedStyle(document.querySelector('#box')).borderColor,getComputedStyle(document.querySelector('#box .sync-indicator')).color,getComputedStyle(document.querySelector('.mailbox-card')).getPropertyValue('--ui-status-warning').trim()]}''')
        assert styles[0]==styles[1],(width,theme,styles)
        assert styles[2]==styles[3],(width,theme,styles)
        assert styles[2] not in ('rgb(16, 197, 172)','rgb(0, 0, 0)'),styles
        assert page.locator('.ui-notification-row > button').count()==2
        assert page.locator('.ui-notification-row').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(width,theme)
        assert page.locator('.notification-popover').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(width,theme)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,locale)
        page.close();n+=1
    browser.close();print(f'PASS {n} search, disabled mailbox, notification and footer CSS fixtures (not SPA)')
