import { useEffect, useState } from 'react'
import { get } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { UiActionBar, UiField } from './UiPrimitives'

export type Rights = {mailbox_id:string;can_read:boolean;can_send:boolean;can_manage:boolean;can_bulk_send:boolean;can_download?:boolean|null;can_workflow?:boolean|null;can_reply_only?:boolean;can_claim_unassigned?:boolean;role_id?:string|null}
export type RoleRights=Omit<Rights,'mailbox_id'|'role_id'>
export type MailboxRole=RoleRights & {id:string;name:string;builtin:boolean}
let pendingRoles:Promise<MailboxRole[]>|undefined
function fetchRoles(){
 if(!pendingRoles)pendingRoles=get<MailboxRole[]>('/mailbox-roles').finally(()=>{pendingRoles=undefined})
 return pendingRoles
}
export const rightsLabels={can_read:'Lettura',can_send:'Invio',can_manage:'Gestione',can_bulk_send:'Invii massivi',can_download:'Download',can_workflow:'Modifica stati ed etichette',can_reply_only:'Solo risposta alle PEC visibili',can_claim_unassigned:'Presa in carico PEC non assegnate'} as const
export const explicitRights=(r:RoleRights):RoleRights=>({...r,can_download:r.can_download??(r.can_read||r.can_manage),can_workflow:r.can_workflow??((r.can_read||r.can_manage)&&(r.can_send||r.can_manage))})
export function RightsMatrix({value,onChange,disabled=false}:{value:RoleRights;onChange:(v:RoleRights)=>void;disabled?:boolean}){
 const tr=useI18n(), rights=explicitRights(value)
 const change=(key:keyof typeof rightsLabels,checked:boolean)=>{
  const next={...rights,[key]:checked}
  if(key==='can_manage'&&checked){next.can_read=true;next.can_send=true}
  if(key==='can_reply_only'&&checked){next.can_read=true;next.can_send=false;next.can_manage=false;next.can_bulk_send=false}
  if((key==='can_manage'||key==='can_send')&&checked)next.can_reply_only=false
  if(key==='can_claim_unassigned'&&checked)next.can_read=true
  if(!next.can_read&&!next.can_manage){next.can_reply_only=false;next.can_claim_unassigned=false}
  if(!next.can_send&&!next.can_manage)next.can_bulk_send=false
  if(!next.can_read&&!next.can_manage){next.can_download=false;next.can_workflow=false}
  onChange(next)
 }
 return <div className="ui-pref-checks" aria-label={tr('Permessi')}>{(Object.keys(rightsLabels) as (keyof typeof rightsLabels)[]).map(key=><label className="ui-checkline" key={key}><input type="checkbox" disabled={disabled||((key==='can_read'||key==='can_send')&&rights.can_manage)||((key==='can_download'||key==='can_workflow')&&!rights.can_read&&!rights.can_manage)||(key==='can_bulk_send'&&!rights.can_send&&!rights.can_manage)} checked={Boolean((rights.can_manage&&(key==='can_read'||key==='can_send'))||rights[key])} onChange={e=>change(key,e.target.checked)}/>{tr(rightsLabels[key])}</label>)}</div>
}
export function RightsEditor({value,onSave,disabled=false}:{value:Rights;onSave:(value:Rights)=>Promise<void>;disabled?:boolean}) {
 const tr=useI18n()
 const [rights,setRights]=useState(value),[roles,setRoles]=useState<MailboxRole[]>([]),[busy,setBusy]=useState(false),[failed,setFailed]=useState(false)
 useEffect(()=>setRights(value),[value])
 useEffect(()=>{let alive=true;void fetchRoles().then(r=>{if(alive)setRoles(r)}).catch(()=>{if(alive)setFailed(true)});return()=>{alive=false}},[])
 const selectRole=(id:string)=>{
   if(!id){setRights(v=>({...v,role_id:null}));return}
   const role=roles.find(r=>r.id===id)
   if(role)setRights({...value,can_read:role.can_read,can_send:role.can_send,can_manage:role.can_manage,can_bulk_send:role.can_bulk_send,can_download:role.can_download,can_workflow:role.can_workflow,can_reply_only:role.can_reply_only,can_claim_unassigned:role.can_claim_unassigned,role_id:id})
 }
 const save=async()=>{setBusy(true);try{await onSave(rights)}finally{setBusy(false)}}
 return <div className="ui-fieldset"><UiField title={tr('Ruolo PEC')}><select disabled={disabled||busy||failed} value={rights.role_id||''} onChange={e=>selectRole(e.target.value)}><option value="">{tr('Permessi manuali')}</option>{roles.map(r=><option key={r.id} value={r.id}>{r.builtin?tr(r.name):r.name}</option>)}</select></UiField>
 {failed&&<p className="error-text" role="alert">{tr('Impossibile leggere i ruoli PEC')}</p>}
 <RightsMatrix value={rights} disabled={disabled||busy||Boolean(rights.role_id)} onChange={v=>setRights({...rights,...v,role_id:null})}/>
 <UiActionBar><button type="button" className="btn btn-primary btn-sm" onClick={()=>void save()} disabled={disabled||busy||Boolean(rights.role_id&&failed)}>{tr(busy?'Salvataggio...':'Salva permessi')}</button></UiActionBar></div>
}
