import { X } from 'lucide-react'
import { UiInfoDialog } from './UiPrimitives'
import { useCallback, useEffect, useState } from 'react'
import { get, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { PrincipalSearch, type SearchPrincipal } from './PrincipalSearch'

type Principal = {id:string;name:string}
type Assignments = {user_ids:string[];group_ids:string[];users:Principal[];groups:Principal[]}

/** PEC assignment ACL: one or many users and groups, with server-side validation. */
export function MessageAssignments({messageId,mailboxId,notify,onSaved}:{
  messageId:string;mailboxId:string;notify:(message:string)=>void;onSaved:()=>void
}) {
  const tr=useI18n()
  const [adminNotice,setAdminNotice]=useState(false)
  const [users,setUsers]=useState<Principal[]>([])
  const [groups,setGroups]=useState<Principal[]>([])
  const [busy,setBusy]=useState(false)
  const [loaded,setLoaded]=useState(false)
  const load=useCallback(async()=>{
    const data=await get<Assignments>(`/messages/${messageId}/assignments`)
    setUsers(data.users);setGroups(data.groups);setLoaded(true)
  },[messageId])
  useEffect(()=>{void load().catch(e=>notify(String(e)))},[load,notify])
  const add=(p:SearchPrincipal,kind:'user'|'group')=>{
    if(!loaded||busy)return
    if(kind==='user'&&p.role==='admin'){setAdminNotice(true);return}
    const item={id:p.id,name:p.name}
    if(kind==='user')setUsers(current=>current.some(x=>x.id===p.id)?current:[...current,item])
    else setGroups(current=>current.some(x=>x.id===p.id)?current:[...current,item])
  }
  const save=async()=>{
    if(!loaded||busy)return
    setBusy(true)
    try{
      await put(`/messages/${messageId}/assignments`,{user_ids:users.map(x=>x.id),group_ids:groups.map(x=>x.id)})
      notify(tr('Assegnazioni salvate'))
      await load();onSaved()
    }catch(e){notify(String(e))}finally{setBusy(false)}
  }
  return <div id="message-assignments" className="drawer-management ui-section-stack"><h3>{tr('Assegnatari PEC')}</h3>
    <p className="tiny-text">{tr('Solo utenti e gruppi autorizzati alla casella possono ricevere assegnazioni.')}</p>
    <div className="ui-form-grid">
      <div><PrincipalSearch kind="user" mailboxId={mailboxId} onSelect={p=>add(p,'user')} excludeIds={users.map(x=>x.id)}/></div>
      <div><PrincipalSearch kind="group" mailboxId={mailboxId} onSelect={p=>add(p,'group')} excludeIds={groups.map(x=>x.id)}/></div>
    </div>
    <div className="principal-picked"><strong>{tr('Utenti assegnati')} ({users.length})</strong>
      {users.map(x=><span className="recipient-chip" key={x.id}><span>{x.name}</span><button type="button" aria-label={`${tr("Rimuovi")} ${x.name}`} title={tr("Rimuovi")} onClick={()=>setUsers(v=>v.filter(item=>item.id!==x.id))} disabled={busy}><X size={14}/></button></span>)}</div>
    <div className="principal-picked"><strong>{tr('Gruppi assegnati')} ({groups.length})</strong>
      {groups.map(x=><span className="recipient-chip" key={x.id}><span>{x.name}</span><button type="button" aria-label={`${tr("Rimuovi")} ${x.name}`} title={tr("Rimuovi")} onClick={()=>setGroups(v=>v.filter(item=>item.id!==x.id))} disabled={busy}><X size={14}/></button></span>)}</div>
    <div className="action-group"><button type="button" className="btn btn-primary" disabled={busy||!loaded} onClick={()=>void save()}>{tr('Salva assegnazioni')}</button></div>
    {adminNotice&&<UiInfoDialog title={tr('Utente amministratore')} description={tr('L’utente è amministratore e dispone già di piena visibilità delle caselle PEC.')} onClose={()=>setAdminNotice(false)}/>}
  </div>
}
