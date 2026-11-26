import { UiSearchInput } from './UiPrimitives'
import { useEffect, useState } from 'react'
import { get } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { Paginated, User } from '../lib/types'

export type SearchPrincipal = {id:string;name:string;secondary:string;active?:boolean;role?:User['role']}
type AccessGroup = {id:string;name:string;source:string;active:boolean}

/** Search is server-side, bounded and debounced: never download the entire directory. */
export function PrincipalSearch({kind,onSelect,excludeIds=[],mailboxId,purpose='assignment'}:{kind:'user'|'group';onSelect:(principal:SearchPrincipal)=>void;excludeIds?:string[];mailboxId?:string;purpose?:'assignment'|'signature'}) {
  const tr=useI18n()
  const [query,setQuery]=useState('')
  const [results,setResults]=useState<SearchPrincipal[]>([])
  const [total,setTotal]=useState(0)
  const [busy,setBusy]=useState(false)
  useEffect(()=>{
    let alive=true
    const timeout=setTimeout(async()=>{
      setBusy(true)
      try {
        const data = mailboxId ?
          await get<Paginated<User|AccessGroup>>(`/mailboxes/${mailboxId}/assignable-principals?kind=${kind}&purpose=${purpose}&limit=25&q=${encodeURIComponent(query)}`) :
          kind==='user' ? await get<Paginated<User>>(`/users?paginated=true&limit=25&q=${encodeURIComponent(query)}`) :
          await get<Paginated<AccessGroup>>(`/access-groups?paginated=true&limit=25&q=${encodeURIComponent(query)}`)
        if(!alive)return
        setTotal(data.total)
        setResults(data.items.map(x=>kind==='user' ?
          {id:x.id,name:`${(x as User).first_name} ${(x as User).last_name}`.trim()|| (x as User).username,
           secondary:`${(x as User).username} · ${(x as User).email}`,active:x.active,role:(x as User).role} :
          {id:x.id,name:(x as AccessGroup).name,secondary:(x as AccessGroup).source,active:x.active}))
      }catch{if(alive){setResults([]);setTotal(0)}}finally{if(alive)setBusy(false)}
    },270)
    return()=>{alive=false;clearTimeout(timeout)}
  },[kind,query,mailboxId,purpose])
  return <div className="principal-picker">
    <label className="field"><span>{tr(kind==='user'?'Cerca utente da aggiungere':'Cerca gruppo da aggiungere')}</span>
      <UiSearchInput value={query} onChange={e=>setQuery(e.target.value)} placeholder={tr('Nome, username o email')} aria-label={tr(kind==='user'?'Cerca utenti':'Cerca gruppi')}/></label>
    <div className="principal-results" role="listbox" aria-label={tr('Risultati ricerca')}>
      {results.filter(p=>p.active&&!excludeIds.includes(p.id)).map(p=><button key={p.id} type="button" role="option" aria-selected={false} onClick={()=>onSelect(p)}>
        <span><strong>{p.name}</strong><br/><small>{p.secondary}</small></span><span aria-hidden="true">+</span>
      </button>)}
      {!busy && results.every(p=>excludeIds.includes(p.id)||!p.active) && <div className="ui-note">{tr('Nessun risultato disponibile')}</div>}
    </div>
    <small className="tiny-text" aria-live="polite">{busy?tr('Ricerca in corso...'):`${total} ${tr('risultati')}`}</small>
  </div>
}
