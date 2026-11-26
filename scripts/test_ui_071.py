#!/usr/bin/env python3
"""Computed CSS regression on minimal source-derived markup, not the React SPA."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'frontend/src'
CSS='\n'.join((SRC/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
app=(SRC/'App.tsx').read_text();stats=(SRC/'components/UsageStatistics.tsx').read_text();users=(SRC/'components/UsersAdminPage.tsx').read_text();recovery=(SRC/'components/AccountRecovery.tsx').read_text();bulk=(SRC/'components/BulkCampaignSettings.tsx').read_text();sig=(SRC/'components/Signatures.tsx').read_text()
assert app.index('</UiFilterDialog>',app.index('ui-message-toolbar'))<app.index('ui-toolbar-spacer')<app.index("{tr('Nuova PEC')}",app.index('ui-toolbar-spacer'))
assert all(f'<{icon} size={{16}}/>' in app for icon in ('Reply','ReplyAll','Forward'))
assert 'onPointerEnter' in stats and 'onFocus' in stats and 'ui-stat-panel-donut' in stats
assert all(f"action:'{action}'" in users for action in ('reset-password','reset-mfa','deactivate','retire')) and 'proof={recovery.proof}' in users and 'proof={retiring.proof}' in users
assert 'AdminStepUp' not in recovery.replace("'./AdminStepUp'",'') and 'ForcedPasswordChange' in recovery
assert bulk.index('ui-grid-two')<bulk.index('<UiActionBar>') and 'ready&&(forced?' in sig
with sync_playwright() as p:
    executable=os.getenv('XTRAPEC_CHROMIUM')
    browser=p.chromium.launch(headless=True,executable_path=executable,args=['--no-sandbox'] if executable else [])
    page=browser.new_page()
    for width in (320,390,768,1024,1440):
      for theme in ('light','dark'):
       for locale,new,filters in [('it','Nuova PEC','Filtri'),('en','New PEC','Filters')]:
        page.set_viewport_size({'width':width,'height':800})
        page.set_content(f'''<html data-theme="{theme}" lang="{locale}"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{CSS}</style><body><main class="main-area"><section class="surface-panel table-panel"><div class="toolbar ui-message-toolbar"><button class="icon-button soft">↻</button><div class="ui-filter-entry ui-message-filter-shell"><button class="btn btn-secondary btn-sm">{filters} · 0</button></div><div class="ui-toolbar-spacer"></div><button class="btn btn-primary">+ {new}</button></div></section><section class="surface-panel ui-panel"><div class="ui-stat-grid"><div class="ui-stat-panel"></div><div class="ui-stat-panel ui-stat-panel-donut"><h3>Traffic distribution</h3><svg class="ui-stat-donut" viewBox="0 0 120 120"><circle cx="60" cy="60" r="45"/></svg></div><div class="ui-stat-panel"></div></div><div class="ui-embedded-panel"><div class="ui-grid-two"><input type="checkbox"><input type="number" value="30"></div><div class="ui-action-bar"><button class="btn btn-primary">Save</button></div></div></section></main></body></html>''')
        result=page.evaluate('''()=>{const q=s=>document.querySelector(s),r=s=>q(s).getBoundingClientRect(),a=r('.ui-message-toolbar'),b=r('.ui-message-toolbar>.btn-primary'),f=r('.ui-filter-entry'),h=r('.ui-stat-panel-donut h3'),d=r('.ui-stat-donut');return {toolbar:q('.ui-message-toolbar').scrollWidth<=q('.ui-message-toolbar').clientWidth+1,order:f.left<b.left||f.bottom<=b.top, right:a.right-b.right<=32,center:Math.abs((h.left+h.right-d.left-d.right)/2)<1&&getComputedStyle(q('.ui-stat-panel-donut h3')).textAlign==='center',save:r('.ui-action-bar').top>=r('.ui-grid-two').bottom}}''')
        assert all(result.values()),(width,theme,locale,result)
    browser.close()
print('PASS: 20 CSS fixture scenarios, IT/EN, light/dark, widths 320–1440; source-order assertions')
