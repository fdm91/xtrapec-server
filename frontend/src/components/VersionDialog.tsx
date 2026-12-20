import {useEffect,useState} from 'react'
import {RefreshCw} from 'lucide-react'
import {get,post} from '../lib/api'
import {useI18n,useLocale} from '../lib/i18n'
import {UiDetailList,UiInfoDialog} from './UiPrimitives'

type ReleaseInfo={version:string;notes:{it:string[];en:string[]};channel:string;architecture:string|null;automatic:boolean;updates:{state:string;latest_version:string|null;checked_at:string|null;digests:Record<string,string>;release_url?:string;dockerhub_url?:string;upgrade?:{state:string;steps:{version:string;schema:string;url:string;postgres_major_change:boolean}[]}}}
const upgradeStates:Record<string,string>={direct:'Aggiornamento diretto',checkpoint:'Passaggi intermedi obbligatori',unsupported:'Percorso di aggiornamento non supportato',unverified:'Compatibilità non verificabile'}
const states:Record<string,string>={checking:'Verifica già in corso',stale:'Dati non recenti',not_checked:'Verifica non ancora eseguita',not_configured:'Repository Docker Hub non configurato',not_published:'Release pubblica non disponibile',inconsistent:'Immagini pubbliche non allineate',rate_limited:'Limite richieste Docker Hub raggiunto',unavailable:'Verifica aggiornamenti non disponibile',available:'Aggiornamento disponibile',current:'Versione pubblica corrispondente',ahead:'Versione installata più recente di quella pubblica'}
export function VersionDialog({onClose,admin=false}:{onClose:()=>void;admin?:boolean}){
 const tr=useI18n(),locale=useLocale(),[data,setData]=useState<ReleaseInfo|null>(null),[busy,setBusy]=useState(true),[failed,setFailed]=useState(false)
 useEffect(()=>{let live=true;get<ReleaseInfo>('/release').then(r=>{if(live)setData(r)}).catch(()=>{if(live)setFailed(true)}).finally(()=>{if(live)setBusy(false)});return()=>{live=false}},[])
 const check=async()=>{setBusy(true);setFailed(false);try{setData(await post<ReleaseInfo>('/release/check'))}catch{setFailed(true)}finally{setBusy(false)}}
 return <UiInfoDialog title={tr('Informazioni su XtraPEC')} onClose={onClose}>
   {data&&<><UiDetailList items={[{label:tr('Versione installata'),value:data.version},{label:tr('Ultima versione pubblicata'),value:data.updates.latest_version||'—'},{label:tr('Canale'),value:data.channel},{label:tr('Architettura'),value:data.architecture||'—'},{label:tr('Verifica automatica'),value:tr(data.automatic?'Attiva':'Disattivata')},{label:tr('Ultima verifica'),value:data.updates.checked_at?new Date(data.updates.checked_at).toLocaleString(locale==='it'?'it-IT':'en-GB'):'—',wide:true}]}/>
   <p role="status" className="ui-health-status" data-state={failed?'stale':data.updates.state==='available'?'degraded':data.updates.state==='current'?'online':'unknown'}>{tr(failed?states.unavailable:states[data.updates.state]||states.unavailable)}</p>
   {data.updates.state==='available'&&<div><h3>{tr('Percorso di aggiornamento')}</h3>
     {admin&&<div className="note-warning" role="note">
       <strong>{tr('Crea e verifica un backup prima di aggiornare.')}</strong>
       {' '}<a href={`https://github.com/fdm91/xtrapec-server/blob/stable/docs/content/${locale}/backup.md`} target="_blank" rel="noopener noreferrer">{tr('Guida al backup e al ripristino')}</a>
     </div>}
     <p>{tr(upgradeStates[data.updates.upgrade?.state||'unverified']||upgradeStates.unverified)}</p>
     {data.updates.upgrade?.steps.length? <ol>{data.updates.upgrade.steps.map(step=><li key={step.version}><a href={step.url} target="_blank" rel="noopener noreferrer">{step.version}</a>{step.postgres_major_change&&<> — {tr('Migrazione PostgreSQL obbligatoria')}</>}</li>)}</ol>:null}
     <p>{data.updates.release_url&&<a href={data.updates.release_url} target="_blank" rel="noopener noreferrer">{tr('Note di rilascio')}</a>}</p>
     {data.updates.release_url&&data.updates.latest_version&&
       <p><a href={`https://github.com/fdm91/xtrapec-server/blob/v${encodeURIComponent(data.updates.latest_version)}/docs/content/${locale}/upgrade.md`} target="_blank" rel="noopener noreferrer">{tr('Guida di aggiornamento')}</a></p>}
     <p>{data.updates.dockerhub_url&&<a href={data.updates.dockerhub_url} target="_blank" rel="noopener noreferrer">{tr('Immagini su Docker Hub')}</a>}</p>
   </div>}
   <div><h3>{tr('Note di rilascio')}</h3>{data.notes[locale].length?<ul>{data.notes[locale].map(note=><li key={note}>{note}</li>)}</ul>:<p>{tr('Note di rilascio non disponibili')}</p>}</div></>}
   {failed&&<p role="alert">{tr('Verifica aggiornamenti non disponibile')}</p>}
   {!data&&busy&&<p role="status">{tr('Caricamento…')}</p>}
   <button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>void check()}><RefreshCw size={16}/>{tr('Verifica aggiornamenti')}</button>
 </UiInfoDialog>
}
