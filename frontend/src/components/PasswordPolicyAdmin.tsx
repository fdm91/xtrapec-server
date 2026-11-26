import {useEffect,useState} from 'react'
import {get,put} from '../lib/api'
import {useI18n} from '../lib/i18n'
import {UiField,UiHelp,UiActionBar} from './UiPrimitives'
type Policy={min_length:number;uppercase:number;lowercase:number;digits:number;special:number}
export function PasswordPolicyAdmin({notify}:{notify:(s:string)=>void}){
 const tr=useI18n(),[p,setP]=useState<Policy|null>(null),[busy,setBusy]=useState(false)
 useEffect(()=>{let live=true;void get<Policy>('/auth/password-policy').then(v=>{if(live)setP(v)}).catch(e=>notify(String(e.message||e)));return()=>{live=false}},[notify])
 const fields:[keyof Policy,string,number,number][]=[['min_length','Lunghezza minima',10,200],['uppercase','Maiuscole minime',1,50],['lowercase','Minuscole minime',1,50],['digits','Numeri minimi',1,50],['special','Caratteri speciali minimi',1,50]]
 if(!p)return <p>{tr('Caricamento policy...')}</p>
 return <form className="ui-section-stack" onSubmit={async e=>{e.preventDefault();setBusy(true);try{setP(await put<Policy>('/auth/password-policy',p));notify(tr('Policy password salvata'))}catch(err){notify(err instanceof Error?err.message:String(err))}finally{setBusy(false)}}}><UiHelp title={tr('Policy password')} description={tr('Si applica alle nuove password locali e ai reset, non alle password LDAP o già esistenti.')}/><div className="ui-grid-two">{fields.map(([key,label,min,max])=><UiField key={key} title={tr(label)}><input required type="number" min={min} max={max} step={1} value={p[key]} onChange={e=>setP(v=>v?{...v,[key]:Number(e.target.value)}:v)}/></UiField>)}</div><UiActionBar><button type="submit" className="btn btn-primary" disabled={busy}>{tr('Salva')}</button></UiActionBar></form>
}
