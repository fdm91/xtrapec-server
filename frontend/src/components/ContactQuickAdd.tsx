import {useState,type FormEvent} from 'react'
import {UiActionBar,UiField,useDialogFocus} from './UiPrimitives'
import {post} from '../lib/api'
import {useI18n} from '../lib/i18n'
import {createPortal} from 'react-dom'
export function ContactQuickAdd({emails,onClose,notify}:{emails:string[];onClose:()=>void;notify:(v:string)=>void}){
 const tr=useI18n(),[email,setEmail]=useState(emails[0]||''),[name,setName]=useState(''),[busy,setBusy]=useState(false)
 const ref=useDialogFocus<HTMLElement>(true,onClose,busy)
 const submit=async(e:FormEvent)=>{e.preventDefault();if(busy||!emails.includes(email))return;setBusy(true);try{await post('/contacts',{email,name:name.trim(),company:'',phone:'',notes:''});window.dispatchEvent(new Event('xtrapec-contacts-changed'));notify(tr('Contatto salvato'));onClose()}catch(e){notify(e instanceof Error?tr(e.message):String(e))}finally{setBusy(false)}}
 return createPortal(<div className="action-modal-backdrop" role="presentation"><section ref={ref} tabIndex={-1} className="action-modal surface-panel ui-section-stack" role="dialog" aria-modal="true" aria-label={tr('Aggiungi contatto')}><h2>{tr('Aggiungi contatto')}</h2><form className="stack-form" onSubmit={e=>void submit(e)}><UiField title={tr('Indirizzo email')}>{emails.length===1?<input type="email" value={email} readOnly/>:<select value={email} onChange={e=>setEmail(e.target.value)}>{emails.map(x=><option key={x} value={x}>{x}</option>)}</select>}</UiField><UiField title={tr('Nome')}><input required maxLength={160} value={name} onChange={e=>setName(e.target.value)}/></UiField><UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={onClose}>{tr('Annulla')}</button><button type="submit" className="btn btn-primary" disabled={busy||!name.trim()}>{tr('Salva contatto')}</button></UiActionBar></form></section></div>,document.body)
}
