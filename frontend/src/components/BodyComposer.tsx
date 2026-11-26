import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../lib/i18n'
import { post } from '../lib/api'
import { UiField } from './UiPrimitives'
import { MailHtmlView } from './MailHtmlView'

type Preview = {body_text:string;body_html:string}
function asHtml(text:string) {
  return '<div>'+text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\r\n|\r|\n/g,'<br>')+'</div>'
}

/** Shared source editor, backed by exactly the same server sanitizer as SMTP. */
export function BodyComposer({mailbox,body,html,signature,disabled,onBody,onHtml,onEdit,notify}: {
  mailbox:string;body:string;html:string|null;signature:string;disabled:boolean;
  onBody:(value:string)=>void;onHtml:(value:string|null)=>void;onEdit?:()=>void;notify:(message:string)=>void
}) {
  const tr=useI18n()
  const field=useRef<HTMLTextAreaElement>(null)
  const [preview,setPreview]=useState(false)
  const [switching,setSwitching]=useState(false)
  const [result,setResult]=useState<{key:string;value:Preview}|null>(null)
  const [failure,setFailure]=useState<string|null>(null)
  const key=JSON.stringify([mailbox,body,html,signature])
  useEffect(()=>{
    if(!preview||!mailbox)return
    let live=true
    setFailure(null)
    const timer=window.setTimeout(()=>{
      void post<Preview>('/composition/preview',{mailbox_id:mailbox,body,body_html:html,signature_id:signature||null})
        .then(value=>{if(live)setResult({key,value})})
        .catch(()=>{if(live)setFailure(key)})
    },350)
    return()=>{live=false;window.clearTimeout(timer)}
  },[preview,key,mailbox,body,html,signature])
  const changeFormat=async()=>{
    if(disabled||switching)return
    if(html===null){
      const converted=asHtml(body)
      if(converted.length>200000){notify(tr('Messaggio troppo lungo'));return}
      onHtml(converted);return
    }
    if(!window.confirm(tr('Passare al testo semplice? La formattazione HTML verrà rimossa.')))return
    setSwitching(true)
    try{
      const text=await post<Preview>('/composition/preview',{mailbox_id:mailbox,body:'',body_html:html})
      onBody(text.body_text);onHtml(null)
    }catch(e){notify(e instanceof Error?e.message:tr('Anteprima non disponibile'))}
    finally{setSwitching(false)}
  }
  const wrap=(start:string,end:string)=>{
    const node=field.current
    if(!node||html===null||disabled||switching)return
    const a=node.selectionStart,b=node.selectionEnd
    const next=html.slice(0,a)+start+html.slice(a,b)+end+html.slice(b)
    if(next.length>200000){notify(tr('Messaggio troppo lungo'));return}
    onHtml(next)
    requestAnimationFrame(()=>{node.focus();node.setSelectionRange(a+start.length,b+start.length)})
  }
  return <div className="ui-section">
    <div className="message-view-toggle" aria-label={tr('Formato messaggio')}>
      <button type="button" className="btn btn-secondary btn-sm" aria-pressed={html===null} disabled={disabled||switching||html===null} onClick={()=>void changeFormat()}>{tr('Solo testo')}</button>
      <button type="button" className="btn btn-secondary btn-sm" aria-pressed={html!==null} disabled={disabled||switching||html!==null} onClick={()=>void changeFormat()}>{tr('HTML')}</button>
      <button type="button" className="btn btn-secondary btn-sm" aria-pressed={preview} disabled={!mailbox} onClick={()=>setPreview(v=>!v)}>{tr('Anteprima messaggio')}</button>
    </div>
    {html!==null&&<div className="action-group" role="group" aria-label={tr('Formattazione HTML')}>
      {[[tr('Grassetto'),'<strong>','</strong>'],[tr('Corsivo'),'<em>','</em>'],[tr('Sottolineato'),'<u>','</u>'],[tr('Paragrafo'),'<p>','</p>'],[tr('Elenco puntato'),'<ul><li>','</li></ul>']].map(([label,start,end])=><button key={start} type="button" className="btn btn-secondary btn-sm" disabled={disabled||switching} onClick={()=>wrap(start,end)}>{label}</button>)}
    </div>}
    <UiField title={html===null?tr('Messaggio'):tr('Codice HTML')} hint={html!==null?tr('Il codice viene sanificato prima del salvataggio e dell’invio.'):undefined}>
      <textarea ref={field} rows={10} required maxLength={200000} disabled={disabled||switching} value={html===null?body:html} placeholder={tr('Scrivi il tuo messaggio PEC...')} onChange={e=>{onEdit?.();if(html===null)onBody(e.target.value);else onHtml(e.target.value)}}/>
    </UiField>
    {preview&&<div className="ui-section" role="region" aria-label={tr('Anteprima messaggio')}>
      {result?.key===key?<MailHtmlView html={result.value.body_html} title={tr('Anteprima messaggio')} preview/>:failure===key?<p className="error-text" role="alert">{tr('Anteprima non disponibile')}</p>:<p role="status">{tr('Caricamento anteprima...')}</p>}
      <small className="tiny-text">{tr('Anteprima protetta con firma selezionata. Link e contenuti remoti bloccati.')}</small>
    </div>}
  </div>
}
