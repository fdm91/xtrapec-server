import {useEffect,useState} from 'react'
import {get,post} from '../lib/api'
import {useI18n,useLocale} from '../lib/i18n'
import {AdminStepUp,verifiedMutation,type ProviderAction} from './AdminStepUp'
import {UiPanel,UiField,UiActionBar,UiInfoDialog} from './UiPrimitives'

type Location={message_id:string;source_key:string;folder:string;validity:number;uid:number;size:number;subject:string;received_at?:string}
type Entry=Location&{id:string;state:string;restored_uid:number|null;error_code:string|null;updated_at:string}
type Status={enabled:boolean;days:number;generation:number;active:boolean;delete_blocked:string|null;restore_blocked:string|null;uncertain:boolean;candidates:Location[];entries:Entry[];more:boolean}
type Intent={action:ProviderAction;generation:number;enabled?:boolean;days?:number;message_id?:string;source_key?:string;validity?:number;uid?:number;entry_id?:string}
type Preview={target_id:string;items:Location[];expires_in:number;action:ProviderAction;enabled:boolean|null;days:number|null}
const states:Record<string,string>={
 delete_queued:'Cancellazione in coda',delete_blocked:'Cancellazione bloccata',delete_cancelled:'Cancellazione annullata',
 delete_attempted:'Cancellazione da verificare',delete_uncertain:'Esito cancellazione incerto',deleted:'Eliminata dal provider',
 restore_queued:'Ripristino in coda',append_attempted:'Ripristino da verificare',append_uncertain:'Esito ripristino incerto',restored:'Ripristinata sul provider'
}
const blockers:Record<string,string>={
 HostMonitorUnavailable:'Retention sospesa fino al ripristino del monitoraggio disco host',
 HostStorageFull:'Retention sospesa fino al rientro dello spazio usato entro il 95%',
 ProviderRetentionDisabled:'Retention provider non attiva',RecoveryBackupUnavailable:'Backup di recupero non disponibile',
 RecoveryRestoreProofRequired:'Necessario collaudo recente del ripristino completo',RecoveryStorageNotIndependent:'Archivio di recupero non indipendente',
 RecoveryStorageUnavailable:'Archivio di recupero non disponibile',RecoveryStorageUnsafe:'Archivio di recupero non sicuro'
}
export function ProviderRetentionPanel({mailboxId,messageId,notify}:{mailboxId:string;messageId?:string;notify:(message:string)=>void}){
 const tr=useI18n(),locale=useLocale()
 const basePath='/mailboxes/'+encodeURIComponent(mailboxId)+'/provider-retention'
 const [status,setStatus]=useState<Status|null>(null),[enabled,setEnabled]=useState(false),[days,setDays]=useState('0'),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const [revision,setRevision]=useState(0),[offset,setOffset]=useState(0),[pending,setPending]=useState<Preview|null>(null),[stepUp,setStepUp]=useState(false)
 useEffect(()=>{
  let alive=true
  setError('')
  void get<Status>(basePath+'?offset='+offset+(messageId?'&message_id='+encodeURIComponent(messageId):'')).then(s=>{
   if(alive){setStatus(s);setEnabled(s.enabled);setDays(String(s.days))}
  }).catch(e=>{if(alive){setStatus(null);setError(e instanceof Error?e.message:String(e))}})
  return()=>{alive=false}
 },[basePath,messageId,offset,revision])
 const refresh=()=>setRevision(v=>v+1)
 const preview=async(intent:Intent)=>{
  setBusy(true);setError('')
  try{setPending(await post<Preview>(basePath+'/preview',intent));setStepUp(false)}
  catch(e){setError(e instanceof Error?e.message:String(e))}
  finally{setBusy(false)}
 }
 const close=()=>{setPending(null);setStepUp(false)}
 const date=(v?:string)=>v?new Date(v).toLocaleString(locale==='it'?'it-IT':'en-GB'):'—'
 const title=tr('Conservazione PEC sul provider')
 const validDays=/^\d+$/.test(days)&&Number.isSafeInteger(Number(days))&&Number(days)<=36500
 const describe=(code:string)=>tr(blockers[code]||'Protezione recupero PEC non disponibile')+' ('+code+')'
 const canDelete=!!status&&status.enabled&&status.active&&!status.delete_blocked&&!status.uncertain
 const canRestore=!!status&&status.active&&!status.restore_blocked&&!status.uncertain
 const name=pending?.action==='provider-policy'?tr(pending.enabled?'Attiva cancellazione dal provider':'Disattiva cancellazione dal provider'):
  tr(pending?.action==='provider-delete'?'Cancella PEC dal server':'Ripristina PEC sul server')
 return <UiPanel title={messageId?undefined:title} embedded={!!messageId} description={tr('Le PEC originali e lo storico restano conservati in XtraPEC. Nessuna cancellazione locale.')}>
  <div className="ui-section-stack">
   {error&&<p role="alert" className="error-text">{tr(error)}</p>}
   {!status&&!error&&<p role="status">{tr('Caricamento...')}</p>}
   {status&&<>
    {status.delete_blocked&&<p role="status" className="ui-help-text">{describe(status.delete_blocked)}</p>}
    {status.uncertain&&<p role="alert" className="error-text">{tr('Riconciliazione PEC richiesta')}</p>}
    {!messageId&&<div className="ui-section-stack">
     <label className="ui-checkline"><input type="checkbox" checked={enabled} disabled={busy} onChange={e=>setEnabled(e.target.checked)}/>{tr('Cancella PEC dal server')}</label>
     <UiField title={tr('Giorni di conservazione sul server')} help={tr('0 = tutte le PEC già sincronizzate; N = PEC più vecchie di N giorni.')}><input type="number" min={0} max={36500} step={1} value={days} disabled={!enabled||busy} onChange={e=>setDays(e.target.value)}/></UiField>
     <UiActionBar><button type="button" className="btn btn-primary" disabled={busy||enabled&&!validDays||enabled===status.enabled&&(!enabled||Number(days)===status.days)||enabled&&(!status.active||!!status.delete_blocked||status.uncertain)}
      onClick={()=>void preview({action:'provider-policy',generation:status.generation,enabled,days:enabled?Number(days):status.days})}>{tr('Anteprima modifiche')}</button></UiActionBar>
    </div>}
    {status.enabled&&<><h3>{tr('PEC potenzialmente idonee')}</h3>
     <p className="ui-help-text">{tr('Prime 25 posizioni; il worker verifica nuovamente EML, identità IMAP e recuperabilità.')}</p>
     {!status.candidates.length&&<p className="ui-help-text">{tr('Nessuna PEC idonea')}</p>}
     {status.candidates.map(c=><div className="identity-access-row" key={c.source_key+':'+c.uid}><strong>{c.subject||tr('Senza oggetto')}</strong><small>{c.folder} · UID {c.uid} · {date(c.received_at)}</small>
      <button type="button" className="btn btn-secondary btn-sm" disabled={busy||!canDelete} onClick={()=>void preview({action:'provider-delete',generation:status.generation,message_id:c.message_id,source_key:c.source_key,validity:c.validity,uid:c.uid})}>{tr('Cancella PEC dal server')}</button></div>)}
    </>}
    <h3>{tr('Registro operazioni provider')}</h3>
    {!status.entries.length&&<p className="ui-help-text">{tr('Nessuna operazione registrata')}</p>}
    {status.entries.map(e=><div key={e.id} className="identity-access-row"><strong>{e.subject||tr('Senza oggetto')}</strong>
     <span className="tag">{tr(states[e.state]||'Verifica non disponibile')}</span><small>{e.folder} · UID {e.uid}{e.restored_uid?' → '+e.restored_uid:''} · {date(e.updated_at)}</small>
     {e.error_code&&<small className="error-text">{tr(blockers[e.error_code]||'Operazione non completata')} ({e.error_code})</small>}
     {e.state==='deleted'&&<button type="button" className="btn btn-secondary btn-sm" disabled={busy||!canRestore} onClick={()=>void preview({action:'provider-restore',generation:status.generation,entry_id:e.id})}>{tr('Ripristina PEC sul server')}</button>}</div>)}
    <UiActionBar>{offset>0&&<button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>setOffset(v=>Math.max(0,v-25))}>{tr('Precedente')}</button>}
     {status.more&&<button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>setOffset(v=>v+25)}>{tr('Successiva')}</button>}
     <button type="button" className="btn btn-secondary" disabled={busy} onClick={refresh}>{tr('Aggiorna')}</button></UiActionBar>
   </>}
  </div>
  {pending&&!stepUp&&<UiInfoDialog title={name} onClose={close} confirmLabel={tr('Conferma e verifica MFA')} onConfirm={()=>setStepUp(true)}>
   <div className="ui-section-stack">
    <p>{tr(pending.action==='provider-policy'?pending.enabled?'La regola vale anche per le future PEC idonee; l’anteprima è solo un campione.':'Le cancellazioni non iniziate saranno annullate; quelle già eseguite non verranno ripristinate automaticamente.':pending.action==='provider-delete'?'La PEC verrà rimossa esclusivamente dalla posizione IMAP verificata. La copia locale resterà disponibile.':'Il worker ripristinerà i byte EML originali via IMAP, solo dopo verifica della quota; non verrà inviata una nuova PEC.')}</p>
    {pending.action==='provider-policy'&&pending.enabled&&<strong className="error-text">{pending.days===0?tr('Attenzione: verranno considerate tutte le PEC già sincronizzate.'):tr('Giorni di conservazione sul server')+': '+pending.days}</strong>}
    {pending.items.map(c=><div className="identity-access-row" key={c.source_key+':'+c.uid}><strong>{c.subject||tr('Senza oggetto')}</strong><small>{c.folder} · UID {c.uid} · {Math.ceil(c.size/1024)} KiB</small></div>)}
    <p className="ui-help-text">{tr('L’anteprima scade dopo cinque minuti. L’esito reale è disponibile nel registro.')}</p>
   </div>
  </UiInfoDialog>}
  {pending&&stepUp&&<AdminStepUp action={pending.action} targetId={pending.target_id} name={name} basePath={basePath} onClose={close}
   onVerified={async proof=>{await verifiedMutation(basePath+'/confirm','POST',{action:pending.action,target_id:pending.target_id},proof);notify(tr('Richiesta registrata; verificare il registro operazioni.'));refresh()}}/>}
 </UiPanel>
}
