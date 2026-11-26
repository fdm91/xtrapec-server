import { useCallback, useEffect, useState } from 'react'
import { get, patch, post, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { ImapFolderDiscovery, type FolderMap } from './ImapFolderDiscovery'
import { UiPanel, UiActionBar } from './UiPrimitives'

type ArchiveInfo={configured:boolean;enabled:boolean;imap_host?:string;imap_port?:number;imap_security?:string;
  imap_username?:string;last_error?:string|null;last_sync_at?:string|null;
  folders:{id:string;remote_name:string;kind:string;enabled:boolean;imported_count:number;last_error:string|null}[]}

export function MailboxArchivePanel({mailboxId,notify}:{mailboxId:string;notify:(text:string)=>void}){
  const tr=useI18n()
  const [data,setData]=useState<ArchiveInfo|null>(null)
  const [values,setValues]=useState({imap_host:'',imap_port:993,imap_security:'ssl',imap_username:'',imap_password:''})
  const [mappings,setMappings]=useState<FolderMap[]>([])
  const [busy,setBusy]=useState(false)
  const reload=useCallback(()=>{void get<ArchiveInfo>(`/mailboxes/${mailboxId}/archive`).then(row=>{
    setData(row);setValues({imap_host:row.imap_host||'',imap_port:row.imap_port||993,
      imap_security:row.imap_security||'ssl',imap_username:row.imap_username||'',imap_password:''})
  }).catch(e=>notify(String(e)))},[mailboxId,notify])
  useEffect(()=>{reload()},[reload])
  const save=async()=>{
    setBusy(true)
    try{
      if(!data?.configured){
        if(!values.imap_password){notify(tr('Password IMAP archivio obbligatoria'));return}
        await put(`/mailboxes/${mailboxId}/archive`,{...values,enabled:mappings.length>0,folder_mappings:mappings})
      }else{
        // Re-enabling never rewrites the external IMAP identity or UID cursors.
        await patch(`/mailboxes/${mailboxId}/archive`,{
          imap_host:values.imap_host,imap_port:values.imap_port,imap_security:values.imap_security,
          imap_username:values.imap_username,...(values.imap_password?{imap_password:values.imap_password}:{})})
        for(const m of mappings){await post(`/mailboxes/${mailboxId}/archive/folders`,m)}
      }
      notify(tr('Archivio PEC aggiornato'));setMappings([]);reload()
    }catch(e){notify(String(e))}finally{setBusy(false)}
  }
  const toggle=async()=>{
    setBusy(true)
    try{await patch(`/mailboxes/${mailboxId}/archive`,{enabled:!data?.enabled});notify(tr('Stato archivio aggiornato'));reload()}
    catch(e){notify(String(e))}finally{setBusy(false)}
  }
  return <UiPanel title={tr('Archivio PEC esterno')}
    description={tr('Collega un archivio PEC separato, se disponibile.')}
    className="ui-folder-panel">
    <div className="ui-section-stack">
    <div className="ui-form-grid">
      <label className="field"><span>{tr('Host IMAP archivio')}</span><input value={values.imap_host} placeholder={tr("imaps.archivio.pec.it")} onChange={e=>setValues(v=>({...v,imap_host:e.target.value}))}/></label>
      <label className="field"><span>{tr('Porta IMAP archivio')}</span><input type="number" min="1" max="65535" value={values.imap_port} onChange={e=>setValues(v=>({...v,imap_port:Number(e.target.value)}))}/></label>
      <label className="field"><span>{tr('Sicurezza IMAP')}</span><select value={values.imap_security} onChange={e=>setValues(v=>({...v,imap_security:e.target.value}))}>
        <option value="ssl">{tr('SSL/TLS')}</option><option value="starttls">{tr('STARTTLS')}</option></select></label>
      <label className="field"><span>{tr('Username archivio')}</span><input value={values.imap_username} onChange={e=>setValues(v=>({...v,imap_username:e.target.value}))}/></label>
      <label className="field"><span>{tr(data?.configured?'Nuova password archivio (facoltativa)':'Password IMAP archivio')}</span>
        <input type="password" autoComplete="new-password" value={values.imap_password} onChange={e=>setValues(v=>({...v,imap_password:e.target.value}))}/></label>
    </div>
    {data?.configured&&<div className="ui-action-row"><span className="tag">{tr(data.enabled?'Sincronizzazione archivio attiva':'Sincronizzazione archivio disattiva')}</span>
      <button className="btn btn-secondary" disabled={busy} type="button" onClick={()=>void toggle()}>{tr(data.enabled?'Disabilita archivio':'Abilita archivio')}</button></div>}
    {data?.last_error&&<p className="error-text">{tr('Errore archivio')}: {data.last_error}</p>}
    {data?.folders.map(f=><div key={f.id} className="identity-access-row"><strong>{f.remote_name}</strong>
      <span className="tag">{tr(f.kind==='sent'?'Posta inviata':'Posta in arrivo')}</span>
      <small className="ui-help-text">{f.imported_count} {tr('importati')}</small>{f.last_error&&<span className="error-text">{f.last_error}</span>}</div>)}
    <ImapFolderDiscovery archive buttonLabel={tr('Rileva cartelle archivio')} endpoint={data?.configured?`/mailboxes/${mailboxId}/archive/discover`:'/mailboxes/imap/discover'}
      credentials={data?.configured?undefined:values} alreadyMapped={data?.folders.map(f=>f.remote_name)||[]}
      onSelection={(_p,folders)=>{setMappings(folders);notify(tr('Cartelle archivio selezionate'))}} notify={notify}/>
    {mappings.length>0&&<p className="ui-help-text">{mappings.length} {tr('nuove cartelle selezionate')}</p>}
    <UiActionBar><button className="btn btn-primary" type="button" disabled={busy||!values.imap_host||!values.imap_username}
      onClick={()=>void save()}>{tr('Salva archivio PEC')}</button></UiActionBar>
    </div>
  </UiPanel>
}
