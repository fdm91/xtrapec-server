import { useCallback, useEffect, useState } from 'react'
import { get, patch, post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { ImapFolderDiscovery, type FolderMap } from './ImapFolderDiscovery'
import { UiPanel, UiInfoDialog } from './UiPrimitives'

// These are same-server IMAP subfolders, NOT the external paid PEC archive.
type Folder={id:string;remote_name:string;kind:'sent'|'inbound'|'archive';enabled:boolean;
  initial_sync_policy:string;imported_count:number;last_error:string|null;last_sync_at:string|null;
  initial_sync_completed_at:string|null;label_id?:string|null}

export function MailboxFolderPanel({mailboxId,primaryFolder,notify}:{mailboxId:string;primaryFolder:string;notify:(message:string)=>void}){
  const tr=useI18n()
  const [folders,setFolders]=useState<Folder[]>([])
  const [busy,setBusy]=useState(false)
  const [correction,setCorrection]=useState<{folder:Folder;target:'sent'|'inbound';eligible_messages:number;blocked_messages:number;blocked_reason:string|null;confirmation:string|null}|null>(null)
  const previewCorrection=async(folder:Folder)=>{
    const target=folder.kind==='sent'?'inbound':'sent'
    setBusy(true)
    try{const data=await get<{eligible_messages:number;blocked_messages:number;blocked_reason:string|null;confirmation:string|null}>(`/mailboxes/${mailboxId}/folders/${folder.id}/mapping-preview?target=${target}`);setCorrection({folder,target,...data})}
    catch(e){notify(String(e))}finally{setBusy(false)}
  }
  const applyCorrection=async()=>{
    if(!correction?.confirmation||busy)return
    setBusy(true)
    try{await post(`/mailboxes/${mailboxId}/folders/${correction.folder.id}/mapping-apply`,{target:correction.target,confirmation:correction.confirmation});setCorrection(null);load();notify(tr('Mappatura cartelle aggiornata'))}
    catch(e){setCorrection(null);notify(String(e))}finally{setBusy(false)}
  }
  const load=useCallback(()=>{void get<Folder[]>(`/mailboxes/${mailboxId}/folders`).then(setFolders).catch(e=>notify(String(e)))},[mailboxId,notify])
  useEffect(()=>{load()},[load])
  const addMappings=async(_primary:string,mappings:FolderMap[])=>{
    if(!mappings.length){notify(tr('Nessuna nuova cartella da aggiungere'));return}
    setBusy(true)
    try{
      for(const map of mappings){await post(`/mailboxes/${mailboxId}/folders`,{...map,enabled:true,initial_sync_policy:'none'})}
      load();notify(tr('Mappatura cartelle aggiornata'))
    }catch(e){load();notify(String(e))}finally{setBusy(false)}
  }
  const toggle=async(folder:Folder)=>{
    setBusy(true)
    try{await patch(`/mailboxes/${mailboxId}/folders/${folder.id}`,{enabled:!folder.enabled});load()}
    catch(e){notify(String(e))}finally{setBusy(false)}
  }
  const reconcile=async(folder:Folder)=>{
    setBusy(true)
    try{
      const result=await post<{renamed:boolean;linked:number;collision:boolean}>(`/mailboxes/${mailboxId}/folders/${folder.id}/labels/reconcile`)
      load();notify(result.collision?tr('Etichetta omonima: verifica le etichette della casella'):
        `${tr('Associazioni etichette aggiornate')}: ${result.linked}`)
    }catch(e){notify(String(e))}finally{setBusy(false)}
  }
  const revalidate=async(folder:Folder)=>{
    setBusy(true)
    try{await post(`/mailboxes/${mailboxId}/folders/${folder.id}/revalidate`);load();notify(tr('Cartella IMAP verificata senza modificare il cursore'))}
    catch(e){notify(String(e))}finally{setBusy(false)}
  }
  return <UiPanel title={tr('Cartelle IMAP e classificazione')}
    description={tr('Scegli quali cartelle sincronizzare e come visualizzarle.')}
    className="ui-folder-panel">
    <div className="ui-section-stack">
    {folders.map(folder=><div className="identity-access-row" key={folder.id}>
      <strong>{folder.remote_name}</strong><span className="tag">{tr(folder.kind==='sent'?'Posta inviata':'Posta in arrivo')}</span>
      <span className="ui-help-text">{folder.imported_count} {tr('importati')}{folder.last_error?` · ${tr('Errore sync')}: ${folder.last_error}`:''}</span>
      <button className="btn btn-secondary btn-sm" type="button" disabled={busy||Boolean(folder.last_error&&!folder.enabled)}
        onClick={()=>void toggle(folder)}>{tr(folder.enabled?'Disabilita sincronizzazione':'Abilita sincronizzazione')}</button>
      {folder.kind!=='sent'&&folder.label_id&&<button className="btn btn-secondary btn-sm" type="button" disabled={busy}
        onClick={()=>void reconcile(folder)}>{tr('Ricollega etichette')}</button>}
      <button className="btn btn-secondary btn-sm" type="button" disabled={busy} onClick={()=>void previewCorrection(folder)}>{tr('Correggi classificazione IMAP')}</button>
      {!folder.enabled&&folder.last_error&&<button className="btn btn-secondary btn-sm" type="button" disabled={busy}
        onClick={()=>void revalidate(folder)}>{tr('Rivalida cartella in sola lettura')}</button>}
    </div>)}
    <ImapFolderDiscovery buttonLabel={tr('Rileva cartelle della PEC')} endpoint={`/mailboxes/${mailboxId}/discover`} initialPrimary={primaryFolder} alreadyMapped={folders.map(f=>f.remote_name)}
      onSelection={(primary,maps)=>{if(primary!==primaryFolder){notify(tr('La cartella primaria già sincronizzata non può essere modificata senza migrazione assistita'));return}void addMappings(primary,maps)}} notify={notify}/>
    </div>
    {correction&&<UiInfoDialog title={tr('Correggi classificazione IMAP')} onClose={()=>{if(!busy)setCorrection(null)}} confirmLabel={tr('Applica mappatura cartelle')} onConfirm={correction.confirmation&&!busy?()=>void applyCorrection():undefined}>
      <p>{correction.folder.remote_name} → {tr(correction.target==='sent'?'Posta inviata':'Posta in arrivo')}</p>
      <p>{tr('PEC riclassificabili')}: {correction.eligible_messages}</p>
      {correction.blocked_reason&&<p role="alert">{tr(correction.blocked_reason==='message_conflict'?'Riclassificazione bloccata: alcuni messaggi hanno collegamenti o modifiche da preservare.':'Riclassificazione bloccata: è necessaria una verifica amministrativa.')} ({correction.blocked_messages})</p>}
    </UiInfoDialog>}
  </UiPanel>
}
