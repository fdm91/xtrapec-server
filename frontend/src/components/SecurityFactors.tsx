import {AccountRecovery} from './AccountRecovery'
import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Check, KeyRound, LockKeyhole, Trash2 } from 'lucide-react'
import { get, post, api } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { authenticatePasskey, registerPasskey } from '../lib/webauthn'
import type { User } from '../lib/types'

type AuthStatus = { totp_enabled: boolean; mfa_required: boolean; effective_policy?: string; passkey_enabled: boolean; passkey_available: boolean; passkey_origin?: string; passkey_rp_id?: string;
  passkeys: { id: string; label: string; created_at: string }[] }
type Setup = { challenge_token: string; secret: string; otpauth_uri: string }
const message = (e: unknown) => e instanceof Error ? e.message : 'Operazione non riuscita'

export function SecurityFactors({ onUser, notify, firstSetup = false, embedded = false }: { user: User; onUser: (user: User) => void; notify: (message: string) => void; firstSetup?: boolean; embedded?: boolean }) {
  const tr = useI18n()
  const [status, setStatus] = useState<AuthStatus | null>(null)
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [setup, setSetup] = useState<Setup | null>(null)
  const [busy, setBusy] = useState(false)
  const [passkeyLabel, setPasskeyLabel] = useState('')
  const passkeyReady = Boolean(status?.passkey_available && window.isSecureContext && window.location.origin === status.passkey_origin)
  const load = useCallback(() => { void get<AuthStatus>('/auth/mfa/status').then(setStatus).catch(e => notify(message(e))) }, [notify])
  useEffect(load, [load])
  const startTotp = async () => { setBusy(true); try {
    const data = await post<Setup>('/auth/mfa/setup', {current_password:password})
    setSetup(data); setCode('')
  } catch(e) { notify(message(e)) } finally {setBusy(false)} }
  const confirmTotp = async (event: FormEvent) => { event.preventDefault(); if (!setup) return; setBusy(true)
    try { const data = await post<{user:User}>('/auth/mfa/confirm',{challenge_token:setup.challenge_token, code});
      onUser(data.user); setPassword(''); setCode(''); setSetup(null); load(); notify('MFA attivata')
    } catch(e){notify(message(e))} finally{setBusy(false)} }
  const beginPasskey = async () => {if(!passkeyLabel.trim()) {notify(tr('Inserisci un nome per la passkey'));return}setBusy(true);try{
    const start = await post<{challenge_token:string;options:Record<string,unknown>}>('/auth/passkeys/register/options')
    const credential = await registerPasskey(start.options)
    const result = await post<{user:User}>('/auth/passkeys/register/verify',{challenge_token:start.challenge_token,credential,label:passkeyLabel.trim()})
    onUser(result.user);setPasskeyLabel('');load();notify('Passkey registrata')
  }catch(e){notify(message(e))}finally{setBusy(false)}}
  const removePasskey = async(id:string)=>{if(!window.confirm(tr('Eliminare questa passkey?')))return;setBusy(true)
    try {await api(`/auth/passkeys/${id}`,{method:'DELETE',body:JSON.stringify({current_password:password})});load();notify('Passkey rimossa')}
    catch(e){notify(message(e))}finally{setBusy(false)}}
  const removeTotp = async()=>{setBusy(true);try{await post('/auth/mfa/disable',{current_password:password,code});setCode('');load();notify('MFA disattivata')}
    catch(e){notify(message(e))}finally{setBusy(false)}}
  return <section className={embedded?"ui-embedded-panel":"surface-panel factor-panel"}>
    <div className="panel-head"><div>{!embedded&&<h2>{tr('Autenticazione forte')}</h2>}
      <p>{tr(firstSetup?'Per continuare, configura MFA o una passkey.':'Gestisci i fattori di accesso al tuo account.')}</p></div>
      <span className={`tag ${status?.totp_enabled||status?.passkey_enabled?'tag-managed':'tag-error'}`}>{tr(status?.totp_enabled||status?.passkey_enabled?'Attiva':'Da configurare')}</span></div>
    <label className="field"><span>{tr('Password attuale')}</span><input type="password" value={password} autoComplete="current-password" onChange={e=>setPassword(e.target.value)} /></label>
    {status && <div className="factor-grid">
      <div className="factor-option"><h3>{tr('App di autenticazione (TOTP)')}</h3>
        <p>{tr('Codice a 6 cifre generato da un’app di autenticazione.')}</p>
        {status.totp_enabled ? <div className="factor-operations"><span className="tag tag-managed">{tr('Configurata')}</span>
          {!firstSetup&&<button type="button" className="btn btn-secondary" onClick={()=>void removeTotp()} disabled={busy||!password||code.length!==6}>{tr('Disattiva TOTP')}</button>}</div>:
          <button type="button" className="btn btn-primary" onClick={()=>void startTotp()} disabled={busy||!password}>{tr('Configura TOTP')}</button>}
        {setup && <form className="stack-form" onSubmit={confirmTotp}>
          <p>{tr('Salva la chiave nell’app di autenticazione e inserisci il codice generato.')}</p>
          <code className="factor-secret">{setup.secret}</code>
          <a href={setup.otpauth_uri}>{tr('Apri nell’app di autenticazione')}</a>
          <label className="field"><span>{tr('Codice di verifica')}</span><input inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,''))}/></label>
          <button className="btn btn-primary" disabled={busy||code.length!==6} type="submit"><Check size={16}/>{tr('Conferma TOTP')}</button>
        </form>}
        {status.totp_enabled&&!firstSetup&&<label className="field"><span>{tr('Codice TOTP per disattivazione')}</span><input inputMode="numeric" maxLength={6} value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,''))}/></label>}
      </div>
      <div className="factor-option"><h3>{tr('Passkey')}</h3>
        <p>{tr('Usa un autenticatore o una chiave di sicurezza per confermare l’accesso.')}</p>
        {passkeyReady?<div className="stack-form"><label className="field"><span>{tr('Nome della passkey')}</span><input value={passkeyLabel} maxLength={100} onChange={e=>setPasskeyLabel(e.target.value)} placeholder={tr('Ad esempio: Portatile lavoro')} /></label><button type="button" className="btn btn-primary" disabled={busy||!passkeyLabel.trim()} onClick={()=>void beginPasskey()}>{tr('Aggiungi passkey')}</button></div>:
          <p className="muted-line">{tr(status.passkey_available?'Per configurare una passkey, apri XtraPEC dall’origine HTTPS configurata sul server.':'Passkey non configurate sul server: impostare origin e RP ID HTTPS.')}</p>}
        {status.passkeys.map(key=><div className="factor-passkey" key={key.id}><KeyRound size={16}/><span>{key.label}</span>
          <button type="button" className="icon-button" onClick={()=>void removePasskey(key.id)} disabled={busy||!password} aria-label={tr('Rimuovi passkey')}><Trash2 size={16}/></button></div>)}
      </div>
    </div>}
  </section>
}

export function LoginSecondFactor({ challenge, methods, onLogged, notify, onBack }: {
  challenge: string; methods: string[]; onLogged: (user:User)=>void; notify:(message:string)=>void; onBack:()=>void }) {
  const tr = useI18n(); const [code,setCode]=useState('');const [busy,setBusy]=useState(false)
  const [chosen,setChosen]=useState('');const [emailSent,setEmailSent]=useState(false);const [emailCode,setEmailCode]=useState('');
  const [token,setToken]=useState(challenge);const [available,setAvailable]=useState(methods);const [recover,setRecover]=useState(false)
  const completed=(result:{user?:User;mfa_required?:boolean;challenge_token?:string;methods?:string[]})=>{
    if(result.mfa_required&&result.challenge_token){setToken(result.challenge_token);setAvailable(result.methods||[]);setChosen('');setEmailSent(false);setEmailCode('');setCode('')}
    else if(result.user)onLogged(result.user)
  }
  const verify = async(event:FormEvent)=>{event.preventDefault();setBusy(true);try{
    const result = await post<{user?:User;mfa_required?:boolean;challenge_token?:string;methods?:string[]}>('/auth/mfa/login',{challenge_token:token,code});completed(result)
  }catch(e){notify(message(e))}finally{setBusy(false)}}
  const usePasskey = async()=>{setBusy(true);try{
    const data = await post<{options:Record<string,unknown>}>('/auth/passkeys/login/options',{challenge_token:token})
    const credential = await authenticatePasskey(data.options)
    const result = await post<{user?:User;mfa_required?:boolean;challenge_token?:string;methods?:string[]}>('/auth/passkeys/login/verify',{challenge_token:token,credential})
    completed(result)
  }catch(e){notify(message(e))}finally{setBusy(false)}}
  const method=available.includes(chosen)?chosen:available.includes('passkey')?'passkey':available.includes('totp')?'totp':'email'
  const requestEmail=async()=>{setBusy(true);try{await post('/auth/mfa/email/request',{challenge_token:token});setEmailSent(true)}catch(e){notify(message(e))}finally{setBusy(false)}}
  const verifyEmail=async(e:FormEvent)=>{e.preventDefault();setBusy(true);try{completed(await post('/auth/mfa/email/verify',{challenge_token:token,code:emailCode.trim()}))}catch(err){notify(message(err))}finally{setBusy(false)}}
  if(recover)return <AccountRecovery kind="mfa" challenge={token} onBack={onBack} notify={notify}/>
  return <div className="second-factor"><LockKeyhole size={30}/><h2>{tr('Verifica accesso')}</h2>
    {method==='totp'&&<form onSubmit={verify}><label className="field"><span>{tr('Codice a 6 cifre')}</span>
      <input autoFocus required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,''))}/></label>
      <button className="btn btn-primary" disabled={busy||code.length!==6}>{tr('Verifica codice')}</button></form>}
    {method==='passkey'&&<button className="btn btn-primary" type="button" disabled={busy} onClick={()=>void usePasskey()}><KeyRound size={18}/>{tr('Accedi con passkey')}</button>}
    {method==='email'&&(!emailSent?<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>void requestEmail()}>{tr('Ricevi un codice via email')}</button>:<form onSubmit={verifyEmail}><label className="field"><span>{tr('Codice ricevuto via email')}</span><input required autoComplete="one-time-code" value={emailCode} onChange={e=>setEmailCode(e.target.value)} maxLength={43}/></label><button className="btn btn-primary" disabled={busy||emailCode.trim().length!==43}>{tr('Verifica codice')}</button></form>)}
    {available.length>1&&<label className="field"><span>{tr('Usa un altro metodo')}</span><select disabled={busy} value={method} onChange={e=>{setChosen(e.target.value);setCode('')}}>{available.map(m=><option key={m} value={m}>{tr(m==='passkey'?'Passkey':m==='totp'?'App di autenticazione (TOTP)':'Ricevi un codice via email')}</option>)}</select></label>}
    <button className="text-action" type="button" disabled={busy} onClick={()=>{setCode('');setRecover(true)}}>{tr('Hai perso accesso a MFA?')}</button>
    <button className="text-action" type="button" onClick={onBack}>{tr('Torna al login')}</button>
  </div>
}
