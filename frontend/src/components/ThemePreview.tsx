/// <reference types="vite/client" />
import { useState } from 'react'
import { useI18n } from '../lib/i18n'
import { validMotif, type ThemeSettings, type CardMotif } from '../lib/theme'
import baseCss from '../styles.css?raw'
import tokensCss from '../styles/tokens.css?raw'
import componentsCss from '../styles/components.css?raw'
import { UiField } from './UiPrimitives'
const escape=(value:string)=>value.replace(/[&<>"']/g,c=>(({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'} as Record<string,string>)[c]||c))
const safeHex=(v:string,fallback:string)=>/^#[0-9a-f]{6}$/i.test(v)?v:fallback
export function ThemePreview({theme,motif='aurora'}:{theme:ThemeSettings;motif?:CardMotif}){
  const tr=useI18n()
  const [mode,setMode]=useState<'light'|'dark'|'system'>('system')
  const [screen,setScreen]=useState<'portal'|'login'>('portal')
  const effective=mode==='system'?(screen==='login'?theme.login_theme:'system'):mode
  const preset=['xtrapec','ocean','forest','plum','slate','custom'].includes(theme.preset)?theme.preset:'xtrapec'
  const label=(v:string)=>escape(tr(v))
  const markup=screen==='login'?`<div class="preview-login"><div class="preview-card"><h2>XtraPEC</h2><p>${label('Accedi')}</p><div class="preview-field">${label('Email')}</div><div class="preview-field">${label('Password')}</div><div class="btn btn-primary">${label('Accedi')}</div></div><footer class="app-footer">© 2026 XtraPEC · Developed by FDM91</footer></div>`:`<div class="preview-shell"><aside><strong>XtraPEC</strong><div class="nav-item active">${label('Panoramica')}</div><div class="nav-item">${label('In arrivo')}</div><div class="nav-item">${label('Inviate')}</div><div class="nav-item">${label('Preferenze')}</div></aside><main><header>${label('Panoramica')}</header><div class="preview-content"><div class="preview-card"><small>${label('Da gestire')}</small><h2>12</h2><div class="btn btn-primary">${label('Nuova PEC')}</div></div><div class="preview-card"><strong>${label('Ultimi messaggi')}</strong><p>${label('Oggetto')} · PEC</p><div class="preview-field">${label('Cerca')}</div></div></div></main></div>`
  const doc=`<!doctype html><html data-theme="${effective}" data-palette="${preset}" data-motif="${validMotif(motif)?motif:'aurora'}" style="--brand-primary:${safeHex(theme.primary,'#286acc')};--brand-accent:${safeHex(theme.accent,'#087e78')}"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><style>${baseCss}
${tokensCss}
${componentsCss}
body{min-width:0;font-size:12px;margin:0;overflow:auto}.preview-shell{display:grid;grid-template-columns:minmax(90px,30%) minmax(0,1fr);min-height:100vh}.preview-shell aside{background:var(--surface);border-right:1px solid var(--line);padding:12px 8px}.preview-shell aside strong{display:block;padding:8px 5px}.preview-shell .nav-item{font-size:11px;min-height:30px;padding:6px;display:block;white-space:normal}.preview-shell main{min-width:0}.preview-shell header{background:var(--surface);border-bottom:1px solid var(--line);padding:12px;font-weight:bold}.preview-content{display:grid;gap:12px;padding:12px}.preview-card{background-color:var(--surface);border:1px solid var(--line);border-radius:var(--ui-radius-md);padding:12px}.preview-card p,.preview-card small{color:var(--muted)}.preview-field{background:var(--surface-soft);border:1px solid var(--line);padding:8px;margin:8px 0;border-radius:8px;color:var(--muted)}.preview-login{min-height:100vh;display:grid;align-content:center;padding:16px;background:radial-gradient(circle at top left,color-mix(in srgb,var(--ui-primary) 20%,var(--bg)),var(--bg))}.preview-login .preview-card{width:100%;max-width:280px;margin:auto}.preview-login .app-footer{font-size:11px}.preview-card .btn{display:inline-flex;min-height:32px;padding:6px 10px;font-size:11px}</style></head><body>${markup}</body></html>`
  return <div className="ui-section-stack"><UiField title={tr('Anteprima tema')}><select value={screen} onChange={e=>setScreen(e.target.value as 'portal'|'login')}><option value="portal">{tr('Portale')}</option><option value="login">{tr('Accesso')}</option></select></UiField><UiField title={tr('Aspetto anteprima')}><select value={mode} onChange={e=>setMode(e.target.value as 'system'|'light'|'dark')}><option value="system">{tr('Sistema')}</option><option value="light">{tr('Chiaro')}</option><option value="dark">{tr('Scuro')}</option></select></UiField><iframe className="ui-theme-preview" title={tr('Anteprima tema')} sandbox="" referrerPolicy="no-referrer" srcDoc={doc}/></div>
}
