#!/usr/bin/env python3
"""Chromium computed-style regression against the actual three CSS files.
This is a fixture test for shared primitives, NOT an end-to-end React smoke test.
Install playwright and its Chromium, or set XTRAPEC_CHROMIUM=/usr/bin/chromium.
"""
from pathlib import Path
import os
import re
import subprocess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'frontend/src'
CSS='\n'.join((SRC/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))
MARKUP='''<div class="app-shell"><main class="main-area"><div class="content">
<div class="page-stack"><h1>Mailbox configuration</h1>
<div class="kpi-grid" id="kpis"><button type="button" class="kpi kpi-link"><span class="kpi-caption">Mailboxes</span><strong>1</strong><span class="kpi-sub">Open</span></button><button type="button" class="kpi kpi-link"><span class="kpi-caption">Incoming</span><strong>2</strong><span class="kpi-sub">Open</span></button><button type="button" class="kpi kpi-link"><span class="kpi-caption">To manage</span><strong>3</strong><span class="kpi-sub">Open</span></button><button type="button" class="kpi kpi-link"><span class="kpi-caption">Managed</span><strong>4</strong><span class="kpi-sub">Open</span></button><button type="button" class="kpi kpi-link"><span class="kpi-symbol ui-kpi-danger">!</span><span class="kpi-caption">Offline mailboxes</span><strong>2</strong><span class="kpi-sub">Three failed attempts</span></button></div>
<section class="surface-panel ui-panel" id="role-matrix"><h2>PEC roles</h2><div class="ui-fieldset"><label class="field ui-field"><span>Role name</span><input type="text" value="Read and manage workflow"></label><div class="ui-pref-checks"><label class="ui-checkline"><input type="checkbox">Read</label><label class="ui-checkline"><input type="checkbox">Send</label><label class="ui-checkline"><input type="checkbox">Manage</label><label class="ui-checkline"><input type="checkbox">Bulk send</label><label class="ui-checkline"><input type="checkbox">Download</label><label class="ui-checkline"><input type="checkbox">Change states and labels</label></div><div class="ui-action-bar"><button class="btn btn-primary">Save</button></div></div></section>
<section class="surface-panel config-panel ui-section-stack" id="config">
<div class="ui-section-stack" id="panels">
<section class="surface-panel ui-panel" id="permissions"><header class="ui-panel-heading"><h2>Permissions</h2></header><div>Operator</div></section>
<section class="surface-panel ui-panel ui-folder-panel" id="folders"><header class="ui-panel-heading"><h2>IMAP folders and classification</h2></header><div class="identity-access-row"><strong>INBOX.AVeryLongFolderNameWithoutSpacesForTheResponsiveTest</strong><button class="btn btn-secondary btn-sm">Disable synchronization</button></div></section>
<section class="surface-panel ui-panel" id="archive"><header class="ui-panel-heading"><h2>External archive</h2></header><div class="ui-form-grid"><label class="field"><span>IMAP host</span><input type="text" value="imap.example.org"></label><label class="field"><span>Username</span><input type="text"></label></div></section>
</div></section>
<section class="surface-panel table-panel" id="mail-list"><div class="toolbar"><input placeholder="Search"></div><details class="ui-disclosure ui-message-advanced" id="advanced"><summary>Advanced filters</summary><div class="ui-disclosure-body"><div class="ui-form-grid"><label class="field"><span>Sender</span><input type="text"></label><label class="field"><span>Subject</span><input type="text"></label></div><div class="ui-row-actions"><button class="btn btn-secondary">Clear</button><button class="btn btn-primary">Apply filters</button></div></div></details><div class="table-wrap"><table><thead><tr><th>Subject</th><th>Sender</th></tr></thead><tbody><tr><td>Contract</td><td>Sender</td></tr></tbody></table></div></section>
<section class="surface-panel"><div class="simple-item ui-label-row"><span class="label-chip" style="background:#ac2445;color:white">Contracts</span><small>(1 mailbox)</small><label class="ui-color-field"><span>Color</span><input type="color" class="ui-color-input" aria-label="Contract color" value="#ac2445"></label><button class="btn btn-secondary btn-sm">Save color</button></div></section>
<section class="surface-panel"><div class="ui-brand-preview"><img alt="Logo" id="preview" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1600' height='600'%3E%3Crect width='1600' height='600' fill='purple'/%3E%3C/svg%3E"></div></section>
</div><footer class="app-footer"><span>Copyright XtraPEC</span><span>Version 0.3.0-beta.16</span><span>Developed by FDM91</span><img class="footer-brand" alt="XtraPEC"></footer></div></main></div>'''

def rgb(value):
    numbers=[float(x) for x in re.findall(r'[0-9.]+',value)][:3]
    assert len(numbers)==3,value
    return numbers

def luminance(value):
    vals=[x/255 for x in rgb(value)]
    vals=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in vals]
    return sum(x*y for x,y in zip(vals,(0.2126,0.7152,0.0722)))

def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+0.05)/(x+0.05)

def test_dialog_focus(browser):
    # Transpile the actual shared DOM implementation, not a test reimplementation.
    js=subprocess.check_output(['node','-e',"const fs=require('fs'),p=require('path');let ts;try{ts=require(require.resolve('typescript',{paths:[p.join(process.cwd(),'frontend')]}))}catch{ts=require('typescript')}const out=ts.transpileModule(fs.readFileSync('frontend/src/lib/dialogFocus.ts','utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;process.stdout.write(out.replace('export function installDialogFocus','function installDialogFocus')+';window.installDialogFocus=installDialogFocus;');"],cwd=ROOT,text=True)
    page=browser.new_page(viewport={'width':375,'height':812})
    page.set_content('<button id="opener">Open</button><section role="dialog" aria-modal="true" tabindex="-1" id="dialog"><input id="first" data-ui-autofocus><button id="disabled" disabled>Disabled</button><button id="last">Close</button></section><button id="outside">Outside</button>')
    page.add_script_tag(content=js)
    page.locator('#opener').focus()
    page.evaluate("()=>{window.busy=false;window._closeCount=0;window.clean=window.installDialogFocus(document.querySelector('#dialog'),()=>window._closeCount++,()=>!window.busy)}")
    assert page.locator('#first').evaluate('(el)=>el===document.activeElement')
    page.keyboard.press('Shift+Tab');assert page.locator('#last').evaluate('(el)=>el===document.activeElement')
    page.keyboard.press('Tab');assert page.locator('#first').evaluate('(el)=>el===document.activeElement')
    page.locator('#outside').evaluate('(el)=>el.focus()');assert page.locator('#first').evaluate('(el)=>el===document.activeElement')
    page.evaluate('window.busy=true');page.keyboard.press('Escape');assert page.evaluate('window._closeCount')==0
    page.evaluate('window.busy=false');page.keyboard.press('Escape');assert page.evaluate('window._closeCount')==1
    page.evaluate('window.clean()');assert page.locator('#opener').evaluate('(el)=>el===document.activeElement')
    assert page.evaluate('document.body.style.overflow')==''
    page.close();print('PASS shared dialog focus trap, Escape busy guard, focus/scroll restoration')

# Test rendered alignment rather than browser-specific CSS serialization
# (e.g. flex-end versus flow-end). Flex-wrap can create multiple lines.
FOOTER_LAYOUT = """el=>{
    const bounds=el.getBoundingClientRect(), style=getComputedStyle(el);
    const left=bounds.left+parseFloat(style.borderLeftWidth)+parseFloat(style.paddingLeft);
    const right=bounds.right-parseFloat(style.borderRightWidth)-parseFloat(style.paddingRight);
    const lines=[];
    for(const child of el.children){
        const r=child.getBoundingClientRect(), center=(r.top+r.bottom)/2;
        let line=lines.find(l=>Math.abs(l.center-center)<=1);
        if(!line){line={center,left:r.left,right:r.right};lines.push(line)}
        else{line.left=Math.min(line.left,r.left);line.right=Math.max(line.right,r.right)}
    }
    return {aligned:style.display==='flex'&&lines.length>0&&lines.every(l=>l.left>=left-1&&Math.abs(l.right-right)<=1),lines,left,right,computed:style.justifyContent};
}"""

def run():
    cases=0
    with sync_playwright() as p:
        exe=os.environ.get('XTRAPEC_CHROMIUM')
        if not exe and Path('/usr/bin/chromium').is_file(): exe='/usr/bin/chromium'
        browser=p.chromium.launch(headless=True,executable_path=exe,args=['--no-sandbox'])
        for theme in ('light','dark'):
            for width,height in ((1920,1080),(1024,768),(375,812),(640,540),(320,640)):
                page=browser.new_page(viewport={'width':width,'height':height})
                page.set_content(f'<!doctype html><html data-theme="{theme}"><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>{CSS}</style></head><body>{MARKUP}</body></html>')
                # Native disclosure is keyboard-operable and does not expose hidden controls.
                assert not page.locator('.ui-disclosure-body').is_visible()
                page.locator('#advanced summary').focus();page.keyboard.press('Enter')
                assert page.locator('.ui-disclosure-body').is_visible()
                page.wait_for_timeout(50)
                m=page.evaluate('''()=>{const el=s=>document.querySelector(s), rect=s=>el(s).getBoundingClientRect(), css=s=>getComputedStyle(el(s));return {gap1:rect('#folders').top-rect('#permissions').bottom,gap2:rect('#archive').top-rect('#folders').bottom,pad:parseFloat(css('#folders').paddingLeft),adv:parseFloat(css('.ui-disclosure-body').paddingLeft),color:rect('.ui-color-input').width,colorH:rect('.ui-color-input').height,footer:css('.app-footer').justifyContent,logo:rect('.footer-brand').width,preview:rect('#preview').width,previewParent:rect('.ui-brand-preview').width,overflow:document.documentElement.scrollWidth>innerWidth+1,button:rect('.ui-disclosure-body .btn-primary').height}}''')
                target=16 if width<=768 else 24
                assert m['gap1']>=target-.1 and m['gap2']>=target-.1, (theme,width,m)
                assert m['pad']==target and m['adv']==target,(theme,width,m)
                assert 32<=m['color']<=36 and 32<=m['colorH']<=36,(theme,width,m)
                footer=page.locator('.app-footer')
                alignment=footer.evaluate(FOOTER_LAYOUT)
                assert alignment['aligned'] and m['logo']==22,(theme,width,m,alignment)
                if width==1920:
                    # Negative control: a genuinely left-aligned footer must fail.
                    footer.evaluate("el=>el.style.justifyContent='flex-start'")
                    assert not footer.evaluate(FOOTER_LAYOUT)['aligned'],(theme,width,'footer alignment negative control')
                    footer.evaluate("el=>el.style.removeProperty('justify-content')")
                    assert footer.evaluate(FOOTER_LAYOUT)['aligned']
                assert m['preview']<=m['previewParent'] and not m['overflow'],(theme,width,m)
                assert m['button']>=42,(theme,width,m)
                assert page.locator('#kpis .kpi').count()==5
                if width<=768:
                    assert page.locator('#kpis .kpi').evaluate_all("es=>es.every(e=>['paddingTop','paddingRight','paddingBottom','paddingLeft'].every(k=>parseFloat(getComputedStyle(e)[k])===16))"), (theme,width,'KPI padding')
                pair=page.locator('.ui-kpi-danger').evaluate('(el)=>{const s=getComputedStyle(el);return [s.color,s.backgroundColor]}')
                assert contrast(*pair)>=4.5,(theme,width,'offline',pair)
                assert page.locator('#role-matrix .ui-checkline').count()==6
                for variant in ('primary','secondary','danger','success'):
                    page.locator('.ui-disclosure-body .btn-primary, .ui-disclosure-body .btn-danger, .ui-disclosure-body .btn-success').first.evaluate('(el,v)=>{el.className=`btn btn-${v}`}',variant) if variant!='secondary' else None
                    selector=f'.ui-disclosure-body .btn-{variant}'
                    pair=page.locator(selector).last.evaluate('(el)=>{const s=getComputedStyle(el);return [s.color,s.backgroundColor]}')
                    assert contrast(*pair)>=4.5,(theme,width,variant,pair,contrast(*pair))
                pair=page.locator('.surface-panel').first.evaluate('(el)=>{const s=getComputedStyle(el);return [s.color,s.backgroundColor]}')
                assert contrast(*pair)>=4.5,(theme,width,pair)
                muted=page.locator('.app-footer').evaluate('(el)=>[getComputedStyle(el).color,getComputedStyle(document.body).backgroundColor]')
                assert contrast(*muted)>=4.5,(theme,width,muted)
                page.locator('#advanced summary').focus();page.keyboard.press('Space');assert not page.locator('.ui-disclosure-body').is_visible()
                print(f"PASS {theme} {width}x{height}: card gaps {m['gap1']:.0f}/{m['gap2']:.0f}, padding {m['pad']:.0f}, filters {m['adv']:.0f}, color {m['color']:.0f}x{m['colorH']:.0f}, no page overflow")
                cases+=1;page.close()
        test_dialog_focus(browser)
        browser.close()
    print(f'[ui-layout] PASS: {cases} Chromium fixture scenarios; full React/browser E2E remains separate.')
if __name__=='__main__':run()
