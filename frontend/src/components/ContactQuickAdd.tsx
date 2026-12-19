import {useEffect,useState,type FormEvent} from 'react'
import {UiActionBar,UiField,UiInfoDialog,useDialogFocus} from './UiPrimitives'
import {post} from '../lib/api'
import {useI18n} from '../lib/i18n'
import {createPortal} from 'react-dom'
export function ContactQuickAdd({emails,onClose,notify}:{emails:string[];onClose:()=>void;notify:(v:string)=>void}){
 const tr=useI18n(),[email,setEmail]=useState(emails[0]||''),[name,setName]=useState(''),[busy,setBusy]=useState(false)
 const ref=useDialogFocus<HTMLElement>(true,onClose,busy)
 const submit=async(e:FormEvent)=>{e.preventDefault();if(busy||!emails.includes(email))return;setBusy(true);try{await post('/contacts',{email,name:name.trim(),company:'',phone:'',notes:''});window.dispatchEvent(new Event('xtrapec-contacts-changed'));notify(tr('Contatto salvato'));onClose()}catch(e){notify(e instanceof Error?tr(e.message):String(e))}finally{setBusy(false)}}
 return createPortal(<div className="action-modal-backdrop" role="presentation"><section ref={ref} tabIndex={-1} className="action-modal surface-panel ui-section-stack" role="dialog" aria-modal="true" aria-label={tr('Aggiungi contatto')}><h2>{tr('Aggiungi contatto')}</h2><form className="stack-form" onSubmit={e=>void submit(e)}><UiField title={tr('Indirizzo email')}>{emails.length===1?<input type="email" value={email} readOnly/>:<select value={email} onChange={e=>setEmail(e.target.value)}>{emails.map(x=><option key={x} value={x}>{x}</option>)}</select>}</UiField><UiField title={tr('Nome')}><input required maxLength={160} value={name} onChange={e=>setName(e.target.value)}/></UiField><UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={onClose}>{tr('Annulla')}</button><button type="submit" className="btn btn-primary" disabled={busy||!name.trim()}>{tr('Salva contatto')}</button></UiActionBar></form></section></div>,document.body)
}


type ContactCard={id:string;name:string;email:string;company:string;phone:string;notes:string}
export function ContactDetails({emails,onClose}:{emails:string[];onClose:()=>void}){
 const tr=useI18n(),[contacts,setContacts]=useState<Record<string,ContactCard>|null>(null),[error,setError]=useState(false)
 const key=emails.join('\u0000')
 useEffect(()=>{let active=true;setContacts(null);setError(false);void post<Record<string,ContactCard>>('/contacts/details',{emails:key.split('\u0000')}).then(data=>{if(active)setContacts(data)}).catch(()=>{if(active)setError(true)});return()=>{active=false}},[key])
 return <UiInfoDialog title={tr('Mostra contatto')} onClose={onClose}>
   {error?<p role="alert">{tr('Contatto non trovato')}</p>:contacts===null?<p role="status">{tr('Caricamento...')}</p>:Object.values(contacts).length===0?<p>{tr('Contatto non trovato')}</p>:Object.values(contacts).map(c=><div key={c.id} className="ui-section-stack"><strong>{c.name}</strong><span>{c.email}</span>{c.company&&<span>{tr('Azienda')}: {c.company}</span>}{c.phone&&<span>{tr('Telefono')}: {c.phone}</span>}{c.notes&&<p>{tr('Note')}: {c.notes}</p>}</div>)}
 </UiInfoDialog>
}
