import { useEffect, useState } from 'react'
import { get, put, post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { UiActionBar, UiField, UiPanel } from './UiPrimitives'

type Settings={configured?:boolean;enabled:boolean;provider:'smtp'|'exchange'|'graph'|'exo_oauth';graph_tenant:string;graph_client:string;graph_secret?:string;graph_secret_configured?:boolean;host:string;port:number;security:'ssl'|'starttls';
 username:string;password?:string;from_address:string;send_new_mail:boolean;send_sync_errors:boolean;
 send_quota_alerts:boolean;quota_threshold_percent:number;password_configured?:boolean}
type Sent={id:string;kind:string;status:string;to_address:string;created_at:string;error_type:string|null}
const defaults:Settings={enabled:false,provider:'smtp',graph_tenant:'',graph_client:'',graph_secret:'',host:'',port:465,security:'ssl',username:'',password:'',from_address:'',
 send_new_mail:false,send_sync_errors:false,send_quota_alerts:false,quota_threshold_percent:90}

export function SystemMailAdmin({notify}:{notify:(message:string)=>void}){
  const tr=useI18n()
  const [form,setForm]=useState<Settings>(defaults)
  const [outbox,setOutbox]=useState<Sent[]>([])
  const [busy,setBusy]=useState(false)
  useEffect(()=>{void get<Settings>('/system-mail/settings').then(d=>setForm({...defaults,...d,password:'',graph_secret:''})).catch(e=>notify(String(e)))},[notify])
  const save=async()=>{
    setBusy(true)
    try{const {password,graph_secret,...values}=form
      const result=await put<Settings>('/system-mail/settings',{...values,...(password?{password}:{}),...(graph_secret?{graph_secret}:{})})
      setForm({...defaults,...result,password:'',graph_secret:''});notify(tr('Impostazioni notifiche email salvate'))
    }catch(e){notify(String(e))}finally{setBusy(false)}
  }
  const test=async()=>{
    setBusy(true)
    try{await post('/system-mail/test');notify(tr('Email di prova accettata dal servizio'))}
    catch(e){notify(String(e))}finally{setBusy(false)}
  }
  return <UiPanel embedded>
    <label className="ui-checkline"><input type="checkbox" checked={form.enabled} onChange={e=>setForm(v=>({...v,enabled:e.target.checked}))}/>{tr('Abilita notifiche email')}</label>
    <UiField title={tr('Trasporto notifiche')} help={tr('Seleziona SMTP TLS, Exchange Online OAuth2 oppure Microsoft Graph. Per OAuth2 SMTP autorizza SMTP.SendAsApp e il mittente in Exchange Online. Riguarda solo le email di sistema.')}><select value={form.provider} onChange={e=>setForm(v=>({...v,provider:e.target.value as Settings['provider']}))}><option value="smtp">{tr('SMTP')}</option><option value="exchange">{tr('Exchange (SMTP TLS)')}</option><option value="exo_oauth">{tr('Exchange Online (OAuth2 SMTP)')}</option><option value="graph">{tr('Microsoft Graph (Microsoft 365)')}</option></select></UiField>
    <UiField title={tr('Mittente notifiche')} help={tr('Indirizzo mittente autorizzato dal relay SMTP o dalla configurazione Microsoft Graph.')}><input type="email" value={form.from_address} onChange={e=>setForm(v=>({...v,from_address:e.target.value}))}/></UiField>
    {(form.provider==='graph'||form.provider==='exo_oauth')?<div className="ui-grid-two"><UiField title={tr('Tenant ID')} help={tr('Identificativo della directory Microsoft Entra (GUID). Non è il nome del dominio.')}><input value={form.graph_tenant} onChange={e=>setForm(v=>({...v,graph_tenant:e.target.value}))}/></UiField><UiField title={tr('Client ID')} help={tr('Identificativo applicazione (GUID) della registrazione Microsoft Entra autorizzata all’invio.')}><input value={form.graph_client} onChange={e=>setForm(v=>({...v,graph_client:e.target.value}))}/></UiField><UiField title={tr('Client secret')} help={tr('Valore del segreto dell’applicazione, non il suo ID. Lascia vuoto per conservare il segreto salvato.')}><input type="password" autoComplete="new-password" value={form.graph_secret||''} placeholder={tr('Lascia vuoto per non modificare')} onChange={e=>setForm(v=>({...v,graph_secret:e.target.value}))}/></UiField></div>:<div className="ui-grid-two">
      <UiField title={tr('Server SMTP di sistema')} help={tr('Nome DNS del server SMTP senza schema né porta. Esempio: smtp.example.org.')}><input value={form.host} onChange={e=>setForm(v=>({...v,host:e.target.value}))}/></UiField>
      <UiField title={tr('Porta SMTP')} help={tr('Porta TCP del relay. Tipicamente 465 con TLS implicito o 587 con STARTTLS, secondo il provider.')}><input type="number" min={1} max={65535} value={form.port} onChange={e=>setForm(v=>({...v,port:Number(e.target.value)}))}/></UiField>
      <UiField title={tr('Sicurezza SMTP')} help={tr('TLS implicito cifra dall’inizio. STARTTLS aggiorna la connessione prima dell’autenticazione. Non usare un relay non cifrato.')}><select value={form.security} onChange={e=>setForm(v=>({...v,security:e.target.value as 'ssl'|'starttls'}))}><option value="ssl">{tr("SSL/TLS")}</option><option value="starttls">{tr("STARTTLS")}</option></select></UiField>
      <label className="field"><span>{tr('Username SMTP di sistema')}</span><input autoComplete="off" value={form.username} onChange={e=>setForm(v=>({...v,username:e.target.value}))}/></label>
      <label className="field"><span>{tr('Password SMTP di sistema')}</span><input type="password" autoComplete="new-password" value={form.password||''} placeholder={tr('Lascia vuoto per non modificare')} onChange={e=>setForm(v=>({...v,password:e.target.value}))}/></label>
    </div>}
    <div className="ui-fieldset">
      {([['send_new_mail','Email per nuove PEC e assegnazioni'],['send_sync_errors','Email per errori di sincronizzazione'],['send_quota_alerts','Email per quota casella oltre soglia']] as const).map(([key,label])=><label className="ui-checkline" key={key}><input type="checkbox" checked={form[key]} onChange={e=>setForm(v=>({...v,[key]:e.target.checked}))}/>{tr(label)}</label>)}
    </div>
    <UiField title={tr('Soglia quota (%)')} help={tr('Percentuale di occupazione oltre la quale inviare l’avviso, se la quota IMAP è disponibile e gli avvisi sono abilitati.')}><input type="number" min={50} max={99} value={form.quota_threshold_percent} onChange={e=>setForm(v=>({...v,quota_threshold_percent:Number(e.target.value)}))}/></UiField>
    <UiActionBar><button className="btn btn-primary" disabled={busy} onClick={()=>void save()}>{tr('Salva impostazioni notifiche email')}</button>
      <button className="btn btn-secondary" disabled={busy||!form.enabled} onClick={()=>void test()}>{tr('Invia email di prova')}</button>
      <button className="btn btn-secondary" disabled={busy} onClick={()=>void get<Sent[]>('/system-mail/outbox').then(setOutbox).catch(e=>notify(String(e)))}>{tr('Consulta storico e coda notifiche')}</button></UiActionBar>
    <p className="ui-help-text">{tr('Le notifiche email disabilitate non vengono accodate. Lo storico degli invii o degli elementi soppressi rimane consultabile.')}</p>
    {outbox.length>0&&<div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Destinatari')}</th><th role="columnheader" scope="col">{tr('Tipo')}</th><th role="columnheader" scope="col">{tr('Stato')}</th></tr></thead><tbody role="rowgroup">{outbox.map(row=><tr key={row.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Destinatari')}>{row.to_address}</td><td role="cell" data-mobile-cell="field" data-label={tr('Tipo')}>{row.kind}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Stato')}>{row.status}</td></tr>)}</tbody></table></div>}
  </UiPanel>
}
