#!/usr/bin/env python3
"""Measured structured backup layout using the production CSS; not compiled SPA."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,shutil
root=Path(__file__).resolve().parents[1]/'frontend/src'
css='\n'.join((root/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
source=(root/'components/BackupAdmin.tsx').read_text()
assert '<UiStackedCell primary={p.name}' in source and '<UiDetailList items=' in source
assert "title={tr('Dettaglio backup')} description=" not in source
assert 'p.groups.map(g=>tr(categories[g]||g)).join' not in source
with sync_playwright() as p:
    executable=os.environ.get('XTRAPEC_CHROMIUM') or shutil.which('chromium')
    browser=p.chromium.launch(**({'executable_path':executable} if executable else {}),args=['--no-sandbox']);n=0
    for width in (320,375,768,1024,1440):
      for theme in ('light','dark'):
       for locale in ('it','en'):
        page=browser.new_page(viewport={'width':width,'height':850})
        title='Contenuto del backup' if locale=='it' else 'Backup contents'
        categories=['Utenti, gruppi e fattori di autenticazione','LDAP, SMTP, Graph e Web Push','Regole, rubriche e preferenze'] if locale=='it' else ['Users, groups and authentication factors','LDAP, SMTP, Graph and Web Push','Rules, address books and preferences']
        items=''.join(f'<li>{x}</li>' for x in categories)
        labels=['Nome','Destinazione backup','Pianificazione','Azioni'] if locale=='it' else ['Name','Backup destination','Schedule','Actions']
        head=''.join(f'<th>{x}</th>' for x in labels)
        cells=[f'<div class="ui-stacked-cell"><strong id="primary">Test backup</strong><small class="ui-help-text" id="secondary">Categories: 7</small><details class="ui-disclosure"><summary>{title}</summary><div class="ui-disclosure-body"><ul class="ui-detail-items">{items}</ul></div></details></div>','<div class="ui-stacked-cell"><strong>Storage locale</strong><small>test-profile / long/dedicated/path</small></div>','<div class="ui-stacked-cell"><strong>Every day at 03:00</strong><small>Europe/Rome</small></div>','<button class="btn btn-secondary btn-sm">Azioni</button>']
        row=''.join(f'<td data-label="{label}" data-mobile-cell="{kind}">{cell}</td>' for label,kind,cell in zip(labels,['primary','field','field','action'],cells))
        page.set_content(f'''<html lang="{locale}" data-theme="{theme}"><style>{css}</style><main class="page-stack"><section class="ui-section"><div class="ui-table-wrap"><table class="ui-responsive-table ui-table-compact ui-table-records"><thead><tr>{head}</tr></thead><tbody><tr>{row}</tr></tbody></table></div></section></main><div class="action-modal-backdrop" hidden id="overlay" style="display:none"><section class="action-modal surface-panel ui-section-stack ui-detail-dialog" role="dialog" aria-modal="true" aria-label="Details"><div class="panel-head"><h2>Details</h2><button class="icon-button">x</button></div><dl class="ui-detail-list"><div><dt>Status</dt><dd><span class="ui-health-status" data-state="online">Completed</span></dd></div><div><dt>Destination</dt><dd>Local storage</dd></div><div class="ui-detail-wide"><dt>{title}</dt><dd><ul class="ui-detail-items">{items}</ul></dd></div><div class="ui-detail-wide"><dt>SHA-256</dt><dd>{'abc12345'*8}</dd></div></dl><div class="ui-action-bar"><button class="btn btn-primary">Close</button></div></section></div></html>''')
        assert page.locator('#secondary').evaluate('(e)=>e.getBoundingClientRect().top >= document.querySelector("#primary").getBoundingClientRect().bottom+3'),(width,theme,locale)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,locale,'table')
        page.locator('summary').click();assert page.locator('.ui-disclosure-body').is_visible()
        assert page.locator('.ui-table-wrap').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(width,theme,locale,'table expand')
        page.locator('#overlay').evaluate('e=>{e.hidden=false;e.style.display="flex"}')
        assert page.locator('.action-modal').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(width,theme,locale,'dialog overflow')
        cols=page.locator('.ui-detail-list').evaluate('e=>getComputedStyle(e).gridTemplateColumns.split(" ").length')
        assert cols==(1 if width<=660 else 2),(width,cols)
        assert page.locator('.ui-detail-list dd').count()==4
        assert page.locator('.ui-detail-list dd').last.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        page.close();n+=1
    browser.close();print(f'PASS {n} structured backup plan/detail CSS fixtures (not compiled SPA)')
