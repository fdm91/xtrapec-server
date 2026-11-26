import { useCallback, useEffect, useState } from 'react'
import { get, post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { Pagination } from './Pagination'

type Quota = { mailbox_id:string;name:string;supported:boolean;quota:{percent:number;used_kib:number;limit_kib:number}|null;warning:boolean;checked_at:string|null;status:string;error_type:string|null;refresh_requested_at:string|null }
/** Admin dashboard reads persisted snapshots only: does not issue bulk provider commands. */
export function MailboxQuotaDashboard({notify}:{notify:(message:string)=>void}){
  const tr=useI18n()
  const [items,setItems]=useState<Quota[]>([])
  const [offset,setOffset]=useState(0)
  const [pageSize,setPageSize]=useState(20)
  const [loading,setLoading]=useState(false)
  const [queued,setQueued]=useState(false)
  const refresh=useCallback(async()=>{
    setLoading(true)
    try{setItems(await get<Quota[]>('/mailboxes/quota/summary'))}
    catch(e){notify(String(e))}finally{setLoading(false)}
  },[notify])
  useEffect(()=>{void refresh()},[refresh])
  const schedule=async()=>{
    setLoading(true)
    try{
      const result=await post<{scheduled:number;total:number}>('/mailboxes/quota/refresh',{})
      setQueued(true)
      await refresh()
      notify(result.scheduled>0?tr('Verifica quota IMAP richiesta al worker'):tr('Verifica quota già in corso'))
    }catch(e){notify(e instanceof Error?e.message:tr('Impossibile richiedere il controllo quota'))}
    finally{setLoading(false)}
  }
  useEffect(()=>{
    if(!queued)return
    const timer=window.setInterval(()=>{void refresh()},5000)
    return()=>window.clearInterval(timer)
  },[queued,refresh])
  useEffect(()=>{
    if(queued&&items.length>0&&items.every(item=>!['pending','checking'].includes(item.status)))setQueued(false)
  },[items,queued])
  const ordered=[...items].sort((a,b)=>Number(b.warning)-Number(a.warning)||a.name.localeCompare(b.name))
  return <section className="ui-embedded-panel">
    <div className="ui-action-bar">
      <button type="button" className="btn btn-secondary btn-sm" disabled={loading} onClick={()=>void schedule()}>{tr(loading?'Richiesta in corso...':'Verifica quote IMAP')}</button></div>
    <div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Casella')}</th><th role="columnheader" scope="col">{tr('Quota utilizzata')}</th><th role="columnheader" scope="col">{tr('Controllata il')}</th></tr></thead>
      <tbody role="rowgroup">{ordered.slice(offset,offset+pageSize).map(row=><tr key={row.mailbox_id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Casella')}>{row.name}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Quota utilizzata')}>{['pending','checking'].includes(row.status)?tr(row.status==='pending'?'In attesa del worker':'Verifica in corso'):row.status==='error'?`${tr('Errore controllo quota')}: ${row.error_type||'—'}`:row.quota&&row.supported?
        <span className={row.warning?'error-text':''}>{row.quota.percent.toFixed(1)}% · {Math.round(row.quota.used_kib/1024)} / {Math.round(row.quota.limit_kib/1024)} {tr("MiB")}{row.warning?' · '+tr('Soglia quota superata'):''}</span>
        :row.checked_at?tr('Quota non disponibile via IMAP'):tr('Quota non ancora controllata')}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Controllata il')}>{row.checked_at?new Date(row.checked_at).toLocaleString():'—'}</td></tr>)}</tbody></table></div>
    <Pagination total={items.length} offset={offset} pageSize={pageSize} onChange={setOffset} onPageSizeChange={setPageSize}/>
  </section>
}
