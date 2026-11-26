import { useEffect, useRef, useState, type ClipboardEvent, type KeyboardEvent } from 'react'
import { X } from 'lucide-react'
import { useI18n } from '../lib/i18n'
import { get } from '../lib/api'
import { tokenizeEmails } from '../lib/recipients'

const pattern = /^[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+$/
function unique(values: string[]): string[] {
  const seen = new Set<string>()
  return values.filter(v => { const key = v.toLowerCase(); if (!pattern.test(v) || seen.has(key)) return false; seen.add(key); return true })
}
export function RecipientChips({ value, onChange, label, locked = false }: { value: string; onChange: (value: string) => void; label: string; locked?:boolean }) {
  const tr = useI18n()
  const initial = tokenizeEmails(value)
  const [recipients, setRecipients] = useState<string[]>(unique(initial))
  const [draft, setDraft] = useState(initial.filter(x => !pattern.test(x)).join(' '))
  const [suggestions,setSuggestions]=useState<{id:string;name:string;email:string}[]>([])
  const [focused,setFocused]=useState(false)
  useEffect(()=>{let live=true;setSuggestions([]);if(!focused||draft.trim().length<2)return;const timer=window.setTimeout(()=>{void get<{id:string;name:string;email:string}[]>(`/contacts?scope=all&limit=10&q=${encodeURIComponent(draft.trim())}`).then(v=>{if(live)setSuggestions(v)}).catch(()=>{})},250);return()=>{live=false;window.clearTimeout(timer)}},[draft,focused])
  const [invalid, setInvalid] = useState(false)
  const lastEmitted = useRef(value)
  const inputRef = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (value !== lastEmitted.current) {
      const parsed = tokenizeEmails(value)
      setRecipients(unique(parsed))
      setDraft(parsed.filter(x => !pattern.test(x)).join(' '))
    }
  }, [value])
  const emit = (items: string[], text: string) => {
    const next = [items.join(', '), text.trim()].filter(Boolean).join(', ')
    lastEmitted.current = next
    onChange(next)
  }
  const commit = (raw: string) => {
    const all = tokenizeEmails(raw)
    const valid = unique([...recipients, ...all.filter(x => pattern.test(x))])
    const remainder = all.filter(x => !pattern.test(x)).join(' ')
    setRecipients(valid); setDraft(remainder); setInvalid(Boolean(remainder))
    emit(valid, remainder)
  }
  const handleKey = (event: KeyboardEvent<HTMLInputElement>) => {
    if (['Enter', ',', ';', ' '].includes(event.key) && draft.trim()) {
      event.preventDefault(); commit(draft)
    } else if (event.key === 'Backspace' && !draft && recipients.length) {
      const next = recipients.slice(0, -1); setRecipients(next); emit(next, '')
    }
  }
  const handlePaste = (event: ClipboardEvent<HTMLInputElement>) => {
    const pasted = event.clipboardData.getData('text')
    if (pasted.includes('@')) {
      event.preventDefault(); commit(`${draft} ${pasted}`)
    }
  }
  const remove = (email: string) => { const next = recipients.filter(x => x !== email); setRecipients(next); emit(next, draft); inputRef.current?.focus() }
  if(locked)return <div className="recipient-field"><span className="recipient-label">{label}</span><div className="recipient-input"><span className="recipient-chip">{value}</span></div><small className="tiny-text">{tr("Mittente originale obbligatorio")}</small></div>
  return <div className="recipient-field" onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node|null)){setFocused(false);if(draft)commit(draft)}}}>
    <span className="recipient-label">{label}</span>
    <div className={`recipient-input ${invalid ? 'has-error' : ''}`} onClick={() => inputRef.current?.focus()}>
      {recipients.map(email => <span className="recipient-chip" key={email}>{email}
        <button type="button" onClick={e => { e.stopPropagation(); remove(email) }} aria-label={`${tr('Rimuovi destinatario')} ${email}`}><X size={12}/></button>
      </span>)}
      <input ref={inputRef} type="text" autoComplete="off" inputMode="email" spellCheck={false}
        aria-label={label} value={draft} onChange={e => {setDraft(e.target.value); setInvalid(false); emit(recipients, e.target.value)}}
        onKeyDown={handleKey} onPaste={handlePaste} onFocus={()=>setFocused(true)}
        placeholder={recipients.length ? tr('Aggiungi indirizzo…') : tr('Digita o incolla gli indirizzi…')} />
    </div>
    {focused&&suggestions.length>0&&<div className="ui-section-stack">{suggestions.filter(c=>!recipients.some(r=>r.toLowerCase()===c.email.toLowerCase())).map(c=><button key={c.id} type="button" className="btn btn-secondary btn-sm ui-recipient-suggestion" onMouseDown={e=>e.preventDefault()} onClick={()=>{commit(c.email);setSuggestions([])}}>{c.name} · {c.email}</button>)}</div>}
    {invalid && <small className="error-text">{tr('Indirizzo email non valido')}</small>}
  </div>
}
