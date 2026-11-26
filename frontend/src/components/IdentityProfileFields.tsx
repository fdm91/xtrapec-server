import {useState} from 'react'
import {useI18n} from '../lib/i18n'
import type {IdentityProfile} from '../lib/types'
import {UiActionBar, UiDisclosure, UiField} from './UiPrimitives'

export const emptyProfile=():IdentityProfile=>({phone:'',mobile:'',fiscal_code:'',birth_date:null,address:'',custom:{}})
export const profileFields=[['phone','Telefono'],['mobile','Cellulare'],['fiscal_code','Codice fiscale'],['birth_date','Data di nascita'],['address','Indirizzo']] as const

export function KeyValueFields({value,onChange,disabled=false,prefix='',valueLabel}:{value:Record<string,string>;onChange:(v:Record<string,string>)=>void;disabled?:boolean;prefix?:string;valueLabel:string}){
 const tr=useI18n(),[key,setKey]=useState('')
 const visible=Object.entries(value).filter(([k])=>prefix?k.startsWith(prefix):true)
 const actual=prefix+key.trim()
 const valid=/^[A-Za-z][A-Za-z0-9_.-]{0,63}$/.test(key.trim())&&!Object.prototype.hasOwnProperty.call(value,actual)&&visible.length<20
 return <div className="ui-fieldset">
   {visible.map(([k,v])=><div key={k} className="ui-grid-two"><UiField title={tr('Attributo personalizzato')}><input readOnly value={k.slice(prefix.length)}/></UiField><UiField title={valueLabel}><input disabled={disabled} maxLength={prefix?64:500} value={v} onChange={e=>onChange({...value,[k]:e.target.value})}/></UiField>{!disabled&&<UiActionBar><button type="button" className="btn btn-secondary btn-sm" onClick={()=>onChange(Object.fromEntries(Object.entries(value).filter(([name])=>name!==k)))}>{tr('Rimuovi')}</button></UiActionBar>}</div>)}
   {!disabled&&<div className="ui-grid-two"><UiField title={tr('Nome attributo')}><input value={key} maxLength={64} onChange={e=>setKey(e.target.value)}/></UiField><UiActionBar><button type="button" className="btn btn-secondary" disabled={!valid} onClick={()=>{onChange({...value,[actual]:''});setKey('')}}>{tr('Aggiungi attributo')}</button></UiActionBar></div>}
 </div>
}
export function IdentityProfileFields({value,onChange,disabled=false}:{value:IdentityProfile;onChange:(v:IdentityProfile)=>void;disabled?:boolean}){
 const tr=useI18n()
 return <UiDisclosure title={tr('Anagrafica aggiuntiva')}><div className="ui-grid-two">{profileFields.map(([key,title])=><UiField key={key} title={tr(title)} span={key==='address'?'full':undefined}><input type={key==='birth_date'?'date':key==='phone'||key==='mobile'?'tel':'text'} maxLength={key==='address'?500:64} disabled={disabled} value={value[key]||''} onChange={e=>onChange({...value,[key]:key==='birth_date'?(e.target.value||null):e.target.value})}/></UiField>)}</div><h3>{tr('Attributi personalizzati')}</h3><KeyValueFields value={value.custom||{}} onChange={custom=>onChange({...value,custom})} disabled={disabled} valueLabel={tr('Valore')}/></UiDisclosure>
}
