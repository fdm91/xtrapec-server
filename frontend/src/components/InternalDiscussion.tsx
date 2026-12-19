import { useEffect, useRef, useState } from 'react'
import { get, post } from '../lib/api'
import { useI18n, useLocale } from '../lib/i18n'
import { UiActionBar, UiDisclosure, UiField } from './UiPrimitives'

type Entry = {
  id: string
  kind: 'comment' | 'rejection'
  at: string
  author: string | null
  author_email?: string | null
  body: string | null
  own?: boolean
  unread?: boolean
}
type Page = { items: Entry[]; next_cursor: string | null; newer_cursor: string | null; first_unread_id: string | null }

export function InternalDiscussion({messageId, standalone=false, onRead}:{
  messageId: string; standalone?: boolean; onRead?: () => void
}) {
  const tr = useI18n(), locale = useLocale()
  const [items,setItems] = useState<Entry[]>([])
  const [older,setOlder] = useState<string|null>(null)
  const [newer,setNewer] = useState<string|null>(null)
  const [highlight,setHighlight] = useState<string|null>(null)
  const [body,setBody] = useState('')
  const [busy,setBusy] = useState(false)
  const [loaded,setLoaded] = useState(false)
  const [open,setOpen] = useState(standalone)
  const [error,setError] = useState('')
  const active = useRef(true)
  const pending = useRef(false)
  const acknowledged = useRef(new Set<string>())
  const thread = useRef<HTMLDivElement>(null)
  const onReadRef = useRef(onRead)
  onReadRef.current = onRead
  const path = `/messages/${encodeURIComponent(messageId)}/comments`

  async function load(direction: 'initial' | 'before' | 'after' | 'latest') {
    if (pending.current) return
    pending.current = true
    setBusy(true);setError('')
    try {
      const cursor = direction === 'before' ? older : newer
      const query = direction === 'initial' ? '?focus_unread=true'
        : direction === 'latest' ? '' : `?${direction}=${encodeURIComponent(cursor || '')}`
      const result = await get<Page>(path+query)
      if (!active.current) return
      setItems(previous=>{
        if (direction === 'initial' || direction === 'latest') return result.items
        const fresh = result.items.filter(entry=>!previous.some(old=>old.id===entry.id&&old.kind===entry.kind))
        return direction === 'before' ? [...fresh,...previous] : [...previous,...fresh]
      })
      if (direction !== 'after') setOlder(result.next_cursor)
      if (direction !== 'before') setNewer(result.newer_cursor)
      if (direction === 'initial') setHighlight(result.first_unread_id)
      setLoaded(true)
    } catch { if (active.current) setError(tr('Discussione non disponibile')) }
    finally { pending.current=false;if(active.current)setBusy(false) }
  }

  useEffect(()=>{
    active.current=true
    return ()=>{active.current=false}
  },[])
  useEffect(()=>{
    if (open) void load('initial')
  },[open,messageId])
  useEffect(()=>{
    if (!highlight || !open) return
    const id = requestAnimationFrame(()=>thread.current?.querySelector('[data-discussion-highlight]')?.scrollIntoView({block:'nearest'}))
    return ()=>cancelAnimationFrame(id)
  },[highlight,open])

  useEffect(()=>{
    if (!open || !thread.current) return
    const observer = new IntersectionObserver(entries=>{
      const ids = entries.filter(entry=>entry.isIntersecting).map(entry=>(entry.target as HTMLElement).dataset.unreadId)
        .filter((id):id is string=>!!id&&!acknowledged.current.has(id))
      if (!ids.length || document.hidden) return
      ids.forEach(id=>acknowledged.current.add(id))
      void post(path+'/read',{comment_ids:ids}).then(()=>onReadRef.current?.()).catch(()=>{
        ids.forEach(id=>acknowledged.current.delete(id))
      })
    })
    thread.current.querySelectorAll('[data-unread-id]').forEach(node=>observer.observe(node))
    return ()=>observer.disconnect()
  },[open,items,path])

  async function submit() {
    if (!body.trim() || pending.current) return
    pending.current=true
    setBusy(true);setError('')
    try {
      await post<Entry>(path,{body:body.trim()})
      if(!active.current)return
      setBody('')
    } catch {
      if(active.current){setError(tr('Impossibile aggiornare la discussione'));setBusy(false)}
      return
    } finally {pending.current=false}
    if(active.current)await load('latest')
  }

  const content = <div className="ui-section-stack">
    <p className="ui-help-text">{tr('I commenti sono interni e non vengono inviati via PEC.')}</p>
    {older&&<div className="action-group"><button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void load('before')}>{tr('Carica commenti precedenti')}</button></div>}
    {error&&<div role="alert">{error} <button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void load('initial')}>{tr('Riprova')}</button></div>}
    {busy&&!loaded&&<p role="status">{tr('Caricamento…')}</p>}
    {loaded&&!items.length&&<p className="muted">{tr('Nessun commento interno')}</p>}
    <div ref={thread} className="ui-discussion-thread" aria-live="polite">{items.map(entry=><article
      className="history-event ui-discussion-entry" key={entry.kind+':'+entry.id}
      data-own={entry.own || undefined} data-unread-id={entry.unread ? entry.id : undefined}
      data-discussion-highlight={entry.id === highlight || undefined}>
      {entry.kind==='rejection'?<strong>{tr('Assegnazione rifiutata')}</strong>:entry.author&&entry.author!==entry.author_email&&<strong>{entry.author}</strong>}
      {entry.author_email&&<small>{entry.author_email}</small>}
      {entry.id===highlight&&<small>{tr('Primo commento non letto')}</small>}
      <time dateTime={entry.at}>{new Date(entry.at).toLocaleString(locale==='it'?'it-IT':'en-GB')}</time>
      <div className="message-text-view">{entry.body??tr('Motivazione riservata')}</div>
    </article>)}</div>
    {newer&&<div className="action-group"><button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void load('after')}>{tr('Carica commenti successivi')}</button></div>}
    {loaded&&<form className="stack-form" onSubmit={event=>{event.preventDefault();void submit()}}>
      <UiField title={tr('Commento interno')}><textarea rows={3} maxLength={4000} value={body} onChange={event=>setBody(event.target.value)} required/></UiField>
      <UiActionBar><button className="btn btn-primary" type="submit" disabled={busy||!body.trim()}>{tr('Aggiungi commento')}</button></UiActionBar>
    </form>}
  </div>
  return standalone ? content : <UiDisclosure title={tr('Discussione interna')} onToggle={setOpen}>{content}</UiDisclosure>
}
