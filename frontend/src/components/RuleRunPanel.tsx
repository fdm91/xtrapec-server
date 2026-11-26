import {useEffect,useRef,useState} from 'react'
import {Download} from 'lucide-react'
import {get,post,download} from '../lib/api'
import {useI18n,useLocale} from '../lib/i18n'
import {UiPanel,UiInfoDialog,UiActionBar} from './UiPrimitives'

type Job={id:string;rule_id:string;rule_name:string;mailbox_id:string;include_processed:boolean;status:string;total:number|null;confirmed_at:string|null;scanned:number;matched:number;changed:number;skipped:number;failed_count:number;error_code:string|null;report_available:boolean;updated_at:string}
const active=(job:Job|null)=>!!job&&['previewing','ready','queued','running'].includes(job.status)&&!(job.status==='ready'&&job.matched===0)
const executing=(job:Job)=>!!job.confirmed_at||['queued','running'].includes(job.status)||job.changed+job.skipped+job.failed_count>0
const reasons:Record<string,string>={operator_denied:'Operatore non più autorizzato',rule_changed:'Regola modificata o non più attiva',target_user_denied:'Utente destinatario non autorizzato',target_group_denied:'Gruppo destinatario non autorizzato',label_unavailable:'Etichetta non disponibile',validation_failed:'Validazione della regola o dei permessi non riuscita',processing_failed:'Errore di elaborazione; verificare i log tecnici'}

function statusLabel(job:Job):{label:string;style:string}{
  if(job.status==='ready'&&job.matched>0)return {label:'In attesa di conferma',style:'tag-unmanaged'}
  if(job.status==='queued')return {label:'In coda',style:'tag-unmanaged'}
  if(job.status==='previewing'||job.status==='running')return {label:'In corso',style:'tag-accepted'}
  if(job.status==='failed')return {label:'Fallita',style:'tag-error'}
  if(job.status==='cancelled')return {label:'Annullata',style:''}
  if(job.status==='expired')return {label:'Scaduta',style:'tag-unmanaged'}
  if(job.failed_count)return {label:'Completata con errori',style:'tag-unmanaged'}
  if(job.skipped)return {label:'Completata con avvisi',style:'tag-unmanaged'}
  return {label:'Completata',style:'tag-managed'}
}

/** The worker, not the browser, owns the job. Progress survives navigation/reload. */
export function RuleRunPanel({box,selected,onClose,notify}:{box:string;selected:{id:string;name:string}|null;onClose:()=>void;notify:(s:string)=>void}){
 const tr=useI18n(),locale=useLocale(),[job,setJob]=useState<Job|null>(null),[loaded,setLoaded]=useState(false),[include,setInclude]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const revision=useRef(0),mounted=useRef(true),inflight=useRef(false),mutating=useRef(false),statusRef=useRef<HTMLDivElement>(null)
 const path=`/workflow/mailboxes/${box}/rule-runs`
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;revision.current++}},[])
 useEffect(()=>{setInclude(false);setError('')},[selected?.id])
 useEffect(()=>{
   let live=true
   const load=async()=>{if(inflight.current||mutating.current)return;inflight.current=true;const rev=revision.current;try{const next=await get<Job|null>(`${path}/latest`);if(live&&rev===revision.current){setJob(next);setLoaded(true)}}catch(e){if(live&&rev===revision.current){setError(tr(e instanceof Error?e.message:String(e)));setLoaded(true)}}finally{inflight.current=false}}
   void load();const timer=window.setInterval(()=>{if(!document.hidden)void load()},2500)
   return()=>{live=false;window.clearInterval(timer)}
 },[path,tr])
 const request=async(fn:()=>Promise<Job>,close=false)=>{if(mutating.current)return;mutating.current=true;setBusy(true);setError('');revision.current++;try{const result=await fn();if(mounted.current){setJob(result);if(close){onClose();notify(tr('Anteprima regola richiesta'));window.requestAnimationFrame(()=>statusRef.current?.scrollIntoView({block:'nearest'}))}}}catch(e){if(mounted.current)setError(tr(e instanceof Error?e.message:String(e)))}finally{mutating.current=false;if(mounted.current){revision.current++;setBusy(false)}}}
 const downloadReport=async(j:Job)=>{if(mutating.current)return;mutating.current=true;setBusy(true);setError('');try{await download(`${path}/${j.id}/report.xlsx?lang=${locale}`,`XtraPEC-rule-run-${j.id}.xlsx`)}catch(e){if(mounted.current)setError(tr(e instanceof Error?e.message:String(e)))}finally{mutating.current=false;if(mounted.current)setBusy(false)}}
 const number=(n:number)=>n.toLocaleString(locale)
 const execution=job?executing(job):false
 const total=job?(execution?job.matched:job.total):null
 const processed=job?(execution?job.changed+job.skipped+job.failed_count:job.scanned):0
 const done=!!job&&(job.status==='completed'||job.status==='ready')
 // Count is fixed at preview start. Concurrent removals can reduce the actual scan;
 // the terminal state, not a guessed denominator, determines preview completion.
 const percentage=done?100:total===null?undefined:total===0?0:Math.min(99,Math.floor(100*processed/total))
 const state=job?statusLabel(job):null
 return <>
   {job&&state&&<div ref={statusRef}><UiPanel title={`${tr(execution?'Esecuzione regola':'Calcolo anteprima')} · ${job.rule_name}`}>
     <div className="ui-section-stack">
       <div className="ui-status-line"><strong>{tr(execution?'Applicazione della regola':'Analisi archivio')}</strong><span>{number(processed)}{total!==null?` / ${number(total)}`:''}{percentage!==undefined?` · ${percentage}%`:''}</span></div>
       <progress className="ui-quota-meter" max={100} value={percentage} aria-label={tr(execution?'Avanzamento esecuzione':'Avanzamento anteprima')} data-severity={job.status==='failed'?'critical':job.failed_count||job.skipped?'warning':undefined}/>
       <div className="ui-grid-two"><span>{tr('PEC esaminate')}: <strong>{number(job.scanned)}</strong></span><span>{tr('PEC interessate')}: <strong>{number(job.matched)}</strong></span>{execution&&<><span>{tr('PEC modificate')}: <strong>{number(job.changed)}</strong></span><span>{tr('PEC saltate')}: <strong>{number(job.skipped)}</strong></span><span>{tr('PEC fallite')}: <strong>{number(job.failed_count)}</strong></span>{!active(job)&&<span>{tr('PEC non elaborate')}: <strong>{number(Math.max(0,job.matched-processed))}</strong></span>}</>}</div>
       {!execution&&<p>{tr('Questa è soltanto una simulazione: nessuna PEC è stata modificata.')}</p>}
       {!execution&&done&&job.matched===0&&<p role="status" className="ui-health-status" data-state="online">{tr('Nessuna PEC da modificare. Anteprima completata automaticamente.')}</p>}
       {job.status==='ready'&&job.matched>0&&<p>{tr('Conferma per applicare la regola alle PEC indicate. Nessuna PEC è stata ancora modificata.')}</p>}
       {job.include_processed&&<p>{tr(execution?'Sono incluse anche PEC già assegnate, gestite o con risposta; le assegnazioni possono essere sostituite.':'La simulazione comprende anche PEC già assegnate, gestite o con risposta. Nessuna assegnazione viene sostituita durante l’anteprima.')}</p>}
       {execution&&<p>{tr('Le modifiche già completate restano valide. Le PEC cambiate dopo l’anteprima vengono saltate.')}</p>}
       {job.error_code&&<p role="alert">{tr(reasons[job.error_code]||'Errore di elaborazione; verificare i log tecnici')}</p>}
       <small>{tr('Ultimo aggiornamento')}: {new Date(job.updated_at).toLocaleString(locale)}</small>
       {error&&!selected&&<p role="alert">{error}</p>}
       <UiActionBar>
         {job.report_available&&<button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>void downloadReport(job)}><Download size={16}/>{tr('Scarica report Excel')}</button>}
         {active(job)&&<button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>{if(window.confirm(tr(execution?'Annullare l’esecuzione? Le modifiche già completate non saranno annullate.':'Annullare il calcolo dell’anteprima? Nessuna PEC verrà modificata.')))void request(()=>post<Job>(`${path}/${job.id}/cancel`))}}>{tr(execution?'Annulla esecuzione':'Annulla anteprima')}</button>}
         {job.status==='ready'&&job.matched>0&&<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>{if(window.confirm(`${tr('Confermare applicazione della regola?')} ${number(job.matched)} ${tr('PEC interessate')}`))void request(()=>post<Job>(`${path}/${job.id}/confirm`,{expected_count:job.matched}))}}>{tr('Conferma applicazione')}</button>}
         <span role="status" className={`tag ${state.style}`}>{tr(state.label)}</span>
       </UiActionBar>
     </div>
   </UiPanel></div>}
   {selected&&<UiInfoDialog title={tr('Esegui ora')} onClose={()=>{if(!busy)onClose()}}>
     <strong>{selected.name}</strong><p>{tr('La simulazione esamina soltanto la posta in arrivo già sincronizzata di questa casella. Le ricevute tecniche e le PEC con risposta in corso sono escluse. Viene applicata solo questa regola.')}</p>
     <label className="ui-checkline"><input type="checkbox" checked={include} onChange={e=>setInclude(e.target.checked)} disabled={busy}/>{tr('Includi anche PEC già assegnate o gestite')}</label>
     {include&&<p>{tr('La simulazione comprende anche PEC già assegnate, gestite o con risposta. Nessuna assegnazione viene sostituita durante l’anteprima.')}</p>}
     {active(job)&&<p role="alert">{tr('Una esecuzione regole è già attiva per questa casella')}</p>}{error&&<p role="alert">{error}</p>}
     <UiActionBar><button type="button" className="btn btn-primary" disabled={!loaded||busy||active(job)} onClick={()=>void request(()=>post<Job>(`/workflow/mailboxes/${box}/rules/${selected.id}/preview`,{include_processed:include}),true)}>{tr('Calcola anteprima')}</button></UiActionBar>
   </UiInfoDialog>}
 </>
}
