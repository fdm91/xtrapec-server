import {useEffect,useRef,useState,type FormEvent} from 'react'
import {createPortal} from 'react-dom'
import {KeyRound,ShieldCheck,X} from 'lucide-react'
import {api,post} from '../lib/api'
import {authenticatePasskey} from '../lib/webauthn'
import {useI18n} from '../lib/i18n'
import {UiActionBar,UiField,useDialogFocus} from './UiPrimitives'
export type AdminAction='reset-password'|'reset-mfa'|'deactivate'|'retire'
export type ProviderAction='provider-policy'|'provider-delete'|'provider-restore'
type Challenge={challenge_token:string;methods:string[];options:Record<string,unknown>|null}
export function verifiedMutation<T>(path:string,method:'POST'|'PATCH',data:unknown,proof:string){return api<T>(path,{method,body:JSON.stringify(data),headers:{'X-XtraPEC-Admin-Proof':proof}})}
export function AdminStepUp({action,targetId,name,onClose,onVerified,basePath='/auth/admin-actions'}:{action:AdminAction|ProviderAction;targetId:string;name:string;onClose:()=>void;onVerified:(proof:string)=>Promise<void>;basePath?:string}){
 const tr=useI18n(),[challenge,setChallenge]=useState<Challenge|null>(null),[chosen,setChosen]=useState(''),[code,setCode]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const method=challenge?.methods.includes(chosen)?chosen:challenge?.methods.includes('passkey')&&challenge.options?'passkey':'totp'
 const ref=useDialogFocus<HTMLElement>(true,onClose,busy)
 const begin=async()=>{setBusy(true);setCode('');setError('');setChosen('');try{setChallenge(await post<Challenge>(`${basePath}/begin`,{target_id:targetId,action}))}catch(e){setError(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}
 const started=useRef(false)
 useEffect(()=>{if(!started.current){started.current=true;void begin()}},[])
 const verify=async(m:'totp'|'passkey')=>{if(!challenge||busy)return;setBusy(true);setError('');try{
  const payload=m==='totp'?{code}:{credential:await authenticatePasskey(challenge.options!)}
  const result=await post<{proof:string}>(`${basePath}/verify`,{action,target_id:targetId,challenge_token:challenge.challenge_token,method:m,...payload})
  setChallenge(null);setCode('');await onVerified(result.proof);onClose()
 }catch(e){setCode('');setError(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}
 return createPortal(<div className="action-modal-backdrop"><section ref={ref} tabIndex={-1} className="action-modal surface-panel ui-section-stack ui-compact-dialog" role="dialog" aria-modal="true" aria-label={tr('Verifica MFA amministrativa')}><div className="panel-head"><h2>{tr('Verifica MFA amministrativa')}</h2><button type="button" className="icon-button" disabled={busy} onClick={onClose} aria-label={tr('Chiudi')}><X size={18}/></button></div><strong>{name}</strong><p>{tr('Conferma con un nuovo codice TOTP o con la tua passkey amministrativa.')}</p>{error&&<p role="alert" className="error-text">{tr(error)}</p>}
 {!challenge&&<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>void begin()}><ShieldCheck size={16}/>{tr(busy?'Caricamento...':'Avvia verifica forte')}</button>}
 {method==='totp'&&challenge?.methods.includes('totp')&&<form className="ui-fieldset" onSubmit={(e:FormEvent)=>{e.preventDefault();void verify('totp')}}><UiField title={tr('Codice a 6 cifre')}><input required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,''))}/></UiField><button className="btn btn-primary" type="submit" disabled={busy||code.length!==6}>{tr('Verifica codice')}</button></form>}
 {method==='passkey'&&challenge?.options&&<button type="button" className="btn btn-primary" disabled={busy} onClick={()=>void verify('passkey')}><KeyRound size={16}/>{tr('Conferma con passkey')}</button>}
 {challenge?.methods.includes('totp')&&challenge.methods.includes('passkey')&&<UiField title={tr('Usa un altro metodo')}><select value={method} disabled={busy} onChange={e=>{setChosen(e.target.value);setCode('')}}><option value="passkey">{tr('Passkey')}</option><option value="totp">{tr('App di autenticazione (TOTP)')}</option></select></UiField>}
 {challenge&&<button className="btn btn-quiet" type="button" disabled={busy} onClick={()=>void begin()}>{tr('Rinnova verifica')}</button>}
 <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={onClose}>{tr('Annulla')}</button></UiActionBar></section></div>,document.body)
}
