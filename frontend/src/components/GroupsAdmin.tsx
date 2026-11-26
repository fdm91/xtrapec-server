import {MfaPolicyDialog} from './StrongAuthAdmin'
import { UiSearchInput } from './UiPrimitives'
import { useCallback, useEffect, useState } from 'react'
import { Plus, X } from 'lucide-react'
import { api, get, patch, post, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { Mailbox, Paginated } from '../lib/types'
import { Pagination } from './Pagination'
import { RetirementDialog } from './RetirementDialog'
import { PrincipalSearch } from './PrincipalSearch'
import { RightsEditor, type Rights } from './RightsEditor'
import { UiActionBar, UiActionMenu, UiField, UiFieldActionRow, UiPanel, UiFilterDialog, useDialogFocus } from './UiPrimitives'

type Group = {id:string;name:string;source:'local'|'ldap';active:boolean;strong_auth_policy?:string|null;member_ids:string[];grants:Rights[]}
type GroupRow=Pick<Group,'id'|'name'|'source'|'active'>&{member_count:number}
type Member = {id:string;name:string;username:string;email:string}
type Mode = 'edit'|'members'|'rights'
export function GroupsAdmin({mailboxes,notify}:{mailboxes:Mailbox[];notify:(message:string)=>void}){
  const tr=useI18n(),[rows,setRows]=useState<GroupRow[]>([]),[total,setTotal]=useState(0),[offset,setOffset]=useState(0),[limit,setLimit]=useState(20),[q,setQ]=useState(''),[name,setName]=useState(''),[adding,setAdding]=useState(false),[busy,setBusy]=useState(false)
  const [mfaTarget,setMfaTarget]=useState<Group|null>(null)
  const [retiring,setRetiring]=useState<GroupRow|null>(null)
  const [selected,setSelected]=useState<Group|null>(null),[mode,setMode]=useState<Mode|null>(null),[editName,setEditName]=useState(''),[member,setMember]=useState(''),[members,setMembers]=useState<Member[]>([]),[memberTotal,setMemberTotal]=useState(0),[memberOffset,setMemberOffset]=useState(0),[memberLimit,setMemberLimit]=useState(20)
  const load=useCallback(async()=>{const r=await get<Paginated<GroupRow>>(`/access-groups?paginated=true&summary=true&q=${encodeURIComponent(q)}&offset=${offset}&limit=${limit}`);setRows(r.items);setTotal(r.total)},[q,offset,limit])
  useEffect(()=>{let alive=true;void load().catch(e=>{if(alive)notify(String(e))});return()=>{alive=false}},[load,notify])
  const loadMembers=useCallback(async(id:string)=>{const data=await get<Paginated<Member>>(`/access-groups/${id}/members?offset=${memberOffset}&limit=${memberLimit}`);setMembers(data.items);setMemberTotal(data.total)},[memberOffset,memberLimit])
  const [adminNotice,setAdminNotice]=useState(false)
  const id=selected?.id
  useEffect(()=>{if(mode==='members'&&id)void loadMembers(id).catch(e=>notify(String(e)))},[mode,id,loadMembers,notify])
  const close=()=>{setMode(null);setSelected(null);setMembers([]);setMember('');setMemberOffset(0);setAdminNotice(false)}
  const ref=useDialogFocus<HTMLElement>(!!mode&&!!selected,close,busy)
  const guard=async(fn:()=>Promise<void>)=>{setBusy(true);try{await fn()}catch(e){notify(e instanceof Error?tr(e.message):String(e))}finally{setBusy(false)}}
  const open=(g:GroupRow,m:Mode)=>void guard(async()=>{const detail=await get<Group>(`/access-groups/${g.id}`);setSelected(detail);setEditName(detail.name);setMembers([]);setMemberTotal(0);setMember('');setMemberOffset(0);setMode(m)})
  const reloadGroup=async()=>{if(selected){setSelected(await get<Group>(`/access-groups/${selected.id}`));await load();if(mode==='members')await loadMembers(selected.id)}}
  const title=adminNotice?tr('Utente amministratore'):mode==='edit'?tr('Modifica gruppo'):mode==='members'?tr('Utenti assegnati'):tr('Permessi')
  return <UiPanel title={tr('Elenco gruppi')} actions={<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>setAdding(v=>!v)}><Plus size={16}/>{tr('Nuovo gruppo')}</button>}>
    <div className="ui-section-stack">
      <UiFilterDialog title={`${tr('Filtri')} · ${q?1:0}`}><UiField title={tr('Cerca gruppi')}><UiSearchInput value={q} placeholder={tr('Nome gruppo')} onChange={e=>{setQ(e.target.value);setOffset(0)}}/></UiField></UiFilterDialog>
      {adding&&<UiFieldActionRow><UiField title={tr('Nome gruppo')}><input value={name} onChange={e=>setName(e.target.value)} maxLength={160}/></UiField><button type="button" className="btn btn-primary" disabled={busy||!name.trim()} onClick={()=>void guard(async()=>{await post('/access-groups',{name:name.trim()});setName('');setAdding(false);await load();notify(tr('Gruppo creato'))})}>{tr('Crea gruppo')}</button></UiFieldActionRow>}

      <div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Nome gruppo')}</th><th role="columnheader" scope="col">{tr('Tipo')}</th><th role="columnheader" scope="col">{tr('Stato')}</th><th role="columnheader" scope="col">{tr('Membri del gruppo')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th></tr></thead><tbody role="rowgroup">{rows.map(g=><tr key={g.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Nome gruppo')}><strong>{g.name}</strong></td><td role="cell" data-mobile-cell="field" data-label={tr('Tipo')}>{tr(g.source==='ldap'?'LDAP':'Locale')}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Stato')}><span className={`tag ${g.active?'tag-managed':'tag-error'}`}>{tr(g.active?'Attivo':'Disabilitato')}</span></td><td role="cell" data-mobile-cell="field" data-label={tr('Membri del gruppo')}>{g.member_count}</td><td role="cell" data-mobile-cell="action" data-label={tr('Azioni')}><UiActionMenu label={tr('Azioni')} items={[{label:tr('Modifica'),onClick:()=>open(g,'edit'),disabled:busy||g.source!=='local'},{label:tr('Utenti assegnati'),onClick:()=>open(g,'members'),disabled:busy},{label:tr('Permessi'),onClick:()=>open(g,'rights'),disabled:busy},{label:tr('Policy MFA'),onClick:()=>void guard(async()=>setMfaTarget(await get<Group>(`/access-groups/${g.id}`))),disabled:busy},{label:tr('Elimina'),danger:true,onClick:()=>setRetiring(g),disabled:busy}]}/></td></tr>)}</tbody></table></div>
      <Pagination total={total} offset={offset} pageSize={limit} onChange={setOffset} onPageSizeChange={v=>{setLimit(v);setOffset(0)}}/>
    </div>
    {mfaTarget&&<MfaPolicyDialog kind="groups" id={mfaTarget.id} name={mfaTarget.name} initial={mfaTarget.strong_auth_policy??null} onClose={()=>setMfaTarget(null)} onSaved={()=>void load()} notify={notify}/>}
    {retiring&&<RetirementDialog kind="group" id={retiring.id} name={retiring.name} notify={notify} onClose={()=>setRetiring(null)} onSaved={()=>void load()}/>}
    {selected&&mode&&<div className="action-modal-backdrop" role="presentation" onMouseDown={e=>{if(!busy&&e.target===e.currentTarget)close()}}><section ref={ref} tabIndex={-1} className="action-modal surface-panel ui-section-stack" role="dialog" aria-modal="true" aria-label={title}><div className="panel-head"><h2>{title}</h2><button type="button" className="icon-button" disabled={busy} onClick={close} aria-label={tr('Chiudi')}><X size={20}/></button></div><p><strong>{selected.name}</strong></p>
      {mode==='edit'&&<form className="ui-fieldset" onSubmit={e=>{e.preventDefault();void guard(async()=>{await patch(`/access-groups/${selected.id}`,{name:editName.trim()});await load();notify(tr('Gruppo aggiornato'));close()})}}><UiField title={tr('Nome gruppo')}><input required value={editName} onChange={e=>setEditName(e.target.value)} maxLength={160}/></UiField><UiActionBar><button type="submit" className="btn btn-primary" disabled={busy||!editName.trim()}>{tr('Salva')}</button></UiActionBar></form>}
      {adminNotice?<><p role="status">{tr('L’utente è amministratore e dispone già di piena visibilità delle caselle PEC.')}</p><UiActionBar><button type="button" className="btn btn-primary" onClick={()=>setAdminNotice(false)}>{tr('OK')}</button></UiActionBar></>:mode==='members'&&<div className="ui-section-stack">{selected.source==='local'?<div className="ui-section-stack"><PrincipalSearch kind="user" excludeIds={selected.member_ids} onSelect={p=>{if(p.role==='admin'){setMember('');setAdminNotice(true)}else setMember(p.id)}}/><UiActionBar><button type="button" className="btn btn-primary" disabled={busy||!member} onClick={()=>void guard(async()=>{await put(`/access-groups/${selected.id}/members/${member}`,{});setMember('');await reloadGroup()})}>{tr('Aggiungi membro')}</button></UiActionBar></div>:<p>{tr('Appartenenza LDAP gestita dalla directory')}</p>}
        <div className="ui-table-wrap"><table className="ui-responsive-table ui-table-compact" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Utente')}</th><th role="columnheader" scope="col">{tr('Email')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th></tr></thead><tbody role="rowgroup">{members.map(m=><tr key={m.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Utente')}>{m.name}<small className="ui-help-text"> {m.username}</small></td><td role="cell" data-mobile-cell="field" data-label={tr('Email')}>{m.email}</td><td role="cell" data-mobile-cell="action" data-label={tr('Azioni')}>{selected.source==='local'&&<button type="button" className="btn btn-danger btn-sm" disabled={busy} onClick={()=>void guard(async()=>{await api(`/access-groups/${selected.id}/members/${m.id}`,{method:'DELETE'});await reloadGroup()})}>{tr('Rimuovi membro')}</button>}</td></tr>)}</tbody></table></div><Pagination total={memberTotal} offset={memberOffset} pageSize={memberLimit} onChange={setMemberOffset} onPageSizeChange={v=>{setMemberLimit(v);setMemberOffset(0)}}/></div>}
      {mode==='rights'&&<div className="ui-section-stack">{mailboxes.map(box=><UiPanel key={box.id} title={box.name}><RightsEditor value={selected.grants.find(x=>x.mailbox_id===box.id)||{mailbox_id:box.id,can_read:false,can_send:false,can_manage:false,can_bulk_send:false}} onSave={async rights=>guard(async()=>{await put(`/access-groups/${selected.id}/mailboxes`,rights);await reloadGroup();notify(tr('Permessi salvati'))})}/></UiPanel>)}</div>}
    </section></div>}
  </UiPanel>
}
