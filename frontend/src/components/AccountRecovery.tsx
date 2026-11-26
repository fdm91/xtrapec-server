import {verifiedMutation} from './AdminStepUp'
import { useState, type FormEvent } from 'react'
import { ApiError, post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { User } from '../lib/types'
import { UiActionBar, UiField, UiPanel, useDialogFocus } from './UiPrimitives'

/** Recovery never establishes a session. Codes are not put into URLs or browser storage. */
export function AccountRecovery({kind,username='',challenge='',onBack,notify}:{kind:'password'|'mfa';username?:string;challenge?:string;onBack:()=>void;notify:(message:string)=>void}){
  const tr=useI18n(),[name,setName]=useState(username),[requested,setRequested]=useState(false),[code,setCode]=useState(''),[password,setPassword]=useState(''),[confirm,setConfirm]=useState(''),[busy,setBusy]=useState(false)
  const send=async(e:FormEvent)=>{e.preventDefault();if(busy)return;setBusy(true);try{
    await post(`/auth/recovery/${kind}/request`,kind==='password'?{username:name}:{challenge_token:challenge});setRequested(true)
  }catch(err){notify(err instanceof Error?err.message:String(err))}finally{setBusy(false)}}
  const finish=async(e:FormEvent)=>{e.preventDefault();if(busy||kind==='password'&&password!==confirm)return;setBusy(true);try{
    await post(`/auth/recovery/${kind}/confirm`,kind==='password'?{code:code.trim(),new_password:password}:{code:code.trim(),current_password:password,challenge_token:challenge})
    setCode('');setPassword('');setConfirm('');notify(tr(kind==='password'?'Password reimpostata. Accedi nuovamente.':'MFA reimpostata. Accedi e configura nuovamente i fattori.'));onBack()
  }catch(err){notify(err instanceof Error?err.message:String(err))}finally{setBusy(false)}}
  return <div className="ui-section-stack">
    <h2>{tr(kind==='password'?'Recupera password':'Recupera MFA')}</h2>
    {!requested?<form className="stack-form" onSubmit={send}>
      <p>{tr(kind==='password'?'Il recupero via email è disponibile solo per gli account locali. Per LDAP contatta il gestore della directory.':'Per il recupero MFA occorrono la password e un codice email. Gli amministratori devono usare il recupero amministrativo protetto.')}</p>
      {kind==='password'&&<UiField title={tr('Username o email')}><input required maxLength={254} autoComplete="username" value={name} onChange={e=>setName(e.target.value)}/></UiField>}
      <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={onBack}>{tr('Torna al login')}</button><button type="submit" className="btn btn-primary" disabled={busy}>{tr('Invia codice di recupero')}</button></UiActionBar>
    </form>:<form className="stack-form" onSubmit={finish}>
      <p role="status">{tr('Se il recupero è disponibile, riceverai un codice all’indirizzo registrato. Controlla anche la posta indesiderata. Se non ricevi il codice, contatta l’amministratore.')}</p>
      <p>{tr(kind==='password'?'Il codice scade dopo 15 minuti.':'Completa il recupero prima della scadenza della verifica di accesso.')}</p>
      <UiField title={tr('Codice di recupero')}><input required minLength={43} maxLength={43} autoComplete="one-time-code" value={code} onChange={e=>setCode(e.target.value.trim())}/></UiField>
      <UiField title={tr(kind==='password'?'Nuova password':'Password attuale')}><input type="password" required minLength={kind==='password'?10:1} maxLength={kind==='password'?200:1024} autoComplete={kind==='password'?'new-password':'current-password'} value={password} onChange={e=>setPassword(e.target.value)}/></UiField>
      {kind==='password'&&<UiField title={tr('Conferma nuova password')}><input type="password" required minLength={10} maxLength={200} autoComplete="new-password" value={confirm} onChange={e=>setConfirm(e.target.value)}/></UiField>}
      <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={onBack}>{tr('Torna al login')}</button><button type="submit" className="btn btn-primary" disabled={busy||code.length!==43||!password||kind==='password'&&password!==confirm}>{tr('Conferma recupero')}</button></UiActionBar>
    </form>}
  </div>
}

export function AdminRecoveryDialog({target,kind,proof,onClose,onSaved,notify}:{target:User;kind:'password'|'mfa';proof:string;onClose:()=>void;onSaved:()=>void;notify:(message:string)=>void}){
  const tr=useI18n(),[busy,setBusy]=useState(false),[password,setPassword]=useState(''),[confirm,setConfirm]=useState(''),[confirmed,setConfirmed]=useState(false)
  const close=()=>{if(!busy)onClose()},ref=useDialogFocus<HTMLElement>(true,close,busy)
  const save=async(e:FormEvent)=>{e.preventDefault();if(busy||!confirmed||kind==='password'&&password!==confirm)return;setBusy(true);try{
    await verifiedMutation(`/users/${target.id}/reset-${kind}`,'POST',kind==='password'?{new_password:password}:{},proof);setPassword('');setConfirm('');notify(tr('Credenziali reimpostate'));onSaved();onClose()
  }catch(e){if(e instanceof ApiError&&e.status===403&&e.message==='Verifica MFA amministrativa richiesta'){setPassword('');setConfirm('');notify(tr('Verifica scaduta. Riapri l’operazione per autenticarti nuovamente.'));onClose()}else notify(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}
  return <><div className="action-modal-backdrop" role="presentation" onMouseDown={e=>{if(e.target===e.currentTarget)close()}}><section className="action-modal surface-panel ui-section-stack" ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={tr(kind==='password'?'Reset password':'Reset MFA')}>
    <h2>{tr(kind==='password'?'Reset password':'Reset MFA')}</h2><p>{target.first_name} {target.last_name} · {target.username}</p>
    <p>{tr(kind==='password'?'Imposta una password temporanea locale. Comunicala tramite un canale sicuro. L’utente dovrà cambiarla al prossimo accesso; i fattori MFA restano invariati.':'TOTP e passkey verranno revocati. Al prossimo accesso l’utente dovrà configurare nuovamente un fattore forte.')}</p>
    <p className="ui-help-text">{tr('La verifica è valida per un massimo di 90 secondi. Se scade, riapri l’operazione.')}</p><form className="stack-form" onSubmit={save}>
      {kind==='password'&&<><UiField title={tr('Nuova password')}><input required type="password" minLength={10} maxLength={200} autoComplete="new-password" value={password} onChange={e=>setPassword(e.target.value)}/></UiField><UiField title={tr('Conferma nuova password')}><input required type="password" minLength={10} maxLength={200} autoComplete="new-password" value={confirm} onChange={e=>setConfirm(e.target.value)}/></UiField></>}
      <label className="ui-checkline"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>{tr('Confermo il reset e la revoca delle sessioni e dei token dell’utente.')}</label>
      <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={close}>{tr('Annulla')}</button><button type="submit" className="btn btn-danger" disabled={busy||!confirmed||kind==='password'&&(password.length<10||password!==confirm)}>{tr('Conferma reset')}</button></UiActionBar>
    </form>
  </section></div></>
}

/** Restricted session: no workspace until the administrator-issued password is replaced. */
export function ForcedPasswordChange({onDone}:{onDone:()=>void}){
 const tr=useI18n(),[current,setCurrent]=useState(''),[password,setPassword]=useState(''),[confirm,setConfirm]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const save=async(e:FormEvent)=>{e.preventDefault();if(busy||password!==confirm||password===current)return;setBusy(true);setError('');try{await post('/auth/password',{current_password:current,new_password:password});setCurrent('');setPassword('');setConfirm('');onDone()}catch(e){setError(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}
 return <UiPanel title={tr('Cambio password obbligatorio')}><p>{tr('La password è temporanea. Scegli una password personale prima di accedere alle PEC.')}</p><form className="stack-form" onSubmit={save}><UiField title={tr('Password temporanea')}><input type="password" required autoComplete="current-password" maxLength={1024} value={current} onChange={e=>setCurrent(e.target.value)}/></UiField><UiField title={tr('Nuova password')}><input type="password" required autoComplete="new-password" minLength={10} maxLength={200} value={password} onChange={e=>setPassword(e.target.value)}/></UiField><UiField title={tr('Conferma nuova password')}><input type="password" required autoComplete="new-password" minLength={10} maxLength={200} value={confirm} onChange={e=>setConfirm(e.target.value)}/></UiField>{error&&<p className="error-text" role="alert">{tr(error)}</p>}<UiActionBar><button type="submit" className="btn btn-primary" disabled={busy||!current||password.length<10||password!==confirm||password===current}>{tr('Salva nuova password')}</button></UiActionBar></form></UiPanel>
}
