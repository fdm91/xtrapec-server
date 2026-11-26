import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { ShieldCheck, RefreshCw, LogOut } from 'lucide-react'
import { api, get, post, put } from '../lib/api'
import { useI18n, useLocale } from '../lib/i18n'
import type { Paginated, User } from '../lib/types'
import { UiDisclosure, UiField, UiPanel, UiPageTitle, UiActionBar } from './UiPrimitives'
import { SecurityFactors } from './SecurityFactors'
import { Pagination } from './Pagination'

type Policy = {duration_minutes:number;remember_enabled:boolean;remember_default:boolean}
type ActiveSession = {id:string;current:boolean;created_at:string;expires_at:string;remembered:boolean;setup_only:boolean;login_ip:string|null;user_agent:string|null}
const message=(e:unknown)=>e instanceof Error?e.message:String(e)

export function SessionPolicyAdmin({notify}:{notify:(s:string)=>void}){
  const tr=useI18n(),[policy,setPolicy]=useState<Policy|null>(null),[busy,setBusy]=useState(false)
  const saved=useRef<Policy|null>(null)
  useEffect(()=>{let active=true;void get<Policy>('/auth/session-policy').then(data=>{if(active){saved.current=data;setPolicy(data)}}).catch(e=>{if(active)notify(message(e))});return()=>{active=false}},[notify])
  const save=async(e:FormEvent)=>{e.preventDefault();if(!policy||busy)return
    if(saved.current?.remember_enabled&&!policy.remember_enabled&&!window.confirm(tr('Disabilitare Ricordami termina anche le sessioni persistenti già attive. Continuare?')))return
    setBusy(true);try{const updated=await put<Policy>('/auth/session-policy',policy);saved.current=updated;setPolicy(updated);notify(tr('Impostazioni sessioni salvate'))}catch(e){notify(message(e))}finally{setBusy(false)}}
  if(!policy)return <p role="status">{tr('Impostazioni sessioni non ancora disponibili')}</p>
  return <form className="stack-form" onSubmit={save}>
    <UiField title={tr('Durata sessione (minuti)')} help={tr('Scadenza assoluta delle nuove sessioni ordinarie: da 1 a 43200 minuti. Ricordami, se consentito e selezionato, dura 30 giorni.')}><input type="number" required min={1} max={43200} step={1} value={Number.isFinite(policy.duration_minutes)?policy.duration_minutes:''} onChange={e=>setPolicy(v=>v?{...v,duration_minutes:e.target.valueAsNumber}:v)}/></UiField>
    <div className="ui-pref-checks"><label className="ui-checkline"><input type="checkbox" checked={policy.remember_enabled} onChange={e=>setPolicy(v=>v?{...v,remember_enabled:e.target.checked,remember_default:e.target.checked&&v.remember_default}:v)}/>{tr('Mostra Ricordami al login')}</label>
    <label className="ui-checkline"><input type="checkbox" checked={policy.remember_default} disabled={!policy.remember_enabled} onChange={e=>setPolicy(v=>v?{...v,remember_default:e.target.checked}:v)}/>{tr('Preseleziona Ricordami al login')}</label></div>
    <p className="muted-line">{tr('La durata ordinaria si applica ai nuovi accessi. Disabilitare Ricordami revoca le sessioni persistenti. Non modifica i requisiti MFA.')}</p>
    <UiActionBar><button type="submit" className="btn btn-primary" disabled={busy||!Number.isInteger(policy.duration_minutes)||policy.duration_minutes<1||policy.duration_minutes>43200}>{tr('Salva impostazioni sessioni')}</button></UiActionBar>
  </form>
}

export function SecurityPage({user,onUser,notify}:{user:User;onUser:(u:User)=>void;notify:(s:string)=>void}){
  const tr=useI18n(),locale=useLocale()
  const [oldPassword,setOldPassword]=useState(''),[newPassword,setNewPassword]=useState(''),[passwordBusy,setPasswordBusy]=useState(false)
  const [sessions,setSessions]=useState<Paginated<ActiveSession>|null>(null),[busy,setBusy]=useState(false),[offset,setOffset]=useState(0),[limit]=useState(20),[error,setError]=useState(false)
  const revision=useRef(0)
  const load=useCallback(async()=>{const seq=++revision.current;setBusy(true);setError(false);try{const data=await get<Paginated<ActiveSession>>(`/auth/sessions?offset=${offset}&limit=${limit}`);if(seq===revision.current){if(offset>0&&data.items.length===0){setOffset(0)}else setSessions(data)}}catch(e){if(seq===revision.current){setError(true);notify(message(e))}}finally{if(seq===revision.current)setBusy(false)}},[offset,limit,notify])
  useEffect(()=>{void load();return()=>{revision.current++}},[load])
  const fmt=(s:string)=>new Intl.DateTimeFormat(locale==='it'?'it-IT':'en-GB',{dateStyle:'short',timeStyle:'short'}).format(new Date(s))
  const changePassword=async(e:FormEvent)=>{e.preventDefault();if(passwordBusy)return;setPasswordBusy(true);try{await post('/auth/password',{current_password:oldPassword,new_password:newPassword});setOldPassword('');setNewPassword('');notify(tr('Password aggiornata'));void load()}catch(e){notify(message(e))}finally{setPasswordBusy(false)}}
  const revoke=async(id?:string)=>{if(busy||!window.confirm(tr(id?'Terminare questa sessione?':'Terminare tutte le altre sessioni?')))return
    setBusy(true);try{if(id)await api(`/auth/sessions/${encodeURIComponent(id)}`,{method:'DELETE'});else await post('/auth/sessions/revoke-others');notify(tr('Sessioni aggiornate'));await load()}catch(e){notify(message(e));setBusy(false)}}
  return <div className="page-stack"><div className="page-heading"><UiPageTitle page="security"/></div>
    <UiDisclosure title={tr('Protezione account')}>
      {user.account_source==='ldap'?<p>{tr('La password LDAP si modifica nella directory')}</p>:<form className="stack-form" onSubmit={changePassword}>
        <UiField title={tr('Password attuale')}><input type="password" required autoComplete="current-password" value={oldPassword} onChange={e=>setOldPassword(e.target.value)}/></UiField>
        <UiField title={tr('Nuova password')}><input type="password" required minLength={10} autoComplete="new-password" value={newPassword} onChange={e=>setNewPassword(e.target.value)}/></UiField>
        <UiActionBar><button className="btn btn-primary" type="submit" disabled={passwordBusy}><ShieldCheck size={16}/>{tr('Cambia password')}</button></UiActionBar>
      </form>}
    </UiDisclosure>
    <UiDisclosure title={tr('Autenticazione a più fattori')}><SecurityFactors user={user} onUser={onUser} notify={notify} embedded/></UiDisclosure>
    <UiPanel title={tr('Sessioni attive')} actions={<button className="btn btn-secondary" type="button" disabled={busy} onClick={()=>void load()}><RefreshCw size={16}/>{tr('Aggiorna')}</button>}>
      <p className="muted-line">{tr('Le sessioni restano valide fino alla scadenza o alla revoca. L’indirizzo IP può appartenere al proxy; il browser è dichiarato dal dispositivo.')}</p>
      {error&&<p role="alert">{tr('Impossibile caricare le sessioni')}</p>}
      {!sessions&&!error&&<p role="status">{tr('Caricamento sessioni…')}</p>}
      {sessions&&<><div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Browser / dispositivo')}</th><th role="columnheader" scope="col">{tr('IP connessione')}</th><th role="columnheader" scope="col">{tr('Accesso effettuato')}</th><th role="columnheader" scope="col">{tr('Scadenza')}</th><th role="columnheader" scope="col">{tr('Stato')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th></tr></thead>
      <tbody role="rowgroup">{sessions.items.map(row=><tr role="row" key={row.id}><td role="cell" data-mobile-cell="primary" data-label={tr('Browser / dispositivo')}>{row.user_agent||tr('Non disponibile')}</td><td role="cell" data-mobile-cell="field" data-label={tr('IP connessione')}>{row.login_ip||tr('Non disponibile')}</td><td role="cell" data-mobile-cell="field" data-label={tr('Accesso effettuato')}>{fmt(row.created_at)}</td><td role="cell" data-mobile-cell="field" data-label={tr('Scadenza')}>{fmt(row.expires_at)}</td><td role="cell" data-mobile-cell="field" data-label={tr('Stato')}><div className="ui-session-status">{row.current&&<span className="tag tag-managed">{tr('Sessione corrente')}</span>}<span className="tag">{tr(row.setup_only?'Configurazione MFA':row.remembered?'Ricordami':'Ordinaria')}</span></div></td><td role="cell" data-mobile-cell="action" data-label={tr('Azioni')}>{!row.current&&<button className="btn btn-danger btn-sm" type="button" disabled={busy} onClick={()=>void revoke(row.id)}><LogOut size={16}/>{tr('Termina sessione')}</button>}</td></tr>)}</tbody></table></div>
      {sessions.items.length===0&&<p>{tr('Nessuna sessione attiva')}</p>}
      <Pagination total={sessions.total} offset={offset} pageSize={limit} onChange={setOffset}/>
      <UiActionBar><button className="btn btn-danger" type="button" disabled={busy||sessions.total<=1} onClick={()=>void revoke()}>{tr('Termina tutte le altre sessioni')}</button></UiActionBar></>}
    </UiPanel>
  </div>
}
