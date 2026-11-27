#!/usr/bin/env python3
"""Mobile record/filter fixtures derived from ALL table declarations, plus real local SW tests.
No real PEC, session, credentials or provider. Not a compiled React E2E test.
"""
import functools, html, json, os, re, subprocess, threading, tempfile
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
PUBLIC=ROOT/'frontend/public'
CSS='\n'.join((ROOT/'frontend/src'/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
ENV={**os.environ,'NODE_PATH':os.environ.get('NODE_PATH') or subprocess.check_output(['npm','root','-g'],text=True).strip()}
TABLES=json.loads(subprocess.check_output(['node','scripts/mobile_table_inventory.cjs','--json'],cwd=ROOT,env=ENV,text=True))
CATALOG=(ROOT/'frontend/src/lib/i18n.ts').read_text()
EN={m[0]:m[1] for m in re.findall(r'^\s*"([^"\n]+)":\s*"([^"\n]*)",?\s*$',CATALOG,re.M)}

def esc(s):return html.escape(str(s),quote=True)
def tr(s,locale):return esc(EN.get(s,s) if locale=='en' else s)

def fixture_table(schema,index,locale):
    cols=schema['columns'];message=schema['message'];heading=[];cells=[]
    for c in cols:
        k,label=c['kind'],c['label'];labelhtml=tr(label,locale)
        head='<input type="checkbox" aria-label="Select all"><span class="ui-mobile-only">'+('Seleziona pagina' if locale=='it' else 'Select page')+'</span>' if k=='select' else labelhtml
        heading.append(f'<th role="columnheader" scope="col" {"data-select-all=true" if k=="select" else ""}>{head}</th>')
        content=''
        if k=='select':content='<input type="checkbox" aria-label="Select PEC">'
        elif message and k=='primary':content='<div class="sender-cell"><span class="sender-avatar">SC</span><div class="sender-text"><strong>Studio InDiritto – Condominio Elios amministrazione@example-very-long-domain.test</strong><small>PEC personale · Operatore non disponibile (storico provider)</small></div></div>'
        elif message and k=='subject':content='<div class="subject-cell"><strong>Comunicazione importante relativa alla gestione del contratto e ai documenti allegati</strong><small>Anteprima della comunicazione certificata con testo lungo, mittente, destinatari e allegati.</small><div class="message-labels"><span class="label-chip" style="background:#ac2445;color:white">Contratti e fatture</span></div></div>'
        elif k=='action':content='<div class="action-group"><button class="btn btn-secondary btn-sm message-action-trigger" type="button"><span>••• '+('Azioni' if locale=='it' else 'Actions')+'</span></button><button class="btn btn-secondary btn-sm" type="button">'+('Dettagli' if locale=='it' else 'Details')+'</button></div>'
        elif label=='Tipo':content='<span class="ui-readonly-pill">'+('Amministratore principale · Amministratore' if locale=='it' else 'Primary administrator · Administrator')+'</span>'
        elif label=='Stato':content='<span class="tag">'+('Importata da IMAP' if locale=='it' else 'Imported from IMAP')+'</span>'
        elif label in ('Data','Data e ora','Controllata il','Scadenza'):content='24 nov 2026, 18:14'
        elif label in ('Policy richiesta','Visualizza in XtraPEC'):content='<select aria-label="Mapping"><option>Posta in arrivo con etichetta</option><option>Posta inviata</option></select>'
        elif label=='Etichetta automatica':content='<label class="ui-checkline"><input type="checkbox" checked> Crea etichetta</label>'
        elif label=='Evento':content='<strong>Modifica preferenze</strong><small class="ui-help-text ui-event-code">user.preferences</small>'
        elif label in ('Email','PEC','Operatore','Destinatari','Destinatario','Utente'):content='amministrazione@example-very-long-company-domain.test'
        elif label=='ID messaggio':content='7a060afe-03e5-43db-9218-1bad4cbd8987'
        elif label=='Quota utilizzata':content='<div class="ui-quota-result"><progress class="ui-quota-meter" value="91" max="100"></progress>91%</div>'
        elif label in ('Allegati','Priorità','#'):content='123'
        else:content='Studio InDiritto – Condominio Elios con denominazione estesa'
        attr='' if k=='select' else f' data-label="{labelhtml}"'
        cells.append(f'<td role="cell" data-mobile-cell="{k}"{attr}>{content}</td>')
    body='<tr role="row">'+''.join(cells)+'</tr>'
    if schema['details']:body+=f'<tr role="row"><td role="cell" data-mobile-cell="detail" colspan="{len(cols)}"><div class="ui-audit-details"><dl><div><dt>ID evento</dt><dd>7a060afe-03e5-43db-9218-1bad4cbd8987</dd></div><div><dt>Data</dt><dd>24 nov 2026 18:14</dd></div></dl></div></td></tr>'
    classes='messages-table ui-responsive-table' if message else 'ui-responsive-table'
    return f'<section class="surface-panel ui-panel" id="table-{index}"><header class="ui-panel-heading"><h2>{esc(Path(schema["file"]).stem)} {index+1}</h2></header><div class="ui-table-wrap"><table class="{classes}" role="table"><thead role="rowgroup"><tr role="row">{"".join(heading)}</tr></thead><tbody role="rowgroup">{body}</tbody></table></div></section>'

def markup(locale):
    f=tr('Filtri',locale);adv=tr('Filtri avanzati',locale);apply=tr('Applica filtri',locale)
    filters=f'''<section class="surface-panel table-panel" id="filter-fixture"><div class="toolbar ui-message-toolbar"><div class="search-box"><input placeholder="Cerca in oggetto, mittente..."></div><button class="icon-button soft" aria-label="Refresh">↻</button><button class="btn btn-primary">{tr('Nuova PEC',locale)}</button></div><div class="ui-responsive-disclosure ui-message-filter-shell" data-open="false"><button class="btn btn-secondary ui-responsive-trigger" aria-expanded="false" onclick="this.parentNode.dataset.open=this.parentNode.dataset.open==='false'?'true':'false';this.setAttribute('aria-expanded',this.parentNode.dataset.open)">{f} · 2</button><div class="ui-responsive-body"><div class="message-filters ui-standard-filters" id="standard"><div class="ui-filter-selects"><label class="field"><span>Casella</span><select><option>PEC personale — denominazione lunga</option></select></label><label class="field"><span>Stato</span><select><option>Da gestire</option></select></label></div><div class="message-filters-dates"><label>Data dal<input type="date"></label><label>Data al<input type="date"></label></div><label class="select-inline">Etichetta<select><option>Tutte le etichette</option></select></label><label class="receipt-toggle"><input type="checkbox"> Mostra le ricevute tecniche in Posta in arrivo</label></div><details class="ui-disclosure ui-message-advanced" id="advanced"><summary>{adv}</summary><div class="ui-disclosure-body"><div class="ui-form-grid"><label class="field"><span>Mittente</span><input value="amministrazione@example.test"></label></div><div class="ui-row-actions"><button class="btn btn-secondary">{tr('Reimposta filtri avanzati',locale)}</button><button class="btn btn-primary">{apply}</button></div></div></details></div></div><nav class="pagination"><label class="pagination-size">{tr('Elementi per pagina',locale)}<select><option>20</option></select></label><span class="pagination-summary">1–20 di 500000</span><div class="pagination-pages"><button>«</button><button>‹</button><span class="pagination-slot"><button>1</button></span><span class="pagination-slot"><button class="current">25000</button></span><span class="pagination-slot"><button>25001</button></span><button>›</button><button>»</button></div></nav></section>'''
    return '<div class="app-shell"><main class="main-area"><header class="topbar"><div class="topbar-left"><button class="icon-button mobile-only" aria-label="Menu">☰</button><div class="breadcrumb">XtraPEC <strong>Utenti e gruppi – Registro audit</strong></div></div><div class="topbar-right"><button class="icon-button" aria-label="Health">↔</button><button class="icon-button" aria-label="Notifications">○</button><button class="top-avatar">A</button></div></header><div class="content"><div class="page-stack">'+filters+''.join(fixture_table(s,i,locale) for i,s in enumerate(TABLES))+'</div><footer class="app-footer"><span>© 2026 XtraPEC</span><span>Versione 0.3.0-beta.17</span><span>Developed by FDM91</span></footer></div></main></div>'

def browser_layout(browser):
    total=0
    page=browser.new_page()
    page.set_default_timeout(5000)
    for locale in os.environ.get('XTRAPEC_TEST_LOCALES','it,en').split(','):
      for theme in os.environ.get('XTRAPEC_TEST_THEMES','light,dark').split(','):
        for width,height in ((320,640),(360,800),(375,812),(390,844),(412,915),(768,1024),(812,375),(1024,768),(1920,1080)):
            page.set_viewport_size({'width':width,'height':height})
            page.set_content(f'<!doctype html><html lang="{locale}" data-theme="{theme}"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style><body>{markup(locale)}</body></html>')
            trigger=page.locator('.ui-responsive-trigger');body=page.locator('.ui-responsive-body')
            if width<=768:
                assert trigger.is_visible() and not body.is_visible(),(locale,theme,width,'mobile filters not collapsed')
                trigger.click();assert body.is_visible()
            else: assert not trigger.is_visible() and body.is_visible(),(locale,theme,width,'desktop filters not visible')
            page.locator('#advanced summary').click()
            result=page.evaluate('''()=>{const r=e=>e.getBoundingClientRect(),s=e=>getComputedStyle(e),q=x=>document.querySelector(x);let errors=[];const mobile=innerWidth<=768;for(const t of document.querySelectorAll('.ui-responsive-table')){const wrap=t.parentElement;if(mobile){if(parseFloat(s(t.querySelector('tbody')).rowGap)<16)errors.push('record gap '+t.closest('section').id);if(s(t).display!=='block'||wrap.scrollWidth>wrap.clientWidth+1)errors.push('table overflow '+t.closest('section').id);for(const row of t.querySelectorAll('tbody tr')){if(s(row).display!=='grid')errors.push('row not card');if(['paddingTop','paddingRight','paddingBottom','paddingLeft'].some(k=>parseFloat(s(row)[k])!==16))errors.push('record padding '+t.closest('section').id);for(const c of row.cells){const a=r(c),b=r(row);if(a.width<0||a.right>b.right+1||a.left<b.left-1||c.scrollWidth>c.clientWidth+1)errors.push('cell overflow '+t.closest('section').id+' '+c.dataset.label);for(const btn of c.querySelectorAll('button')){if(r(btn).height<43||r(btn).right>a.right+1)errors.push('touch action overflow '+t.closest('section').id)}}}}else if(s(t).display!=='table')errors.push('desktop table missing');}const gap=r(q('#advanced')).top-r(q('#standard')).bottom;const pad=parseFloat(s(q('#standard')).paddingLeft),advPad=parseFloat(s(q('.ui-disclosure-body')).paddingLeft);if(gap<15.9||pad<15.9||advPad<15.9)errors.push('filter spacing '+gap+'/'+pad+'/'+advPad);if(document.documentElement.scrollWidth>innerWidth+1)errors.push('document overflow');const bar=q('.ui-message-toolbar');if(bar.scrollWidth>bar.clientWidth+1)errors.push('toolbar overflow');if(mobile&&parseFloat(s(q('.ui-message-toolbar input')).fontSize)<16)errors.push('mobile input font');return {errors,gap,pad,advPad,tables:document.querySelectorAll('.ui-responsive-table').length};}''')
            assert not result['errors'],(locale,theme,width,result)
            if width==375 and locale=='it' and theme=='dark' and os.environ.get('XTRAPEC_MOBILE_SCREENSHOTS'):
                out=Path(os.environ['XTRAPEC_MOBILE_SCREENSHOTS']);out.mkdir(parents=True,exist_ok=True)
                page.locator('#filter-fixture').screenshot(path=str(out/'filters-expanded.png'))
                trigger.click();page.locator('#filter-fixture').screenshot(path=str(out/'filters-collapsed.png'))
                for i in (0,1,4,15):page.locator(f'#table-{i}').screenshot(path=str(out/f'table-{i}.png'))
            print(f'PASS {locale} {theme} {width}x{height}: {result["tables"]} table schemas, gap {result["gap"]:.0f}, padding {result["pad"]:.0f}/{result["advPad"]:.0f}')
            total+=1
    page.close()
    print(f'[mobile] PASS: {total} viewport/theme/locale scenarios, {len(TABLES)*total} table-layout checks (synthetic markup from source schema)')

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(PUBLIC),**kwargs)
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path=='/' or self.path.startswith('/?'):
            self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b'<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="manifest" href="/manifest.webmanifest"><title>XtraPEC test</title></head><body>ONLINE FIXTURE</body></html>');return
        if self.path.startswith('/api/'):
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b'{"synthetic":true}');return
        return super().do_GET()
    def do_POST(self):
        if self.path=='/api/test':self.send_response(204);self.end_headers();return
        self.send_error(404)

def pwa_test(browser, chromium, executable):
    manifest=json.loads((PUBLIC/'manifest.webmanifest').read_text());assert manifest['id']==manifest['start_url']==manifest['scope']=='/' and manifest['display']=='standalone'
    from PIL import Image
    for icon in manifest['icons']:
        im=Image.open(PUBLIC/icon['src'].lstrip('/'));assert f'{im.width}x{im.height}'==icon['sizes']
    assert {'192x192','512x512'}<={i['sizes'] for i in manifest['icons'] if i['purpose']=='any'}
    assert any(i['purpose']=='maskable' for i in manifest['icons'])
    http=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{http.server_port}/'
    try:
        js=subprocess.check_output(['node','-e',"let ts;try{ts=require(require.resolve('typescript',{paths:[require('path').resolve('frontend')]}))}catch{ts=require('typescript')}const fs=require('fs');let out=ts.transpileModule(fs.readFileSync('frontend/src/lib/mobileViewport.ts','utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;process.stdout.write(out.replace(/export /g,'')+';window.applyMobileViewport=applyMobileViewport;')"],cwd=ROOT,env=ENV,text=True)
        # Installability cannot be tested in an off-the-record browser context.
        # Use a fresh disposable profile, never the user's browser profile. Use full
        # Chromium (rather than the legacy headless shell) for PWA metadata checks.
        launch={'executable_path':executable} if executable else {'channel':'chromium'}
        with tempfile.TemporaryDirectory(prefix='xtrapec-pwa-') as profile:
            ctx=chromium.launch_persistent_context(profile,headless=True,args=['--no-sandbox'],viewport={'width':375,'height':812},is_mobile=True,has_touch=True,**launch)
            try:
                page=ctx.pages[0] if ctx.pages else ctx.new_page();page.set_default_timeout(5000);page.goto(url);page.add_script_tag(content=js);page.evaluate('applyMobileViewport()');assert 'user-scalable=no' in page.locator('meta[name=viewport]').get_attribute('content');page.evaluate("localStorage.setItem('xtrapec-mobile-allow-zoom','1');applyMobileViewport()");assert 'maximum-scale=1' in page.locator('meta[name=viewport]').get_attribute('content')
                page.evaluate("async()=>{await navigator.serviceWorker.register('/service-worker.js',{scope:'/'});await navigator.serviceWorker.ready}")
                page.wait_for_function('navigator.serviceWorker.controller!==null')
                with page.expect_response(lambda r:r.url.endswith('/api/test') and r.request.method=='GET') as api:assert page.evaluate("fetch('/api/test').then(r=>r.json())")=={'synthetic':True}
                assert not api.value.from_service_worker
                with page.expect_response(lambda r:r.url.endswith('/api/test') and r.request.method=='POST') as post:assert page.evaluate("fetch('/api/test',{method:'POST'}).then(r=>r.status)")==204
                assert not post.value.from_service_worker
                assert page.evaluate('caches.keys()')==[]
                cdp=ctx.new_cdp_session(page)
                errors=cdp.send('Page.getInstallabilityErrors')['installabilityErrors']
                assert not errors,errors
                print('PASS Chromium installability metadata check (isolated non-incognito profile)')
                ctx.set_offline(True);assert page.evaluate("fetch('/api/test').then(()=>false).catch(()=>true)")
                response=page.goto(url);assert response and response.status==503 and response.from_service_worker
                assert 'Connessione non disponibile' in page.locator('body').inner_text();assert page.evaluate('caches.keys()')==[]
                ctx.set_offline(False);response=page.goto(url);assert response and response.status==200;assert 'ONLINE FIXTURE' in page.locator('body').inner_text()
            finally:
                ctx.close()
        desk=browser.new_page(viewport={'width':1280,'height':800});desk.set_default_timeout(5000);desk.goto(url);desk.add_script_tag(content=js);desk.evaluate('applyMobileViewport()');assert 'maximum-scale' not in desk.locator('meta[name=viewport]').get_attribute('content');desk.close()
        print('[pwa] PASS: official icon dimensions/manifest, fixed mobile viewport, desktop zoom, worker registration/control, GET/POST API bypass, no CacheStorage, offline fallback and reconnect')
    finally:http.shutdown();http.server_close()

def main():
    with sync_playwright() as p:
        exe=os.environ.get('XTRAPEC_CHROMIUM') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
        browser=p.chromium.launch(headless=True,executable_path=exe,args=['--no-sandbox'])
        if os.environ.get('XTRAPEC_TEST_ONLY')!='pwa':browser_layout(browser)
        if os.environ.get('XTRAPEC_TEST_ONLY')!='layout':pwa_test(browser,p.chromium,exe)
        browser.close()
if __name__=='__main__':main()
