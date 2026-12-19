import { useMemo, useState } from 'react'
import { useI18n, useLocale, translateText, type Locale } from '../lib/i18n'
import { pageNames, pageTitle, type Page } from '../lib/pageNames'
import { searchSections } from '../lib/settingsSearch'
import { UiSearchInput } from './UiPrimitives'

export type SearchDestination={page:Page;section:string;label:string}
const norm=(s:string)=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const aliases:Partial<Record<Page,string>>={admin:'impostazioni settings configurazione configuration administration',settings:'impostazioni settings profilo profile preferences',customization:'tema theme colori colors branding personalizzazione',security:'mfa totp passkey password 2fa security',mailboxes:'imap smtp casella mailbox sync sincronizzazione',workflow:'rules labels assegnazione assignment',integrations:'api token integrazioni integrations'}
const sectionAliases:Record<string,string>={'Gateway push Android':'firebase fcm relay notifiche android push gateway','Antispam':'dnsbl rspamd punteggio score reputazione mittenti sender reputation spam blocklist allowlist','Configurazione LDAP':'ldap ldaps active directory ad bind basedn','Autenticazione a più fattori':'mfa totp passkey 2fa','Policy autenticazione forte':'mfa totp passkey 2fa','SMTP e notifiche':'smtp exchange graph microsoft 365 mail email','Backup e ripristino':'backup restore disaster recovery s3 sftp gdrive sharepoint','Indirizzo IP client':'xff forwarded for reverse proxy','Monitoraggio e integrità':'disk storage spazio disco health','Permessi composizione':'ccn bcc firme signatures','Tema della piattaforma':'theme palette colors colori','Policy password':'password policy criteri password'}

export function searchDestinations(pages:readonly {id:Page;label:string}[],query:string,locale:Locale,admin:boolean,personalSignatures:boolean,privateMode=false){
  const words=norm(query).split(' ').filter(Boolean)
  if(!words.length)return []
  const allowed=new Set(pages.map(p=>p.id))
  const targets:SearchDestination[] = pages.map(p=>({page:p.id,section:'',label:pageNames[p.id]}))
  for(const s of searchSections){
    if(privateMode&&(s.page==='users'&&s.section!=='Elenco utenti'||['Configurazione LDAP','Invii massivi','Elenco gruppi','Ruoli PEC'].includes(s.section)))continue
    if(!allowed.has(s.page)||(s.adminOnly&&!admin)||(s.personalOnly&&!personalSignatures))continue
    if(s.section)targets.push({page:s.page,section:s.section,label:s.section})
    for(const label of s.labels)if(!privateMode||!/LDAP|grupp|ruol|assegn|rubrica aziendale|Accesso controllato|permess|Impersona|Modalità|Tipo rubrica/i.test(label))targets.push({page:s.page,section:s.section,label})
  }
  const needle=words.join(' ')
  const scored=targets.flatMap(target=>{
    const local=norm(translateText(locale,target.label)),both=local
    const scope=norm(target.label===pageNames[target.page]?(aliases[target.page]||''):(target.label===target.section?sectionAliases[target.section]||'':''))
    const matches=(text:string,w:string)=>text.split(' ').some(t=>t.startsWith(w))
    if(!words.every(w=>matches(both,w)||matches(scope,w)))return []
    const direct=words.every(w=>matches(both,w))
    // Section matches are useful, but don't drown out precise labels with every field in a matching section.
    if(!direct&&target.section!==target.label&&target.label!==pageNames[target.page]&&!words.some(w=>matches(both,w)))return []
    const score=(local===needle?100:local.startsWith(needle)?75:both.includes(needle)?60:direct?45:20)+(target.label===target.section?8:0)+(target.label===pageNames[target.page]?5:0)
    return [{target,score}]
  })
  return scored.sort((a,b)=>b.score-a.score||translateText(locale,a.target.label).localeCompare(translateText(locale,b.target.label),locale)).map(x=>x.target)
}

/** Navigate, expand disclosure ancestors and highlight a real label. Never click a control. */
export function revealSearchTarget(target:SearchDestination,locale:Locale){
  const root=document.querySelector<HTMLElement>('.content')
  if(!root)return false
  // Page names in the top bar may be outside the content region. Navigation is sufficient.
  if(!target.section&&target.label===pageNames[target.page])return true
  const text=(el:HTMLElement)=>norm(Array.from(el.childNodes).filter(n=>n.nodeType===Node.TEXT_NODE).map(n=>n.textContent).join(' ')||el.textContent||'')
  const wanted=norm(translateText(locale,target.label)),section=norm(translateText(locale,target.section))
  const labels=(scope:HTMLElement)=>Array.from(scope.querySelectorAll<HTMLElement>('summary,h1,h2,h3,h4'))
  const exact=(scope:HTMLElement,key:string)=>labels(scope).find(el=>text(el)===key)
  const parent=section?exact(root,section):undefined
  const scope=parent?.closest<HTMLElement>('details,.ui-panel,.ui-embedded-panel')||root
  if(parent?.tagName==='SUMMARY'&&parent.parentElement instanceof HTMLDetailsElement)parent.parentElement.open=true
  const el=exact(scope,wanted)
  if(!el)return false
  for(let p=el.parentElement;p&&p!==root;p=p.parentElement)if(p instanceof HTMLDetailsElement)p.open=true
  // A hidden conditional control may not be available until a mailbox/profile is selected.
  if(!el.getClientRects().length)return false
  root.querySelectorAll('.ui-search-target').forEach(e=>e.classList.remove('ui-search-target'))
  el.classList.add('ui-search-target')
  if(!el.matches('button,input,select,textarea,a,summary,[tabindex]'))el.tabIndex=-1
  el.focus({preventScroll:true});el.scrollIntoView({block:'center',behavior:'auto'})
  el.addEventListener('blur',()=>el.classList.remove('ui-search-target'),{once:true})
  return true
}

export function SidebarSearch({pages,admin,personalSignatures,onSelect,privateMode=false}:{privateMode?:boolean;pages:readonly {id:Page;label:string}[];admin:boolean;personalSignatures:boolean;onSelect:(target:SearchDestination)=>void}){
  const tr=useI18n(),locale=useLocale(),[query,setQuery]=useState('')
  const results=useMemo(()=>searchDestinations(pages,query,locale,admin,personalSignatures,privateMode),[pages,query,locale,admin,personalSignatures,privateMode])
  const choose=(target:SearchDestination)=>{setQuery('');onSelect(target)}
  return <div className="sidebar-group ui-navigation-search">
    <UiSearchInput aria-label={tr('Cerca sezioni e impostazioni')} placeholder={tr('Cerca impostazioni...')} maxLength={120} value={query} onChange={e=>setQuery(e.target.value)} onKeyDown={e=>{if(e.key==='Escape')setQuery('');if(e.key==='Enter'&&results.length){e.preventDefault();choose(results[0])}}}/>
    {!!query.trim()&&<div className="ui-navigation-results" role="region" aria-label={tr('Risultati ricerca impostazioni')}>
      {results.length===0?<p role="status" className="ui-help-text">{tr('Nessuna impostazione trovata')}</p>:<>
        {results.slice(0,40).map((r,i)=><button type="button" className="ui-navigation-result" key={`${r.page}:${r.section}:${r.label}:${i}`} onClick={()=>choose(r)}><span><strong>{tr(r.label)}</strong><small>{pageTitle(locale,r.page)}{r.section&&r.section!==r.label?` · ${tr(r.section)}`:''}</small></span></button>)}
        {results.length>40&&<p className="ui-help-text">{tr('Affina la ricerca per altri risultati')}</p>}
      </>}
    </div>}
  </div>
}
