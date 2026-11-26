#!/usr/bin/env python3
"""Measured CSS fixture of the shared contextual-help/field-row/health primitives.
Not a rendered React SPA. Use actual CSS and the real shared focus utility test.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, re
root=Path(__file__).resolve().parents[1]/'frontend/src'
css='\n'.join((root/p).read_text() for p in ('styles.css','styles/tokens.css','styles/components.css'))

def luminance(s):
    v=[float(x)/255 for x in re.findall(r'[0-9.]+',s)[:3]]
    return sum(a*b for a,b in zip([x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v],(.2126,.7152,.0722)))

def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)

with sync_playwright() as p:
    kwargs={'args':['--no-sandbox']}; binary=os.getenv('XTRAPEC_CHROMIUM','/usr/bin/chromium')
    if Path(binary).is_file():kwargs['executable_path']=binary
    b=p.chromium.launch(**kwargs); n=0
    for width in (320,375,768,1024,1440):
      for theme in ('light','dark'):
       for lang in ('it','en'):
        title,field,save,online,offline,unknown,close=('Amministrazione','Policy globale utenti','Salva policy globale','Online','Offline','Non verificato','Chiudi') if lang=='it' else ('Administration','Global user policy','Save global policy','Online','Offline','Not checked','Close')
        monitoring,refresh,mailboxes,degraded,help_label,optional,help_text=('Monitoraggio e integrità','Aggiorna','Caselle PEC','Degradata','Informazioni','Facoltativa','Usare dc01.example.org senza ldap:// o ldaps://. È richiesto un certificato TLS valido.') if lang=='it' else ('Monitoring and integrity','Refresh','Mailboxes','Degraded','Help','Optional','Use dc01.example.org without ldap:// or ldaps://. TLS certificate required.')
        page=b.new_page(viewport={'width':width,'height':900})
        page.set_content(f'''<html data-theme="{theme}" lang="{lang}"><style>{css}</style><main class="content"><div class="page-stack"><div class="page-heading"><h1>{title}</h1></div><section class="surface-panel ui-panel"><header class="ui-panel-heading"><div class="ui-panel-heading-copy"><h2>{monitoring}</h2></div><div class="ui-panel-heading-actions"><button class="btn btn-secondary">{refresh}</button></div></header><div class="ui-health-grid"><div class="ui-health-metric"><span>{mailboxes}</span><strong>1</strong><span class="ui-health-status" data-state="online">{online}</span></div><div class="ui-health-metric"><span>{mailboxes}</span><strong>1</strong><span class="ui-health-status" data-state="offline">{offline}</span></div><div class="ui-health-metric"><span>{mailboxes}</span><strong>1</strong><span class="ui-health-status" data-state="unknown">{unknown}</span></div></div><div class="ui-health-list"><div class="ui-health-row"><div><strong>VeryLongMailboxNameWithoutSpaces@example.org</strong><small>24/11/2026 23:05:24</small></div><span class="ui-health-status" data-state="degraded">{degraded}</span></div></div></section><section class="surface-panel ui-panel"><div class="ui-field-action-row"><div class="field ui-field"><div class="ui-field-label"><label for="policy">{field}</label><button class="ui-help-trigger" type="button" aria-label="{help_label}" onpointerenter="document.getElementById('tip').hidden=false" onpointerleave="document.getElementById('tip').hidden=true" onfocus="document.getElementById('tip').hidden=false" onblur="document.getElementById('tip').hidden=true">ⓘ</button></div><select id="policy"><option>{optional}</option></select></div><button class="btn btn-primary" id="save">{save}</button></div></section><section class="ui-section" id="spacing"><h3 class="ui-section-heading">LDAP</h3><div class="ui-pref-checks"><label class="ui-checkline"><input type="checkbox">Resolve nested groups</label><label class="ui-checkline"><input type="checkbox">Deactivate missing accounts</label></div><div class="ui-form-grid"><label class="field"><span>Minimum users</span><input type="number" value="1"></label><label class="field"><span>Maximum variation</span><input type="number" value="20"></label></div></section></div></main><div id="tip" class="ui-help-tooltip" role="tooltip" style="top:12px;left:12px" hidden><strong>{field}</strong><p>{help_text}</p></div></html>''')
        assert page.locator('h1').count()==1 and not page.locator('.eyebrow').count()
        a=page.locator('#policy').bounding_box(); z=page.locator('#save').bounding_box()
        if width>660:
            assert abs((a['y']+a['height'])-(z['y']+z['height']))<=1,(width,theme,lang,a,z)
            assert abs(a['height']-z['height'])<=1,(width,theme,lang,a,z)
        else: assert z['y']>=a['y']+a['height'],(a,z)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,theme,lang)
        for st in ('online','offline','unknown','degraded'):
            el=page.locator(f'.ui-health-status[data-state={st}]').first
            color,bg,dot=el.evaluate('e=>{let p=e;while(p&&getComputedStyle(p).backgroundColor==="rgba(0, 0, 0, 0)")p=p.parentElement;return [getComputedStyle(e).color,getComputedStyle(p).backgroundColor,getComputedStyle(e,"::before").backgroundColor]}')
            assert color==dot,(st,color,dot)
            assert contrast(color,bg)>=4.5,(theme,st,color,bg,contrast(color,bg))
        pad=page.locator('#spacing').evaluate('e=>["Top","Right","Bottom","Left"].map(d=>parseFloat(getComputedStyle(e)["padding"+d]))')
        assert pad==[16 if width<=768 else 24]*4,(width,pad)
        for el in page.locator('#spacing .ui-checkline').all():
            assert el.evaluate('e=>["Top","Right","Bottom","Left"].map(d=>parseFloat(getComputedStyle(e)["padding"+d]))')==[12]*4
        a,z=[el.bounding_box() for el in page.locator('#spacing .ui-checkline').all()]
        assert (z['x']-a['x']-a['width']>=11.99 if width>768 else z['y']-a['y']-a['height']>=11.99),(width,a,z)
        g=page.locator('#spacing .ui-pref-checks').bounding_box();f=page.locator('#spacing .ui-form-grid').bounding_box()
        assert f['y']-g['y']-g['height']>=15.99,(width,g,f)
        page.locator('.ui-help-trigger').hover(); assert page.locator('[role=tooltip]').is_visible()
        r=page.locator('[role=tooltip]').bounding_box();assert r['x']>=0 and r['x']+r['width']<=width+1
        page.mouse.move(width-1,1);assert not page.locator('[role=tooltip]').is_visible()
        page.locator('.ui-help-trigger').focus();assert page.locator('[role=tooltip]').is_visible()
        page.locator('#policy').focus();assert not page.locator('[role=tooltip]').is_visible()
        if width==1440 and theme=='dark' and lang=='it' and os.getenv('XTRAPEC_QA_SCREENSHOT'):page.screenshot(path=os.environ['XTRAPEC_QA_SCREENSHOT'],full_page=True)
        page.close();n+=1
    b.close(); print(f'PASS {n} header/hover-help/alignment/health/spacing CSS fixtures IT/EN light/dark, 320-1440px')
