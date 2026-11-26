import {useEffect,useRef,useState,type FormEvent} from 'react'
import {createPortal} from 'react-dom'
import {KeyRound,ShieldCheck,X} from 'lucide-react'
import {post,reloadSessionContext} from '../lib/api'
import {useI18n,useLocale} from '../lib/i18n'
import {authenticatePasskey} from '../lib/webauthn'
import type {ImpersonationPreview,User} from '../lib/types'
import {UiActionBar,UiField,useDialogFocus} from './UiPrimitives'

type Challenge={challenge_token:string;methods:string[];options:Record<string,unknown>|null}

export function ImpersonationDialog({target,onClose}:{target:User;onClose:()=>void}){
  const tr=useI18n()
  const [challenge,setChallenge]=useState<Challenge|null>(null)
  const [chosen,setChosen]=useState('')
  const method=challenge?.methods.includes(chosen)?chosen:challenge?.methods.includes('passkey')&&challenge.options?'passkey':'totp'
  const [code,setCode]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const ref=useDialogFocus<HTMLElement>(true,onClose,busy)
  const begin=async()=>{setBusy(true);setError('');setCode('');try{
    setChosen('');setChallenge(await post<Challenge>('/auth/impersonation/begin',{target_id:target.id}))
  }catch(e){setError(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}
  const started=useRef(false)
  useEffect(()=>{if(!started.current){started.current=true;void begin()}},[])
  const verify=async(method:'totp'|'passkey')=>{
    if(!challenge||busy)return
    setBusy(true);setError('');try{
      const payload=method==='totp'?{code}:{credential:await authenticatePasskey(challenge.options!)}
      await post('/auth/impersonation/verify',{challenge_token:challenge.challenge_token,method,...payload})
      // Full reload clears all previous administrator workspace state.
      reloadSessionContext()
    }catch(e){setCode('');setError(e instanceof Error?e.message:String(e));setBusy(false)}
  }
  const confirm=(event:FormEvent)=>{event.preventDefault();void verify('totp')}
  return createPortal(<div className="action-modal-backdrop" role="presentation" onMouseDown={e=>{if(!busy&&e.target===e.currentTarget)onClose()}}><section ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={tr('Impersona utente')} className="action-modal surface-panel ui-section-stack">
    <div className="ui-panel-heading"><h2>{tr('Impersona utente')}</h2><button type="button" className="icon-button" disabled={busy} onClick={onClose} aria-label={tr('Chiudi')}><X size={20}/></button></div>
    <strong>{target.first_name} {target.last_name} ({target.username})</strong>
    <p>{tr('Verifica la visibilità con i permessi reali dell’utente, senza modificarne i dati. La sessione dura al massimo 15 minuti.')}</p>
    <p>{tr('Conferma con un nuovo codice TOTP o con la tua passkey amministrativa.')}</p>
    {error&&<p role="alert">{tr(error)}</p>}
    {!challenge&&<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>void begin()}><ShieldCheck size={16}/>{tr(busy?'Caricamento...':'Avvia verifica forte')}</button>}
    {method==='totp'&&challenge?.methods.includes('totp')&&<form className="ui-fieldset" onSubmit={confirm}><UiField title={tr('Codice a 6 cifre')}><input required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,''))}/></UiField><button type="submit" className="btn btn-primary" disabled={busy||code.length!==6}>{tr('Verifica codice')}</button></form>}
    {method==='passkey'&&challenge?.options&&<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>void verify('passkey')}><KeyRound size={16}/>{tr('Conferma con passkey')}</button>}
    {challenge?.methods.includes('totp')&&challenge.methods.includes('passkey')&&challenge.options&&<UiField title={tr('Usa un altro metodo')}><select value={method} disabled={busy} onChange={e=>{setChosen(e.target.value);setCode('')}}><option value="passkey">{tr('Passkey')}</option><option value="totp">{tr('App di autenticazione (TOTP)')}</option></select></UiField>}
    {challenge&&<button type="button" className="btn btn-quiet" disabled={busy} onClick={()=>void begin()}>{tr('Rinnova verifica')}</button>}
    <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={onClose}>{tr('Annulla')}</button></UiActionBar>
  </section></div>,document.body)
}

export function ImpersonationBanner({preview,onStop}:{preview:ImpersonationPreview;onStop:()=>void}){
  const tr=useI18n(),locale=useLocale()
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const stop=async()=>{setBusy(true);setError('');try{await post('/auth/impersonation/stop');onStop()}catch(e){setError(e instanceof Error?e.message:String(e));setBusy(false)}}
  useEffect(()=>{if(!preview.active||!preview.expires_at)return;const delay=Math.max(0,preview.remaining_seconds*1000);const timer=window.setTimeout(()=>window.location.reload(),delay+1000);return()=>window.clearTimeout(timer)},[preview.active,preview.expires_at,preview.remaining_seconds])
  return <div className="ui-context-banner" role="region" aria-label={tr('Impersonificazione')}>
    <div><strong className="ui-health-status" data-state="degraded">{tr(preview.active?'Impersonificazione attiva':'Impersonificazione scaduta o non disponibile')}</strong>
      <p>{preview.target_username||'—'} · {tr('Sola consultazione')} · {tr('Amministratore')}: {preview.actor_username}</p>
      {preview.active&&preview.expires_at&&<p>{tr('Scadenza')}: {new Date(preview.expires_at).toLocaleTimeString(locale==='it'?'it-IT':'en-GB')}</p>}
      {error&&<p role="alert">{tr(error)}</p>}
    </div><button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>void stop()}>{tr('Torna ad amministratore')}</button>
  </div>
}
