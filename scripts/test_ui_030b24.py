#!/usr/bin/env python3
"""Measured CSS contract for bounded dialog tables and mailbox actions; not full SPA."""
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
                test='Test connessioni' if locale=='it' else 'Test connections'
                disable='Disabilita casella PEC' if locale=='it' else 'Disable PEC mailbox'
                remove='Rimuovi membro' if locale=='it' else 'Remove member'
                page.set_content(f'''<html data-theme="{theme}" lang="{locale}"><style>{css}</style><div class="action-modal-backdrop"><section class="action-modal surface-panel ui-section-stack" role="dialog" aria-modal="true" aria-label="Members"><div class="panel-head"><h2>Example group</h2><div class="ui-action-bar"><button class="btn btn-secondary">{test}</button><button class="btn btn-danger">{disable}</button></div></div><div class="ui-table-wrap" id="wrap"><table class="ui-responsive-table ui-table-compact" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">User</th><th role="columnheader" scope="col">Email</th><th role="columnheader" scope="col">Actions</th></tr></thead><tbody role="rowgroup"><tr role="row"><td role="cell" data-mobile-cell="primary" data-label="User">Test user <small class="ui-help-text">verylongusername1234567890123456789</small></td><td role="cell" data-mobile-cell="field" data-label="Email">verylongcontactnamewithmanycharacters@example.org</td><td role="cell" data-mobile-cell="action" data-label="Actions"><button class="btn btn-danger btn-sm">{remove}</button></td></tr></tbody></table></div></section></div></html>''')
                metrics=page.locator('#wrap').evaluate('e=>({scroll:e.scrollWidth,client:e.clientWidth})')
                assert metrics['scroll']<=metrics['client']+1,(width,theme,locale,metrics)
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,theme,locale)
                assert page.locator('td button').is_visible()
                assert page.locator('.panel-head .btn-danger').is_visible()
                page.close();n+=1
    browser.close();print(f'PASS {n} compact modal table and mailbox action CSS fixtures; not compiled SPA')
