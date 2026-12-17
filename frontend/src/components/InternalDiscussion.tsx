import { useEffect, useRef, useState } from 'react'
import { get, post } from '../lib/api'
import { useI18n, useLocale } from '../lib/i18n'
import { UiDisclosure, UiField } from './UiPrimitives'

type Entry = { id:string; kind:'comment'|'rejection'; at:string; author:string|null; body:string|null }
type Page = { items:Entry[]; next_cursor:string|null }

export function InternalDiscussion({messageId}:{messageId:string}) {
  const tr=useI18n(), locale=useLocale()
  const [items,setItems]=useState<Entry[]>([])
  const [cursor,setCursor]=useState<string|null>(null)
  const [body,setBody]=useState('')
  const [busy,setBusy]=useState(false)
  const [loaded,setLoaded]=useState(false)
  const [error,setError]=useState('')
  const active=useRef(true)
  useEffect(()=>{active.current=true;return()=>{active.current=false}},[])
  const path=`/messages/${encodeURIComponent(messageId)}/comments`
  async function load(older=false) {
    if(busy)return
    setBusy(true);setError('')
    try {
      const result=await get<Page>(path+(older&&cursor?`?before=${encodeURIComponent(cursor)}`:''))
      if(!active.current)return
      setItems(prev=>older?[...result.items.filter(x=>!prev.some(y=>y.id===x.id&&y.kind===x.kind)),...prev]:result.items)
      setCursor(result.next_cursor);setLoaded(true)
    } catch { if(active.current){setError(tr('Discussione non disponibile'));setItems([]);setLoaded(false);setCursor(null)} }
    finally {if(active.current)setBusy(false)}
  }
  async function submit() {
    if(!body.trim()||busy)return
    setBusy(true);setError('')
    try {
      await post<Entry>(path,{body:body.trim()})
      if(!active.current)return
      setBody('')
      const result=await get<Page>(path)
      if(!active.current)return
      setItems(result.items);setCursor(result.next_cursor);setLoaded(true)
    } catch {if(active.current){setError(tr('Impossibile aggiornare la discussione'));setItems([]);setLoaded(false);setCursor(null)}}
    finally {if(active.current)setBusy(false)}
  }
  return <UiDisclosure title={tr('Discussione interna')}><div className="ui-section-stack">
    <p className="ui-help-text">{tr('I commenti sono interni e non vengono inviati via PEC.')}</p>
    <div className="action-group">
      <button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void load()}>{tr(loaded?'Aggiorna':'Carica discussione')}</button>
      {cursor&&<button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void load(true)}>{tr('Carica commenti precedenti')}</button>}
    </div>
    {error&&<p role="alert">{error}</p>}
    {loaded&&!items.length&&<p className="muted">{tr('Nessun commento interno')}</p>}
    <div className="history-list" aria-live="polite">{items.map(entry=><article className="history-event" key={entry.kind+':'+entry.id}>
      <strong>{entry.kind==='rejection'?tr('Assegnazione rifiutata'):entry.author||tr('Sistema')}</strong>
      <span>{entry.kind==='rejection'&&entry.author?`${entry.author} · `:''}{new Date(entry.at).toLocaleString(locale==='it'?'it-IT':'en-GB')}</span>
      <div className="message-text-view">{entry.body??tr('Motivazione riservata')}</div>
    </article>)}</div>
    {loaded&&<form className="stack-form" onSubmit={event=>{event.preventDefault();void submit()}}>
      <UiField title={tr('Commento interno')}><textarea rows={3} maxLength={4000} value={body} onChange={event=>setBody(event.target.value)} required/></UiField>
      <button className="btn btn-primary" type="submit" disabled={busy||!body.trim()}>{tr('Aggiungi commento')}</button>
    </form>}
  </div></UiDisclosure>
}
