import { useEffect,useState } from 'react'
import { get,post,put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { UiActionBar,UiField,UiPanel,useDialogFocus } from './UiPrimitives'
const decode=(text:string)=>Uint8Array.from(atob(text.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-text.length%4)%4)),c=>c.charCodeAt(0))
type Config={enabled:boolean;contact:string}
type Status={enabled:boolean;public_key:string|null;registered:boolean;prompt_dismissed?:boolean}
export function BrowserPushAdmin({notify}:{notify:(value:string)=>void}){
  const tr=useI18n();const [form,setForm]=useState<Config>({enabled:false,contact:''});const [busy,setBusy]=useState(false)
  useEffect(()=>{void get<Config>('/browser-push/settings').then(setForm).catch(e=>notify(String(e)))},[notify])
  const save=async()=>{setBusy(true);try{setForm(await put<Config>('/browser-push/settings',form));notify(tr('Impostazioni Web Push salvate'))}catch(e){notify(String(e))}finally{setBusy(false)}}
  return <UiPanel embedded><label className="ui-checkline"><input type="checkbox" checked={form.enabled} onChange={e=>setForm(v=>({...v,enabled:e.target.checked}))}/>{tr('Abilita Web Push')}</label><UiField title={tr('Email di contatto Web Push')} help={tr('Indirizzo tecnico di contatto per il servizio push (VAPID). Non è il destinatario delle notifiche.')}><input type="email" value={form.contact} onChange={e=>setForm(v=>({...v,contact:e.target.value}))}/></UiField><UiActionBar><button className="btn btn-primary" disabled={busy||!form.contact} onClick={()=>void save()}>{tr('Salva')}</button></UiActionBar></UiPanel>
}
export function BrowserPushPreferences({notify}:{notify:(value:string)=>void}){
  const tr=useI18n();const [status,setStatus]=useState<Status>({enabled:false,public_key:null,registered:false});const [busy,setBusy]=useState(false)
  const supported=window.isSecureContext&&'serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window
  const refresh=async()=>setStatus(await get<Status>('/browser-push/status'))
  useEffect(()=>{let live=true;const load=()=>{void get<Status>('/browser-push/status').then(v=>{if(live)setStatus(v)}).catch(()=>{})};load();window.addEventListener('xtrapec-push-preference-changed',load);return()=>{live=false;window.removeEventListener('xtrapec-push-preference-changed',load)}},[])
  const change=async(enable:boolean)=>{setBusy(true);try{
    if(enable&&(!status.public_key||await Notification.requestPermission()!=='granted'))throw Error(tr('Autorizzazione Web Push non concessa'))
    const registration=await navigator.serviceWorker.getRegistration();if(!registration?.active)throw Error(tr('Service worker non disponibile'))
    let sub=await registration.pushManager.getSubscription()
    if(enable){if(!sub)sub=await registration.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:decode(status.public_key!)});await post('/browser-push/subscribe',sub.toJSON())}
    else if(sub){await post('/browser-push/unsubscribe',{endpoint:sub.endpoint});await sub.unsubscribe()}
    await refresh();notify(tr(enable?'Web Push attivato':'Web Push disattivato'))
  }catch(e){notify(e instanceof Error?tr(e.message):String(e))}finally{setBusy(false)}}
  return <UiPanel embedded title={tr('Notifiche Web Push')}><p>{tr('Notifiche generiche sul dispositivo, finché la sessione è valida.')}</p>{!supported?<p>{tr('Web Push non disponibile in questo browser')}</p>:!status.enabled?<p>{tr('Web Push disabilitato')}</p>:<UiActionBar><button type="button" className="btn btn-primary" disabled={busy} onClick={()=>void change(true)}>{tr(status.registered?'Rinnova registrazione dispositivo':'Attiva su questo dispositivo')}</button><button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>void change(false)}>{tr('Disattiva su questo dispositivo')}</button></UiActionBar>}</UiPanel>
}

/** Prompt only when the global channel is enabled and this device is not registered.
 * Dismissal is an account preference persisted on the server, not a browser cookie. */
export function BrowserPushReminder({notify}:{notify:(message:string)=>void}){
  const tr=useI18n(),[status,setStatus]=useState<Status|null>(null),[open,setOpen]=useState(false),[busy,setBusy]=useState(false),[dismissed,setDismissed]=useState(false)
  const close=()=>setOpen(false),ref=useDialogFocus<HTMLElement>(open,close,busy)
  useEffect(()=>{let live=true;const run=async()=>{try{
    if(!window.isSecureContext||!('serviceWorker' in navigator)||!('PushManager' in window)||!('Notification' in window))return
    const current=await get<Status>('/browser-push/status');if(!current.enabled||current.prompt_dismissed||!current.public_key)return
    const reg=await navigator.serviceWorker.getRegistration();const sub=await reg?.pushManager.getSubscription()
    if(live&&(!current.registered||!sub||Notification.permission!=='granted')){setStatus(current);setOpen(true)}
  }catch{/* Availability check must not block portal */}};void run();return()=>{live=false}},[])
  const activate=async()=>{setBusy(true);try{
    if(!status?.public_key||await Notification.requestPermission()!=='granted')throw Error(tr('Autorizzazione Web Push non concessa'))
    const reg=await navigator.serviceWorker.getRegistration();if(!reg?.active)throw Error(tr('Service worker non disponibile'))
    let sub=await reg.pushManager.getSubscription();if(!sub)sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:decode(status.public_key)})
    await post('/browser-push/subscribe',sub.toJSON());notify(tr('Web Push attivato'));close()
  }catch(e){notify(e instanceof Error?tr(e.message):String(e))}finally{setBusy(false)}}
  const dismiss=async()=>{setBusy(true);try{await post('/browser-push/dismiss-prompt');setDismissed(true)}catch(e){notify(String(e))}finally{setBusy(false)}}
  return open?<div className="action-modal-backdrop" role="presentation"><section ref={ref} tabIndex={-1} className="action-modal surface-panel ui-section-stack" role="dialog" aria-modal="true" aria-label={tr('Attiva notifiche push')}><h2>{tr('Attiva notifiche push')}</h2>{dismissed?<><p>{tr('Puoi attivare le notifiche push in un secondo momento in Preferenze > Notifiche > Notifiche Web Push.')}</p><UiActionBar><button type="button" className="btn btn-primary" onClick={close}>{tr('Chiudi')}</button></UiActionBar></>:<><p>{tr('Ricevi un avviso sul dispositivo quando arriva una nuova PEC autorizzata.')}</p>{Notification.permission==='denied'&&<p>{tr('Il browser ha bloccato le notifiche. Consenti le notifiche nelle impostazioni del sito per attivarle.')}</p>}<UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>void dismiss()}>{tr('Non ricordarmelo più')}</button><button type="button" className="btn btn-primary" disabled={busy||Notification.permission==='denied'} onClick={()=>void activate()}>{tr('Attiva su questo dispositivo')}</button></UiActionBar></>}</section></div>:null
}
