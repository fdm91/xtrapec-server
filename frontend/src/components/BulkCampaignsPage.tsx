import { UiSearchInput } from './UiPrimitives'
import { UiPageTitle } from './UiPrimitives'
import { UiResponsiveDisclosure,UiFilterDialog } from './UiPrimitives'
import { useCallback, useEffect, useState } from 'react'
import { CheckCircle2, Download, Pause, Play, RefreshCw, XCircle } from 'lucide-react'
import { download, get, post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { Mailbox, Paginated } from '../lib/types'
import { Pagination } from './Pagination'

type Campaign = { id:string; mailbox_id:string; name:string; status:string; recipient_count:number;
  created_at:string; started_at:string|null; scheduled_at?:string|null; counts:Record<string,number> }
type Recipient = { id:string;ordinal:number;email:string;status:string;delivery_status:string|null;
  message_id:string|null;error_type:string|null }
type Preview = { count:number; headers:string[]; placeholders:string[];
  sample:{email:string;subject:string;body:string}[]; attachment_count?:number }
type CampaignFile={filename:string;content_type:string;content_base64:string;recipient_email:string|null;size:number}
type Detail = Campaign & {recipients:Recipient[]}
const describe=(e:unknown)=> e instanceof Error ? e.message : String(e)
const asBase64=(raw:Uint8Array)=>{let binary='';for(let index=0;index<raw.length;index+=16000){
  binary+=String.fromCharCode(...raw.slice(index,index+16000))}return btoa(binary)}

export function BulkCampaignsPage({boxes,notify}:{boxes:Mailbox[];notify:(value:string)=>void}) {
  const tr=useI18n()
  const permitted=boxes.filter(b=>b.active&&b.permissions.bulk_send)
  const [mailboxId,setMailboxId]=useState('')
  const [name,setName]=useState('')
  const [format,setFormat]=useState<'csv'|'xlsx'|'text'>('text')
  const [text,setText]=useState('')
  const [base64,setBase64]=useState('')
  const [fileLabel,setFileLabel]=useState('')
  const [subject,setSubject]=useState('')
  const [body,setBody]=useState('')
  const [files,setFiles]=useState<CampaignFile[]>([])
  const [target,setTarget]=useState('')
  const [scheduledAt,setScheduledAt]=useState('')
  const [preview,setPreview]=useState<Preview|null>(null)
  const [campaigns,setCampaigns]=useState<Campaign[]>([])
  const [campaignSearch,setCampaignSearch]=useState('')
  const [campaignBox,setCampaignBox]=useState('')
  const [campaignStatus,setCampaignStatus]=useState('')
  const [campaignOffset,setCampaignOffset]=useState(0)
  const [campaignPageSize,setCampaignPageSize]=useState(20)
  const [campaignTotal,setCampaignTotal]=useState(0)
  const [selected,setSelected]=useState<Detail|null>(null)
  const [offset,setOffset]=useState(0)
  const [busy,setBusy]=useState(false)
  const chosen=mailboxId||permitted[0]?.id||''
  const load=useCallback(async()=>{
    try{
      const data=await get<Paginated<Campaign>>(`/bulk-campaigns?limit=${campaignPageSize}&offset=${campaignOffset}&q=${encodeURIComponent(campaignSearch)}&mailbox_id=${encodeURIComponent(campaignBox)}&status=${encodeURIComponent(campaignStatus)}`)
      setCampaigns(data.items);setCampaignTotal(data.total)
    }catch(e){notify(describe(e))}
  },[notify,campaignPageSize,campaignOffset,campaignSearch,campaignBox,campaignStatus])
  useEffect(()=>{void load()},[load])
  const payload=()=>({mailbox_id:chosen,name:name.trim()||'Campagna PEC',source_format:format,
    content:format==='text'?text:'',source_base64:format==='text'?'':base64,
    subject_template:subject,body_template:body,attachments:files.map(({size,...file})=>{void size;return file})})
  const importFile=async(file:File|undefined)=>{
    setPreview(null)
    if(!file)return
    if(file.size>2*1024*1024){notify(tr('File superiore a 2 MiB'));return}
    const next=file.name.toLowerCase().endsWith('.xlsx')?'xlsx':file.name.toLowerCase().endsWith('.csv')?'csv':null
    if(!next){notify(tr('Scegli un file CSV o XLSX'));return}
    setFormat(next);setBase64(asBase64(new Uint8Array(await file.arrayBuffer())));setFileLabel(file.name)
  }
  const addFile=async(file:File|undefined)=>{
    if(!file||busy)return
    if(!file.size||files.length>=100||files.reduce((n,f)=>n+f.size,0)+file.size>20000000){notify(tr('Allegati campagna superiori a 20 MB'));return}
    setBusy(true);setPreview(null)
    try{const content=asBase64(new Uint8Array(await file.arrayBuffer()));setFiles(prev=>[...prev,{filename:file.name,content_type:file.type||'application/octet-stream',content_base64:content,recipient_email:target.trim()||null,size:file.size}])}catch(e){notify(describe(e))}finally{setBusy(false)}
  }
  const previewCampaign=async()=>{setBusy(true);try{setPreview(await post<Preview>('/bulk-campaigns/preview',payload()))}
    catch(e){notify(describe(e))}finally{setBusy(false)}}
  const createCampaign=async()=>{if(!preview){notify(tr('Esegui prima l’anteprima'));return}setBusy(true);try{
    const result=await post<Campaign>('/bulk-campaigns',payload())
    setPreview(null);setFiles([]);setTarget('');setSelected(null);notify(tr('Campagna salvata come bozza, nessun invio avviato'))
    await load();await openCampaign(result.id)
  }catch(e){notify(describe(e))}finally{setBusy(false)}}
  const openCampaign=async(id:string,at=offset)=>{try{
    const data=await get<Detail>(`/bulk-campaigns/${id}?limit=50&offset=${at}`)
    setSelected(data);setOffset(at);setScheduledAt('')
  }catch(e){notify(describe(e))}}
  const changeStatus=async(action:'start'|'pause'|'cancel')=>{if(!selected)return
    if(action==='start'&&!window.confirm(tr('Avviare una PEC distinta per ogni destinatario?')))return
    if(action==='cancel'&&!window.confirm(tr('Annullare le PEC ancora in coda?')))return
    setBusy(true);try{
      await post(`/bulk-campaigns/${selected.id}/${action}`,action==='pause'?{}:{confirmed:true,...(action==='start'&&scheduledAt?{scheduled_at:new Date(scheduledAt).toISOString()}: {})})
      await load();await openCampaign(selected.id);notify(tr('Stato campagna aggiornato'))
    }catch(e){notify(describe(e))}finally{setBusy(false)}}
  return <div className="page-stack">
    <div className="page-heading">
      <UiPageTitle page="bulk"/><p>{tr('Una PEC distinta per ogni destinatario, con anteprima e tracciamento individuale.')}</p></div>
    {permitted.length===0?<section className="surface-panel"><p>{tr('Non hai il permesso Invii massivi su nessuna casella PEC.')}</p></section>:<>
      <section className="surface-panel ui-panel">
        <UiResponsiveDisclosure title={tr('Nuova campagna')} forceOpen={Boolean(preview)||busy}>
        <header className="ui-panel-heading ui-desktop-only"><div><h2>{tr('Nuova campagna')}</h2>
          <p>{tr('La campagna viene salvata come bozza. Nessun invio avviene senza la tua conferma.')}</p></div></header>
        <div className="ui-campaign-editor">
          <div className="ui-campaign-section"><h3>{tr('Dati campagna')}</h3>
            <div className="ui-grid-two">
              <label className="field ui-field"><span>{tr('Casella PEC mittente')}</span><select value={chosen} onChange={e=>{setMailboxId(e.target.value);setPreview(null)}}>
                {permitted.map(b=><option key={b.id} value={b.id}>{b.name} ({b.email_address})</option>)}</select></label>
              <label className="field ui-field"><span>{tr('Nome campagna')}</span><input value={name} maxLength={140} placeholder={tr('Es. Comunicazioni clienti')}
                onChange={e=>{setName(e.target.value);setPreview(null)}}/></label>
            </div>
          </div>
          <div className="ui-campaign-section"><h3>{tr('Destinatari')}</h3>
            <div className="ui-grid-two"><label className="field ui-field"><span>{tr('Formato destinatari')}</span><select value={format}
              onChange={e=>{setFormat(e.target.value as 'text'|'csv'|'xlsx');setPreview(null)}}>
              <option value="text">{tr('Testo multilinea')}</option><option value="csv">{tr('CSV')}</option><option value="xlsx">{tr('Excel XLSX')}</option></select></label>
              <p className="ui-help-text ui-campaign-format-help">{tr('CSV/XLSX: intestazioni obbligatorie, inclusa email, pec o destinatario. Massimo 2.000 righe.')}</p></div>
            {format==='text'?<label className="field ui-field"><span>{tr('Un indirizzo PEC per riga')}</span><textarea rows={5} value={text}
              placeholder={tr('destinatario1@pec.it')} onChange={e=>{setText(e.target.value);setPreview(null)}}/></label>:
              <label className="field ui-field"><span>{tr('Carica un file CSV o XLSX')}</span><input type="file" accept=".csv,.xlsx" onChange={e=>void importFile(e.target.files?.[0])}/>
                {fileLabel&&<small>{fileLabel}</small>}</label>}
          </div>
          <div className="ui-campaign-section"><h3>{tr('Contenuto PEC')}</h3>
            <label className="field ui-field"><span>{tr('Oggetto')}</span><input maxLength={998} value={subject}
              onChange={e=>{setSubject(e.target.value);setPreview(null)}} placeholder={tr('Esempio: Comunicazione per {{Nome}}')}/></label>
            <label className="field ui-field"><span>{tr('Corpo del messaggio')}</span><textarea className="ui-editor-body" rows={7} value={body}
              onChange={e=>{setBody(e.target.value);setPreview(null)}} placeholder={tr('Gentile {{Nome}}, ...')}/></label>
            <p className="ui-help-text">{tr('Usa {{Colonna}} per personalizzare oggetto e corpo con i valori CSV/XLSX.')}</p>
          </div>
          <div className="ui-campaign-section"><h3>{tr('Allegati campagna')}</h3><label className="field ui-field"><span>{tr('Destinatario allegato (vuoto = tutti)')}</span><input type="email" value={target} onChange={e=>setTarget(e.target.value)}/></label><label className="field ui-field"><span>{tr('Aggiungi allegato')}</span><input type="file" disabled={busy} onChange={e=>{const f=e.target.files?.[0];e.target.value='';void addFile(f)}}/></label><p>{tr('Massimo 20 MB complessivi e cinque allegati per destinatario.')}</p>{files.map((f,i)=><div key={i} className="ui-toolbar"><span>{f.filename} · {f.recipient_email||tr('Tutti')}</span><button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>{setFiles(v=>v.filter((_,n)=>n!==i));setPreview(null)}}>{tr('Rimuovi')}</button></div>)}</div>
        </div>
        <div className="ui-action-bar">
          <button className="btn btn-secondary" disabled={busy} onClick={()=>void previewCampaign()}>{tr('Verifica e anteprima')}</button>
          <button className="btn btn-primary" disabled={busy||!preview} onClick={()=>void createCampaign()}>{tr('Salva bozza campagna')}</button>
        </div>
        {preview&&<div className="ui-section"><h3>{tr('Anteprima convalidata')}: {preview.count} {tr('destinatari')}</h3>
          <p>{tr('Allegati campagna')}: {preview.attachment_count||0}</p><p>{tr('Colonne')}: {preview.headers.join(', ')} · {tr('Placeholder')}: {preview.placeholders.join(', ')||tr('Nessuno')}</p>
          <div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('PEC')}</th><th role="columnheader" scope="col">{tr('Oggetto')}</th><th role="columnheader" scope="col">{tr('Anteprima corpo')}</th></tr></thead>
            <tbody role="rowgroup">{preview.sample.map(x=><tr key={x.email} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('PEC')}>{x.email}</td><td role="cell" data-mobile-cell="field" data-label={tr('Oggetto')}>{x.subject}</td><td role="cell" data-mobile-cell="field" data-label={tr('Anteprima corpo')}>{x.body}</td></tr>)}</tbody></table></div></div>}
      </UiResponsiveDisclosure></section>
      <section className="surface-panel ui-panel"><div className="panel-head"><h2>{tr('Campagne create')}</h2>
        <button className="btn btn-secondary" onClick={()=>void load()}><RefreshCw size={15}/>{tr('Aggiorna')}</button></div>
        <UiFilterDialog className="ui-filter-group" title={`${tr('Filtri')} · ${[campaignSearch,campaignBox,campaignStatus].filter(Boolean).length}`}>
        <div className="ui-form-grid ui-list-filters">
          <label className="field"><span>{tr('Cerca campagna')}</span><UiSearchInput value={campaignSearch}
            onChange={e=>{setCampaignSearch(e.target.value);setCampaignOffset(0)}}/></label>
          <label className="field"><span>{tr('Casella PEC')}</span><select value={campaignBox}
            onChange={e=>{setCampaignBox(e.target.value);setCampaignOffset(0)}}>
            <option value="">{tr('Tutte le caselle')}</option>
            {permitted.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}
          </select></label>
          <label className="field"><span>{tr('Stato campagna')}</span><select value={campaignStatus}
            onChange={e=>{setCampaignStatus(e.target.value);setCampaignOffset(0)}}>
            <option value="">{tr('Tutti gli stati')}</option>
            {['draft','scheduled','running','paused','completed','completed_with_errors','cancelled','failed'].map(s=><option key={s} value={s}>{tr(s)}</option>)}
          </select></label>
        </div>
        </UiFilterDialog>
        <div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Campagna')}</th><th role="columnheader" scope="col">{tr('Casella')}</th><th role="columnheader" scope="col">{tr('Stato')}</th><th role="columnheader" scope="col">{tr('Destinatari')}</th><th role="columnheader" scope="col">{tr('Operazioni')}</th></tr></thead><tbody role="rowgroup">
          {campaigns.map(c=><tr key={c.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Campagna')}>{c.name}</td><td role="cell" data-mobile-cell="field" data-label={tr('Casella')}>{boxes.find(b=>b.id===c.mailbox_id)?.name||c.mailbox_id}</td>
            <td role="cell" data-mobile-cell="compact" data-label={tr('Stato')}>{tr(c.status)}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Destinatari')}>{c.recipient_count}</td><td role="cell" data-mobile-cell="action" data-label={tr('Operazioni')}><button className="btn btn-secondary btn-sm" onClick={()=>void openCampaign(c.id,0)}>{tr('Apri dettagli')}</button></td></tr>)}</tbody></table></div>
        {!campaigns.length&&<p>{tr('Nessuna campagna presente.')}</p>}
        <Pagination total={campaignTotal} offset={campaignOffset} pageSize={campaignPageSize}
          onChange={setCampaignOffset} onPageSizeChange={n=>{setCampaignPageSize(n);setCampaignOffset(0)}}/>
      </section>
      {selected&&<section className="surface-panel"><div className="panel-head"><div><h2>{selected.name}</h2>
        <p>{tr('Stato')}: {tr(selected.status)} · {selected.recipient_count} {tr('destinatari')}</p></div></div>
        <p>{Object.entries(selected.counts).map(([k,v])=>`${tr(k)}: ${v}`).join(' · ')||tr('Non ancora avviata')}</p>
        {selected.scheduled_at&&<p>{tr('Invio pianificato')}: {new Date(selected.scheduled_at).toLocaleString()}</p>}
        {['draft','paused'].includes(selected.status)&&<label className="field ui-field"><span>{tr('Pianifica invio (facoltativo, ora locale)')}</span><input type="datetime-local" value={scheduledAt} onChange={e=>setScheduledAt(e.target.value)}/></label>}
        <div className="ui-toolbar">
          {(selected.status==='draft'||selected.status==='paused')&&<button className="btn btn-primary" disabled={busy}
            onClick={()=>void changeStatus('start')}><Play size={16}/>{scheduledAt?tr('Pianifica campagna'):tr(selected.status==='paused'?'Riprendi':'Avvia campagna')}</button>}
          {['running','scheduled'].includes(selected.status)&&<button className="btn btn-secondary" disabled={busy}
            onClick={()=>void changeStatus('pause')}><Pause size={16}/>{tr('Sospendi')}</button>}
          {['draft','paused','running','scheduled'].includes(selected.status)&&<button className="btn btn-danger" disabled={busy}
            onClick={()=>void changeStatus('cancel')}><XCircle size={16}/>{tr('Annulla coda')}</button>}
          <button className="btn btn-secondary" onClick={()=>void openCampaign(selected.id)}><CheckCircle2 size={16}/>{tr('Aggiorna esiti')}</button>
          <button className="btn btn-secondary" onClick={()=>void download(`/bulk-campaigns/${selected.id}/export.csv`, `campagna-${selected.id}.csv`)}>
            <Download size={16}/>{tr('Esporta report CSV')}</button></div>
        <div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">#</th><th role="columnheader" scope="col">{tr('Destinatario')}</th><th role="columnheader" scope="col">{tr('Stato')}</th><th role="columnheader" scope="col">{tr('Esito PEC')}</th><th role="columnheader" scope="col">{tr('ID messaggio')}</th></tr></thead><tbody role="rowgroup">
          {selected.recipients.map(r=><tr key={r.id} role="row"><td role="cell" data-mobile-cell="primary" data-label="#">{r.ordinal}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Destinatario')}>{r.email}</td><td role="cell" data-mobile-cell="compact" data-label={tr('Stato')}>{tr(r.status)}{r.error_type&&<small> ({r.error_type})</small>}</td><td role="cell" data-mobile-cell="field" data-label={tr('Esito PEC')}>{r.delivery_status?tr(r.delivery_status):'—'}</td><td role="cell" data-mobile-cell="field" data-label={tr('ID messaggio')}>{r.message_id?.slice(0,8)||'—'}</td></tr>)}</tbody></table></div>
        <div className="ui-toolbar"><button className="btn btn-secondary btn-sm" disabled={offset<=0} onClick={()=>void openCampaign(selected.id,Math.max(0,offset-50))}>{tr('Precedente')}</button>
          <span>{offset+1}–{Math.min(offset+50,selected.recipient_count)} / {selected.recipient_count}</span>
          <button className="btn btn-secondary btn-sm" disabled={offset+50>=selected.recipient_count} onClick={()=>void openCampaign(selected.id,offset+50)}>{tr('Successivo')}</button></div>
      </section>}
    </>}
  </div>
}
