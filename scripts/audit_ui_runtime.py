#!/usr/bin/env python3
"""Read-only screenshot/layout audit of a RUNNING, ISOLATED XtraPEC test instance.
Do not run on production or with real mail: screenshots may include mailbox data.
Use a seeded synthetic account. Manual login/MFA, no saved browser session or passwords.
"""
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlsplit
import json
import os
from playwright.sync_api import sync_playwright

parser=ArgumentParser(description=__doc__)
parser.add_argument('--url',default='http://127.0.0.1:8088')
parser.add_argument('--output',default='qa-ui-runtime')
parser.add_argument('--isolated-test-instance',action='store_true',required=True)
args=parser.parse_args()
url=urlsplit(args.url)
if url.scheme not in ('http','https') or url.hostname not in ('127.0.0.1','localhost','::1') or url.username or url.password:
    parser.error('Use a loopback URL for an isolated test instance (SSH tunnel if needed).')
out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
results=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=False,executable_path=os.environ.get('XTRAPEC_CHROMIUM'))
    page=browser.new_page(viewport={'width':1920,'height':1080})
    page.goto(args.url)
    input('Log into the ISOLATED test instance with a synthetic account and finish MFA; then press Enter: ')
    page.locator('.sidebar .nav-item').first.wait_for()
    count=page.locator('.sidebar .nav-item').count()
    if not count: raise SystemExit('No pages found')
    for width,height in ((1920,1080),(1024,768),(768,1024),(412,915),(390,844),(375,812),(360,800),(320,640),(812,375)):
        for i in range(count):
            # Select only sidebar navigation. Never trigger send/save/delete/sync.
            page.set_viewport_size({'width':1920,'height':1080})
            nav=page.locator('.sidebar .nav-item').nth(i)
            label=nav.locator('span').first.inner_text().strip()
            nav.click()
            page.locator('.content .page-heading h1, .content h1').first.wait_for()
            page.wait_for_timeout(500)
            page.set_viewport_size({'width':width,'height':height})
            for toggle in page.locator('.content .ui-responsive-trigger').all():
                if toggle.is_visible() and toggle.get_attribute('aria-expanded')=='false' and toggle.is_enabled():
                    toggle.click()
            for detail in page.locator('.content .ui-disclosure').all():
                if detail.is_visible() and detail.get_attribute('open') is None:
                    detail.locator('summary').click()
            page.wait_for_timeout(250)
            metrics=page.evaluate('''()=>{
              const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
              const expected=innerWidth<=768?16:24, warnings=[];
              for(const parent of document.querySelectorAll('.page-stack,.ui-section-stack,.identity-admin-layout')){
                const cards=Array.from(parent.children).filter(e=>visible(e)&&e.matches('.surface-panel,.ui-panel'));
                for(let i=1;i<cards.length;i++){
                  const prev=cards[i-1].getBoundingClientRect(),cur=cards[i].getBoundingClientRect();
                  if(cur.top>=prev.top&&Math.min(prev.right,cur.right)>Math.max(prev.left,cur.left)&&cur.top-prev.bottom<expected-1)warnings.push('card gap below token');
                }
              }
              for(const e of document.querySelectorAll('.ui-disclosure[open] .ui-disclosure-body,.ui-section,.surface-panel.ui-panel:not(.table-panel)'))if(visible(e)){
                const s=getComputedStyle(e);if(['Top','Right','Bottom','Left'].some(d=>parseFloat(s['padding'+d])<expected-1))warnings.push('panel padding below token '+e.className);
              }
              for(const e of document.querySelectorAll('.ui-checkline'))if(visible(e)){
                const s=getComputedStyle(e);if(['Top','Right','Bottom','Left'].some(d=>parseFloat(s['padding'+d])<11))warnings.push('checkbox padding below 12px');
              }
              for(const group of document.querySelectorAll('.ui-pref-checks'))if(visible(group)){
                const rows=Array.from(group.children).filter(e=>visible(e)).map(e=>e.getBoundingClientRect());
                for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++){
                  const a=rows[i],b=rows[j],v=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top),h=Math.min(a.right,b.right)-Math.max(a.left,b.left);
                  if((v>1&&Math.max(a.left,b.left)-Math.min(a.right,b.right)<11)||(h>1&&Math.max(a.top,b.top)-Math.min(a.bottom,b.bottom)<11))warnings.push('checkbox group gap below 12px');
                }
              }
              for(const e of document.querySelectorAll('input[type=color]'))if(visible(e)&&Math.abs(e.getBoundingClientRect().width-34)>2)warnings.push('color picker outside compact size');
              for(const t of document.querySelectorAll('.ui-responsive-table'))if(visible(t)&&innerWidth<=768){
                if(getComputedStyle(t).display!=='block'||t.parentElement.scrollWidth>t.parentElement.clientWidth+1)warnings.push('mobile table overflow');
                for(const cell of t.querySelectorAll('tbody td'))if(visible(cell)&&cell.scrollWidth>cell.clientWidth+1)warnings.push('mobile cell overflow '+cell.dataset.label);
              }
              const std=document.querySelector('.ui-standard-filters'), adv=document.querySelector('.ui-message-advanced');
              if(std&&adv&&visible(std)&&visible(adv)&&adv.getBoundingClientRect().top-std.getBoundingClientRect().bottom<15)warnings.push('message filter gap below 16px');
              return {heading:document.querySelector('.content h1')?.textContent,overflow:document.documentElement.scrollWidth>innerWidth+1,warnings};
            }''')
            if (metrics.get('heading') or '').strip()!=label:metrics['warnings'].append('menu/title mismatch')
            filename=f'{width}x{height}-{i+1:02d}.png';page.screenshot(path=str(out/filename),full_page=True)
            results.append({'page':label,'viewport':[width,height],'screenshot':filename,**metrics})
    browser.close()
(out/'audit.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
issues=[x for x in results if x['overflow'] or x['warnings']]
print(f'{len(results)} page/viewport checks, {len(issues)} flagged. Inspect screenshots and test dialogs, roles, themes, languages and 200% zoom manually. This audit is not complete E2E.')
raise SystemExit(1 if issues else 0)
