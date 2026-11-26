#!/usr/bin/env python3
"""Shared filter/header/foot actions CSS regression; not a compiled SPA test."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'frontend/src'
css='\n'.join((root/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
app=(root/'App.tsx').read_text();start=app.index('ui-message-toolbar');end=app.index('bulk-bar',start)
assert app.index('<UiFilterDialog',start,end)<app.index('RefreshCcw',start,end)<app.index('ui-toolbar-spacer',start,end)<app.index("tr('Nuova PEC')",start,end)
for f in ('MailboxPermissions','BulkCampaignsPage','UsersAdminPage','UsageStatistics','Extras','GroupsAdmin','AuditWorkspace'):
    text=(root/'components'/f'{f}.tsx').read_text();assert '<UiFilterDialog' in text,f
assert "title={tr('Destinatari in CCN')} help=" in (root/'components/CompositionAdmin.tsx').read_text()
ldap=(root/'components/IdentityAdmin.tsx').read_text();assert ldap.index('<UiActionBar>')<ldap.index("post('/ldap/test')")<ldap.index("put('/ldap/settings'")<ldap.index("post<{users:number;groups:number;skipped:number}>('/ldap/sync')")
with sync_playwright() as pw:
    b=pw.chromium.launch(headless=True,executable_path=os.getenv('XTRAPEC_CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    page=b.new_page()
    for width in (320,1440):
        for theme,loc,filter_label,title,new,save in [('dark','it','Filtri','Destinatari in CCN','Nuova PEC','Salva'),('light','en','Filters','BCC recipients','New PEC','Save')]:
            page.set_viewport_size({'width':width,'height':850})
            page.set_content(f'''<html data-theme="{theme}" lang="{loc}"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}</style><body><main class="main-area"><div class="surface-panel table-panel"><div class="toolbar ui-message-toolbar"><div class="ui-filter-entry ui-message-filter-shell"><button class="btn btn-secondary btn-sm">{filter_label} · 0</button></div><button class="icon-button soft">↻</button><div class="ui-toolbar-spacer"></div><button class="btn btn-primary">+ {new}</button></div></div><div class="surface-panel ui-panel"><details class="ui-disclosure" open><summary><span id="heading">{title}</span><span class="ui-disclosure-help"><button class="ui-help-trigger" type="button">i</button></span></summary><div class="ui-disclosure-body"><div class="ui-grid-two"><input type="text" value="LDAP"><input type="text" value="TLS"></div><div class="ui-action-bar"><button class="btn btn-secondary">Test LDAP</button><button class="btn btn-primary">{save}</button></div></div></details></div></main></body></html>''')
            result=page.evaluate('''()=>{const q=s=>document.querySelector(s),r=s=>q(s).getBoundingClientRect(),t=r('.ui-message-toolbar'),f=r('.ui-filter-entry'),n=r('.ui-message-toolbar>.btn-primary'),h=r('#heading'),i=r('.ui-disclosure-help'),bar=r('.ui-action-bar'),last=r('.ui-action-bar>.btn-primary');return {overflow:q('.ui-message-toolbar').scrollWidth<=q('.ui-message-toolbar').clientWidth+1,filter:f.left-t.left<35,compose:t.right-n.right<35,help:i.left>=h.right&&i.top<h.bottom&&i.bottom>h.top,save:Math.abs(bar.right-last.right)<2&&bar.top>=r('.ui-grid-two').bottom}}''')
            assert all(result.values()),(width,theme,result)
    b.close()
print('PASS: 4 shared CSS fixture scenarios, desktop/mobile, IT/EN, light/dark; source inventory and order')
