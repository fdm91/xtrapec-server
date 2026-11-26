import {useEffect,useState,type FormEvent} from 'react'
import {api,get,post,put} from '../lib/api'
import {useI18n} from '../lib/i18n'
import {UiActionBar,UiActionMenu,UiField,UiPanel,UiDisclosure} from './UiPrimitives'
import {RightsMatrix,rightsLabels,type MailboxRole,type RoleRights} from './RightsEditor'

const blank=():RoleRights=>({can_read:false,can_send:false,can_manage:false,can_bulk_send:false,can_download:false,can_workflow:false})
export function MailboxRolesAdmin({notify}:{notify:(message:string)=>void}){
 const tr=useI18n(),[roles,setRoles]=useState<MailboxRole[]>([]),[edit,setEdit]=useState<string|null>(null),[name,setName]=useState(''),[rights,setRights]=useState<RoleRights>(blank),[busy,setBusy]=useState(false)
 const load=async()=>{try{setRoles(await get<MailboxRole[]>('/mailbox-roles'))}catch(e){notify(String(e))}}
 useEffect(()=>{void load()},[])
 const start=(role?:MailboxRole)=>{setEdit(role?.id||'');setName(role?.name||'');setRights(role?{can_read:role.can_read,can_send:role.can_send,can_manage:role.can_manage,can_bulk_send:role.can_bulk_send,can_download:role.can_download,can_workflow:role.can_workflow,can_reply_only:role.can_reply_only,can_claim_unassigned:role.can_claim_unassigned}:blank())}
 const save=async(e:FormEvent)=>{e.preventDefault();setBusy(true);try{if(edit)await put(`/mailbox-roles/${edit}`,{...rights,name});else await post('/mailbox-roles',{...rights,name});setEdit(null);notify(tr('Ruolo PEC salvato'));await load()}catch(e){notify(String(e))}finally{setBusy(false)}}
 const remove=async(role:MailboxRole)=>{if(!window.confirm(tr('Eliminare questo ruolo PEC?')))return;setBusy(true);try{await api(`/mailbox-roles/${role.id}`,{method:'DELETE'});await load()}catch(e){notify(String(e))}finally{setBusy(false)}}
 return <UiPanel title={tr('Ruoli PEC')} actions={<button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>start()}>{tr('Nuovo ruolo')}</button>}>
 <p className="ui-help-text">{tr('Assegna i ruoli a utenti e gruppi nelle autorizzazioni delle singole caselle.')}</p>
 {edit!==null&&<form className="ui-fieldset" onSubmit={e=>void save(e)}><UiField title={tr('Nome ruolo')}><input required maxLength={120} value={name} onChange={e=>setName(e.target.value)}/></UiField><RightsMatrix value={rights} onChange={setRights} disabled={busy}/>{edit&&<p className="ui-help-text">{tr('Le modifiche si applicano a tutte le autorizzazioni collegate al ruolo.')}</p>}<UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>setEdit(null)}>{tr('Annulla')}</button><button type="submit" className="btn btn-primary" disabled={busy||!name.trim()}>{tr('Salva')}</button></UiActionBar></form>}
 <UiDisclosure title={tr('Ruoli predefiniti e personalizzati')}><div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Nome')}</th><th role="columnheader" scope="col">{tr('Permessi')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th></tr></thead><tbody role="rowgroup">{roles.map(r=><tr key={r.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Nome')}>{r.builtin?tr(r.name):r.name}</td><td role="cell" data-mobile-cell="field" data-label={tr('Permessi')}>{(Object.keys(rightsLabels) as (keyof typeof rightsLabels)[]).filter(k=>r[k]).map(k=>tr(rightsLabels[k])).join(' · ')||tr('Nessun permesso')}</td><td role="cell" data-mobile-cell="action" data-label={tr('Azioni')}>{r.builtin?<span className="ui-readonly-pill">{tr('Predefinito')}</span>:<UiActionMenu label={tr('Azioni')} items={[{label:tr('Modifica'),disabled:busy,onClick:()=>start(r)},{label:tr('Elimina'),danger:true,disabled:busy,onClick:()=>void remove(r)}]}/>}</td></tr>)}</tbody></table></div></UiDisclosure>
 </UiPanel>
}
