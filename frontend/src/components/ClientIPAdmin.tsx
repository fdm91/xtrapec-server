import { useEffect,useState } from 'react'
import { get,post,put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { UiActionBar,UiField,UiPanel } from './UiPrimitives'
type Config={source:'peer'|'xff'|'x-real-ip';trusted_proxies:string[]}
type Result={ip:string|null;peer:string|null;source:string;reason:string}
export function ClientIPAdmin({notify}:{notify:(message:string)=>void}){
  const tr=useI18n(),[source,setSource]=useState<Config['source']>('peer'),[networks,setNetworks]=useState(''),[loaded,setLoaded]=useState(false),[busy,setBusy]=useState(false),[result,setResult]=useState<Result|null>(null)
  useEffect(()=>{void get<Config>('/client-ip/settings').then(r=>{setSource(r.source);setNetworks(r.trusted_proxies.join('\n'));setLoaded(true)}).catch(e=>notify(String(e)))},[notify])
  const payload=()=>({source,trusted_proxies:networks.split(/[\s,;]+/).filter(Boolean)})
  const action=async(save:boolean)=>{setBusy(true);try{if(save){await put('/client-ip/settings',payload());notify(tr('Configurazione IP salvata'))}setResult(await post<Result>('/client-ip/test',payload()))}catch(e){notify(e instanceof Error?tr(e.message):String(e))}finally{setBusy(false)}}
  return <UiPanel embedded><UiField title={tr('Fonte indirizzo IP')} help={tr('Usa il peer diretto senza proxy. X-Forwarded-For è consigliato con una catena di reverse proxy configurati e attendibili. X-Real-IP richiede che il proxy immediato sovrascriva il valore.')}><select value={source} onChange={e=>{setSource(e.target.value as Config['source']);setResult(null)}}><option value="peer">{tr('Connessione diretta (peer)')}</option><option value="xff">{tr('X-Forwarded-For')}</option><option value="x-real-ip">{tr('X-Real-IP')}</option></select></UiField>
  {source!=='peer'&&<UiField title={tr('Proxy attendibili (IP o CIDR)')} help={tr('Inserisci solo gli IP o le reti dedicate ai proxy sotto il tuo controllo, una per riga. Esempio: 172.26.0.4/32. Per X-Forwarded-For includi tutti i proxy intermedi effettivi. Non autorizzare reti client o Internet.')}><textarea rows={4} value={networks} onChange={e=>{setNetworks(e.target.value);setResult(null)}}/></UiField>}
  <UiActionBar><button type="button" className="btn btn-secondary" disabled={!loaded||busy} onClick={()=>void action(false)}>{tr('Verifica IP')}</button><button type="button" className="btn btn-primary" disabled={!loaded||busy} onClick={()=>void action(true)}>{tr('Salva')}</button></UiActionBar>
  {result&&<div className="ui-section" role="status"><h3>{tr('Risultato verifica IP')}</h3><p>{tr('IP rilevato')}: <strong>{result.ip||'—'}</strong></p><p>{tr('Peer diretto')}: {result.peer||'—'}</p><p>{tr('Fonte utilizzata')}: {result.source}</p><p>{tr(({direct:'Connessione diretta',untrusted_peer:'Peer non attendibile: header ignorati',missing_or_invalid_header:'Header mancante o non valido: uso peer diretto',trusted_header:'Header del proxy attendibile',trusted_chain:'Catena di proxy attendibili',all_hops_trusted:'Tutti gli hop risultano proxy: controlla le reti configurate'} as Record<string,string>)[result.reason]||result.reason)}</p></div>}
  <p className="ui-help-text">{tr('Il test usa la configurazione corrente del modulo, anche prima del salvataggio. Gli IP delle sessioni storiche non vengono riscritti.')}</p></UiPanel>
}
