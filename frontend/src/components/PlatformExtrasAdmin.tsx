import { useEffect,useState } from 'react'
import { get,put,post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { UiActionBar,UiField,UiFieldActionRow,UiPanel } from './UiPrimitives'
type Policy={scoring:boolean;threshold:number;links:number;urgency:number;mismatch:number;attachment:number;dnsbl:number;zones:string[];rspamd:boolean}
const defaults:Policy={scoring:false,threshold:6,links:2,urgency:2,mismatch:2,attachment:5,dnsbl:4,zones:[],rspamd:false}
type Result={decision:string;match?:string;score?:number;signals?:Record<string,number>}
type Settings={spam_policy:Policy;reputation_enabled:boolean;reputation_allow:string[];reputation_block:string[]}
export function PlatformExtrasAdmin({notify}:{notify:(s:string)=>void}){
  const tr=useI18n(),[loaded,setLoaded]=useState(false),[busy,setBusy]=useState(false),[enabled,setEnabled]=useState(false),[allow,setAllow]=useState(''),[block,setBlock]=useState(''),[sender,setSender]=useState(''),[result,setResult]=useState<Result|null>(null)
  const [policy,setPolicy]=useState(defaults),[zones,setZones]=useState(''),[subject,setSubject]=useState(''),[body,setBody]=useState(''),[reply,setReply]=useState('')
  const apply=(r:Settings)=>{setPolicy(r.spam_policy);setZones(r.spam_policy.zones.join('\n'));setEnabled(r.reputation_enabled);setAllow(r.reputation_allow.join('\n'));setBlock(r.reputation_block.join('\n'));setLoaded(true)}
  useEffect(()=>{void get<Settings>('/platform-extras').then(apply).catch(e=>notify(String(e)))},[notify])
  const payload=()=>({spam_policy:{...policy,zones:zones.split(/\s+/).filter(Boolean)},reputation_enabled:enabled,reputation_allow:allow.split(/\s+/).filter(Boolean),reputation_block:block.split(/\s+/).filter(Boolean)})
  const test=async()=>{setBusy(true);setResult(null);try{setResult(await post<Result>('/platform-extras/reputation-test',{...payload(),subject,body,reply_to:reply,sender:sender.trim()}))}catch(e){notify(String(e))}finally{setBusy(false)}}
  useEffect(()=>{setResult(null)},[enabled,allow,block,sender,policy,zones,subject,body,reply])
  const save=async()=>{setBusy(true);try{apply(await put<Settings>('/platform-extras',payload()));notify(tr('Impostazioni salvate'))}catch(e){notify(String(e))}finally{setBusy(false)}}
  const weights={threshold:tr('Soglia spam'),links:tr('Link numerosi o con IP'),urgency:tr('Richieste urgenti o premi'),mismatch:tr('Dominio Reply-To diverso'),attachment:tr('Allegati a rischio'),dnsbl:tr('Presenza in DNSBL')}
  const valid=policy.threshold>=0.1&&Object.keys(weights).every(k=>Number(policy[k as keyof Policy])>=0&&Number(policy[k as keyof Policy])<=100)
  return <UiPanel embedded><div className="ui-section"><label className="ui-checkline"><input type="checkbox" disabled={busy} checked={enabled} onChange={e=>setEnabled(e.target.checked)}/>{tr('Abilita antispam')}</label>
    <label className="ui-checkline"><input type="checkbox" disabled={busy} checked={policy.scoring} onChange={e=>setPolicy({...policy,scoring:e.target.checked})}/>{tr('Usa punteggio spam')}</label>
    {policy.scoring&&<>
      <p>{tr('La posta ordinaria non gestita passa in Spam al raggiungimento della soglia. Le liste locali hanno precedenza.')}</p>
      <div className="ui-grid-two">{(Object.keys(weights) as (keyof typeof weights)[]).map(k=><UiField key={k} title={weights[k]}><input type="number" min={k==='threshold'?0.1:0} max={100} step="any" disabled={busy} value={Number.isNaN(policy[k])?'':policy[k]} onChange={e=>setPolicy({...policy,[k]:e.target.valueAsNumber})}/></UiField>)}</div>
      <UiField title={tr('Zone DNSBL')} help={tr('Fino a tre domini, uno per riga. La ricerca comunica il solo IP del server mittente tramite DNS. Verifica le condizioni del fornitore.')}><textarea rows={3} disabled={busy} value={zones} onChange={e=>setZones(e.target.value)}/></UiField>
      <label className="ui-checkline"><input type="checkbox" disabled={busy} checked={policy.rspamd} onChange={e=>setPolicy({...policy,rspamd:e.target.checked})}/>{tr('Somma il punteggio Rspamd')}</label>
      <p>{tr('Richiede il servizio locale rspamd sulla porta 11333 e gli invia il messaggio ordinario completo.')}</p>
    </>}
    <div className="ui-grid-two"><UiField title={tr('Mittenti consentiti')} help={tr('Un indirizzo email o dominio esatto per riga. La lista consentita prevale su quella bloccata. Non verifica l’identità del mittente.')}><textarea rows={5} disabled={busy} value={allow} onChange={e=>setAllow(e.target.value)}/></UiField><UiField title={tr('Mittenti bloccati')} help={tr('Un indirizzo email o dominio esatto per riga. Classifica come spam la nuova posta ordinaria non ancora gestita. I messaggi restano disponibili.')}><textarea rows={5} disabled={busy} value={block} onChange={e=>setBlock(e.target.value)}/></UiField></div>
    {policy.scoring&&<>
      <p>{tr('Simulazione locale senza allegati, DNSBL o Rspamd')}</p>
      <UiField title={tr('Oggetto')}><input disabled={busy} value={subject} maxLength={4096} onChange={e=>setSubject(e.target.value)}/></UiField>
      <UiField title={tr('Testo di prova')}><textarea rows={3} disabled={busy} maxLength={65536} value={body} onChange={e=>setBody(e.target.value)}/></UiField>
      <UiField title={tr('Indirizzo Reply-To')}><input type="email" disabled={busy} value={reply} maxLength={254} onChange={e=>setReply(e.target.value)}/></UiField>
    </>}
    <UiFieldActionRow><UiField title={tr('Mittente da verificare')}><input type="email" disabled={busy} value={sender} onChange={e=>setSender(e.target.value)} maxLength={254}/></UiField><button type="button" className="btn btn-secondary" disabled={!valid||!loaded||busy||!sender.trim()} onClick={()=>void test()}>{tr('Verifica reputazione')}</button></UiFieldActionRow>{result&&<p role="status">{tr(({spam:'Spam',allow:'Mittente consentito',block:'Mittente bloccato: classificazione spam',neutral:'Nessuna corrispondenza',invalid:'Indirizzo non valido',disabled:'Liste antispam disabilitate'} as Record<string,string>)[result.decision]||'Verifica non disponibile')}{result.score!==undefined&&<> · {tr('Punteggio')} {result.score} / {policy.threshold}{Object.entries(result.signals||{}).map(([k,v])=><span key={k}> · {weights[k as keyof typeof weights]} +{v}</span>)}</>}{result.match&&` · ${result.match}`}</p>}</div><UiActionBar><button className="btn btn-primary" disabled={!valid||!loaded||busy} onClick={()=>void save()}>{tr('Salva')}</button></UiActionBar></UiPanel>
}

type Gateway={enabled:boolean;gateway_url:string;project_id:string;app_id:string;client_api_key:string}
export function AndroidGatewayAdmin({notify}:{notify:(s:string)=>void}){
  const tr=useI18n(),[draft,setDraft]=useState<Gateway|null>(null),[busy,setBusy]=useState(false),[ready,setReady]=useState<boolean|null>(null),[dirty,setDirty]=useState(false)
  const path='/platform-extras/android'
  useEffect(()=>{void get<Gateway>(path).then(setDraft).catch(e=>notify(String(e)))},[notify])
  if(!draft)return <p role="status">{tr('Caricamento…')}</p>
  const change=(patch:Partial<Gateway>)=>{setDraft({...draft,...patch});setReady(null);setDirty(true)}
  const save=async()=>{setBusy(true);try{setDraft(await put<Gateway>(path,draft));setDirty(false);notify(tr('Impostazioni salvate'))}catch(e){notify(String(e))}finally{setBusy(false)}}
  const probe=async()=>{setBusy(true);try{setReady((await get<{ready:boolean}>(path+'/status')).ready)}catch(e){notify(String(e))}finally{setBusy(false)}}
  const fields={gateway_url:tr('URL HTTPS del gateway'),project_id:tr('ID progetto Firebase'),app_id:tr('ID app Android'),client_api_key:tr('Chiave API client Firebase')}
  return <UiPanel embedded><div className="ui-section">
    <label className="ui-checkline"><input type="checkbox" checked={draft.enabled} disabled={busy} onChange={e=>change({enabled:e.target.checked})}/>{tr('Abilita gateway push Android')}</label>
    <p>{tr('Usa solo dati pubblici del client Firebase. Dopo una modifica i dispositivi devono registrarsi di nuovo.')}</p>
    <div className="ui-grid-two">{(Object.keys(fields) as (keyof typeof fields)[]).map(k=><UiField key={k} title={fields[k]}><input type={k==='gateway_url'?'url':'text'} autoComplete="off" disabled={busy} value={draft[k]} onChange={e=>change({[k]:e.target.value})}/></UiField>)}</div>
    {ready!==null&&<p role="status">{ready?tr('Gateway pronto'):tr('Gateway non disponibile o identità Firebase non corrispondente')}</p>}
    <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy||dirty||!draft.enabled} onClick={()=>void probe()}>{tr('Verifica gateway')}</button><button type="button" className="btn btn-primary" disabled={busy||!dirty} onClick={()=>void save()}>{tr('Salva')}</button></UiActionBar>
  </div></UiPanel>
}
