import {storageRole} from './HostStorage'
import { UiSearchInput } from './UiPrimitives'
import { UiPageTitle } from './UiPrimitives'
import { UiInfoDialog,UiColorInput, UiResponsiveDisclosure, UiFilterDialog, UiActionMenu,UiActionBar } from './UiPrimitives'
import { LabelBadge } from './LabelBadge'
import { RuleBuilder, initialRule, ruleNarrative, serializeRule, type RuleNode } from './RuleBuilder'
import { Pagination } from './Pagination'
import { RuleRunPanel } from './RuleRunPanel'
import { displaySubject, displaySender } from '../lib/display'
import { PrincipalSearch, type SearchPrincipal } from './PrincipalSearch'
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { Bell, KeyRound, Plus, Save, Trash2, X } from 'lucide-react'
import { get, post, patch, api } from '../lib/api'
import { useI18n, useLocale } from '../lib/i18n'
import type { Mailbox, Message, Paginated } from '../lib/types'

export type DraftRecord = { id: string; mailbox_id: string; to: string[]; cc: string[]; bcc: string[];
  subject: string; body: string; body_html?:string|null;forward_message_id?:string|null; in_reply_to?: string | null; reply_message_id?:string|null; reply_mode?:'reply'|'reply_all'|null; signature_id?:string|null; shared_group_id?:string|null;shared_group_name?:string|null;can_edit?:boolean;can_delete?:boolean; updated_at: string; status: string;
  attachments: { id: string; filename: string; size_bytes: number }[] }
export type ComposeSeed = { mailbox_id?: string; to?: string; cc?: string; bcc?: string;
  subject?: string; body?: string; body_html?:string|null; in_reply_to?: string; reply_message_id?:string; reply_mode?:'reply'|'reply_all'; reply_token?:string; reply_sender?:string; reply_legacy_unverified?:boolean; signature_id?:string;shared_group_id?:string;can_change_share?:boolean; forward_message_id?: string; draft_id?: string; attachments?: DraftRecord['attachments'] }

type ExtraProps = { boxes: Mailbox[]; notify: (message: string) => void }
const errorText = (e: unknown) => e instanceof Error ? e.message : 'Operazione fallita'
const boxName = (boxes: Mailbox[], id: string) => boxes.find(box => box.id === id)?.name || id

export function ContactsPage({ notify,admin=false,openMessage,privateMode=false }: {privateMode?:boolean; notify: ExtraProps['notify'];admin?:boolean;openMessage:(id:string)=>void }) {
  const tr = useI18n()

  type Contact = { id: string; name: string; email: string; company: string; phone: string; notes: string }
  const [scope,setScope]=useState<'personal'|'shared'>('personal')
  const [sharedEnabled,setSharedEnabled]=useState(false)
  const [sharedManage,setSharedManage]=useState(false)
  const [conversation,setConversation]=useState<Contact|null>(null)
  const writable=scope==='personal'||admin||sharedManage
  const route=scope==='shared'?'/contacts/shared':'/contacts'
  useEffect(()=>{void get<{enabled:boolean;can_manage:boolean}>('/contacts/shared-settings').then(v=>{setSharedEnabled(v.enabled);setSharedManage(v.can_manage)}).catch(()=>{})},[])
  const [contacts, setContacts] = useState<Contact[]>([])
  const [search, setSearch] = useState('')
  const [contactOffset,setContactOffset] = useState(0)
  const [contactPageSize,setContactPageSize]=useState(20)
  const [contactsTotal,setContactsTotal]=useState(0)
  const [form, setForm] = useState({ name: '', email: '', company: '', phone: '', notes: '' })
  const [editing, setEditing] = useState('')
  const loadSequence=useRef(0)
  const load = useCallback(() => {const sequence=++loadSequence.current;void get<Paginated<Contact>>(`/contacts?scope=${scope}&paginated=true&offset=${contactOffset}&limit=${contactPageSize}&q=${encodeURIComponent(search)}`).then(data=>{if(sequence===loadSequence.current){setContacts(data.items);setContactsTotal(data.total)}}).catch(e => {if(sequence===loadSequence.current)notify(errorText(e))}) }, [notify,contactOffset,search,contactPageSize,scope])
  useEffect(()=>{load();return()=>{loadSequence.current++}}, [load])
  const save = async (event: FormEvent) => {
    event.preventDefault()
    try {
      if (editing) await patch(`${route}/${editing}`, form)
      else await post(route, form)
      setEditing(''); setForm({ name: '', email: '', company: '', phone: '', notes: '' })
      window.dispatchEvent(new Event('xtrapec-contacts-changed'));load(); notify('Contatto salvato')
    } catch (e) { notify(errorText(e)) }
  }
  const remove = async (id: string) => {
    if (!window.confirm(tr('Eliminare questo contatto?'))) return
    try { await api(`${route}/${id}`, { method: 'DELETE' }); window.dispatchEvent(new Event('xtrapec-contacts-changed'));load() } catch (e) { notify(errorText(e)) }
  }
  return <div className="page-stack"><div className="page-heading"><UiPageTitle page="contacts"/><p>{tr(privateMode?'Rubrica personale':'Rubrica personale e aziendale')}</p></div>
    {!privateMode&&<div className="surface-panel ui-panel"><label className="field"><span>{tr('Tipo rubrica')}</span><select value={scope} onChange={e=>{loadSequence.current++;setScope(e.target.value as 'personal'|'shared');setContactOffset(0);setContactsTotal(0);setEditing('');setForm({name:'',email:'',company:'',phone:'',notes:''});setContacts([])}}><option value="personal">{tr('Rubrica personale')}</option>{(sharedEnabled||admin)&&<option value="shared">{tr('Rubrica aziendale')}</option>}</select></label>{admin&&<label className="ui-checkline"><input type="checkbox" checked={sharedEnabled} onChange={e=>{const enabled=e.target.checked;void api<{enabled:boolean}>('/contacts/shared-settings',{method:'PUT',body:JSON.stringify({enabled})}).then(v=>setSharedEnabled(v.enabled)).catch(err=>notify(errorText(err)))}}/>{tr('Abilita rubrica aziendale per tutti gli utenti')}</label>}</div>}
    {writable&&<section className="surface-panel"><UiResponsiveDisclosure title={tr(editing ? 'Modifica contatto' : 'Nuovo contatto')} forceOpen={Boolean(editing)}><form className="stack-form" onSubmit={save}><h2 className="ui-desktop-only">{tr(editing ? 'Modifica contatto' : 'Nuovo contatto')}</h2>
      <div className="config-grid">{(['name','email','company','phone'] as const).map(k => <label key={k} className="field"><span>{tr({name:'Nome',email:'Indirizzo email',company:'Azienda',phone:'Telefono'}[k])}</span><input type={k==='email'?'email':'text'} required={k==='email'||k==='name'} value={form[k]} onChange={e => setForm(x => ({...x,[k]:e.target.value}))} /></label>)}</div>
      <label className="field"><span>{tr("Note")}</span><input value={form.notes} maxLength={1000} onChange={e => setForm(x => ({...x,notes:e.target.value}))}/></label>
      <div className="form-actions"><button className="btn btn-primary" type="submit"><Save size={16}/> {tr("Salva contatto")}</button>{editing && <button type="button" className="btn btn-secondary" onClick={() => {setEditing('');setForm({name:'',email:'',company:'',phone:'',notes:''})}}>{tr("Annulla")}</button>}</div>
    </form></UiResponsiveDisclosure></section>}
    <div className="surface-panel table-panel"><div className="toolbar"><UiFilterDialog title={`${tr('Filtri')} · ${search?1:0}`}><UiSearchInput aria-label={tr("Cerca contatto...")} placeholder={tr("Cerca contatto...")} value={search} onChange={e => { setSearch(e.target.value);setContactOffset(0) }}/></UiFilterDialog></div>
      <div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr("Nome")}</th><th role="columnheader" scope="col">{tr("Email")}</th><th role="columnheader" scope="col">{tr("Azienda")}</th><th role="columnheader" scope="col">{tr("Telefono")}</th><th role="columnheader" scope="col">{tr("Azioni")}</th></tr></thead><tbody role="rowgroup">{contacts.map(c => <tr key={c.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr("Nome")}>{c.name}</td><td role="cell" data-mobile-cell="field" data-label={tr("Email")}>{c.email}</td><td role="cell" data-mobile-cell="field" data-label={tr("Azienda")}>{c.company}</td><td role="cell" data-mobile-cell="field" data-label={tr("Telefono")}>{c.phone}</td><td role="cell" data-mobile-cell="action" data-label={tr("Azioni")}><UiActionMenu label={tr('Azioni')} items={[{label:tr('Conversazioni con il contatto'),onClick:()=>setConversation(c)},...(writable?[{label:tr('Modifica'),onClick:()=>{setEditing(c.id);setForm({name:c.name,email:c.email,company:c.company,phone:c.phone,notes:c.notes})}},{label:tr('Elimina'),danger:true,onClick:()=>void remove(c.id)}]:[])]}/></td></tr>)}</tbody></table></div>
      <Pagination total={contactsTotal} offset={contactOffset} pageSize={contactPageSize} onChange={setContactOffset} onPageSizeChange={setContactPageSize}/>
    </div>{conversation&&<ContactConversation email={conversation.email} onClose={()=>setConversation(null)} openMessage={id=>{setConversation(null);openMessage(id)}}/>}</div>
}

function ContactConversation({email,onClose,openMessage}:{email:string;onClose:()=>void;openMessage:(id:string)=>void}){
 const tr=useI18n(),locale=useLocale()
 const [offset,setOffset]=useState(0),[limit,setLimit]=useState(20)
 const [data,setData]=useState<Paginated<Message>|null>(null),[error,setError]=useState('')
 useEffect(()=>{let live=true;setData(null);setError('');void get<Paginated<Message>>(`/messages?contact_email=${encodeURIComponent(email)}&offset=${offset}&limit=${limit}`).then(v=>{if(live)setData(v)}).catch(e=>{if(live)setError(errorText(e))});return()=>{live=false}},[email,offset,limit])
 return <UiInfoDialog title={tr('Conversazioni con il contatto')} description={email} onClose={onClose}>
  {error?<p role="alert">{tr(error)}</p>:!data?<p role="status">{tr('Caricamento...')}</p>:<div className="ui-section-stack">
   {data.items.length===0?<p>{tr('Nessun messaggio per questo contatto')}</p>:<div className="ui-table-wrap"><table className="ui-responsive-table ui-table-compact" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Oggetto')}</th><th role="columnheader" scope="col">{tr('Data')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th></tr></thead><tbody role="rowgroup">{data.items.map(m=><tr key={m.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr('Oggetto')}><strong>{displaySubject(m.subject)}</strong><div className="ui-help-text">{tr(m.direction==='inbound'?'In arrivo':'Inviate')} · {displaySender(m.sender)}</div></td><td role="cell" data-mobile-cell="field" data-label={tr('Data')}>{new Date(m.received_at).toLocaleString(locale==='it'?'it-IT':'en-GB')}</td><td role="cell" data-mobile-cell="action" data-label={tr('Azioni')}><button type="button" className="btn btn-secondary btn-sm" onClick={()=>openMessage(m.id)}>{tr('Apri')}</button></td></tr>)}</tbody></table></div>}
   <Pagination total={data.total} offset={offset} pageSize={limit} onChange={setOffset} onPageSizeChange={setLimit}/>
  </div>}
 </UiInfoDialog>
}

export function DraftsPage({ boxes, notify, edit }: ExtraProps & { edit: (draft: DraftRecord) => void }) {
  const tr = useI18n()

  const [items, setItems] = useState<DraftRecord[]>([])
  const [preview,setPreview]=useState<DraftRecord|null>(null)
  const [draftOffset,setDraftOffset] = useState(0)
  const [draftPageSize,setDraftPageSize]=useState(20)
  const [draftTotal,setDraftTotal]=useState(0)
  const [search,setSearch]=useState('')
  const [mailboxId,setMailboxId]=useState('')
  const [attachmentFilter,setAttachmentFilter]=useState('')
  const load = useCallback(() => {void get<Paginated<DraftRecord>>(`/drafts?paginated=true&offset=${draftOffset}&limit=${draftPageSize}&mailbox_id=${encodeURIComponent(mailboxId)}&q=${encodeURIComponent(search)}&attachments=${encodeURIComponent(attachmentFilter)}`).then(data=>{setItems(data.items);setDraftTotal(data.total)}).catch(e=>notify(errorText(e)))},[notify,draftOffset,draftPageSize,mailboxId,search,attachmentFilter])
  useEffect(load,[load])
  const remove = async(id: string) => {
    if (!window.confirm(tr('Eliminare questa bozza?'))) return
    try {await api(`/drafts/${id}`,{method:'DELETE'});load()} catch(e){notify(errorText(e))}
  }
  return <div className="page-stack"><div className="page-heading"><UiPageTitle page="drafts"/><p>{tr("Le bozze sono private o condivise con un gruppo autorizzato e non vengono spedite automaticamente.")}</p></div>
    <div className="surface-panel table-panel">
      <UiFilterDialog className="ui-filter-group ui-inset" title={`${tr('Filtri')} · ${[search,mailboxId,attachmentFilter].filter(Boolean).length}`}>
      <div className="ui-form-grid ui-list-filters">
        <label className="field"><span>{tr('Cerca nelle bozze')}</span>
          <UiSearchInput value={search} placeholder={tr('Oggetto o destinatario')}
            onChange={e=>{setSearch(e.target.value);setDraftOffset(0)}}/></label>
        <label className="field"><span>{tr('Casella PEC')}</span>
          <select value={mailboxId} onChange={e=>{setMailboxId(e.target.value);setDraftOffset(0)}}>
            <option value="">{tr('Tutte le caselle')}</option>
            {boxes.filter(b=>b.permissions.send||b.permissions.reply).map(b=><option value={b.id} key={b.id}>{b.name}</option>)}
          </select></label>
        <label className="field"><span>{tr('Allegati')}</span>
          <select value={attachmentFilter} onChange={e=>{setAttachmentFilter(e.target.value);setDraftOffset(0)}}>
            <option value="">{tr('Indifferente')}</option>
            <option value="with">{tr('Con allegati')}</option>
            <option value="without">{tr('Senza allegati')}</option>
          </select></label>
      </div>
      </UiFilterDialog>
      <div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr("Casella")}</th><th role="columnheader" scope="col">{tr("Destinatari")}</th><th role="columnheader" scope="col">{tr("Oggetto")}</th><th role="columnheader" scope="col">{tr("Allegati")}</th><th role="columnheader" scope="col">{tr("Azioni")}</th></tr></thead><tbody role="rowgroup">{items.map(d => <tr key={d.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr("Casella")}>{boxName(boxes,d.mailbox_id)}</td><td role="cell" data-mobile-cell="compact" data-label={tr("Destinatari")}>{d.to.join(', ')||'—'}</td><td role="cell" data-mobile-cell="field" data-label={tr("Oggetto")}><div className="ui-state-stack">{d.subject||tr('(senza oggetto)')}<small className="tiny-text">{d.shared_group_name||tr('Bozza privata')}</small></div></td><td role="cell" data-mobile-cell="compact" data-label={tr("Allegati")}>{d.attachments.length}</td><td role="cell" data-mobile-cell="action" data-label={tr("Azioni")}><div className="action-group"><button className="btn btn-secondary" onClick={()=>d.can_edit!==false?edit(d):setPreview(d)}>{tr("Apri")}</button>{d.can_delete!==false&&<button className="btn btn-danger" onClick={()=>void remove(d.id)}><Trash2 size={14}/></button>}</div></td></tr>)}</tbody></table></div>{items.length===0&&<p className="empty">{tr("Nessuna bozza salvata.")}</p>}<Pagination total={draftTotal} offset={draftOffset} pageSize={draftPageSize} onChange={setDraftOffset} onPageSizeChange={setDraftPageSize}/></div>
    {preview&&<UiInfoDialog title={preview.subject||tr('(senza oggetto)')} description={preview.body} onClose={()=>setPreview(null)}/>}
  </div>
}

type Label = { id: string; mailbox_id: string; mailbox_ids: string[]; name: string; color: string }
type Rule = { id: string; mailbox_id: string; name: string; active: boolean; priority: number; stop_processing: boolean;
 match_field: string; match_text: string; expression: RuleNode | null; assign_user_id: string | null; assign_group_id: string | null; state: string | null; label_id: string | null; assign_user_name?:string|null;assign_group_name?:string|null }
export function WorkflowPage({ boxes, notify,privateMode=false, preview=false }: ExtraProps & {privateMode?:boolean;preview?:boolean}) {
  const tr = useI18n()

  const manageable = boxes.filter(b=>b.permissions.manage)
  const [box, setBox] = useState(manageable[0]?.id || '')
  const [labels,setLabels] = useState<Label[]>([])
  const [rules,setRules] = useState<Rule[]>([])
  const [ruleUser,setRuleUser]=useState<SearchPrincipal|null>(null)
  const [ruleGroup,setRuleGroup]=useState<SearchPrincipal|null>(null)
  const [labelForm,setLabelForm] = useState({name:'',color:''})
  const [labelExtraMailboxes,setLabelExtraMailboxes]=useState<string[]>([])
  const [customLabelColor,setCustomLabelColor]=useState(false)
  const [editLabelColors,setEditLabelColors]=useState<Record<string,string>>({})
  const [ruleForm,setRuleForm] = useState({name:'',match_field:'subject',match_text:'',priority:100,active:true,stop_processing:false,assign_user_id:'',assign_group_id:'',state:'',label_id:''})
  const [runTarget,setRunTarget]=useState<{id:string;name:string}|null>(null)
  const [editingRule,setEditingRule]=useState<string|null>(null)
  const [ruleBusy,setRuleBusy]=useState(false)
  const [ruleExpression,setRuleExpression] = useState<RuleNode>(initialRule())
  const [ruleOffset,setRuleOffset] = useState(0)
  const [rulePageSize,setRulePageSize]=useState(20)
  const [ruleTotal,setRuleTotal] = useState(0)
  const workflowLoadSequence=useRef(0)
  const load = useCallback(() => {
    if(!box) return
    const seq=++workflowLoadSequence.current
    void Promise.all([get<Label[]>(`/workflow/mailboxes/${box}/labels`),get<Paginated<Rule>>(`/workflow/mailboxes/${box}/rules?paginated=true&offset=${ruleOffset}&limit=${rulePageSize}`)]).then(([l,r])=>{if(seq===workflowLoadSequence.current){setLabels(l);setRules(r.items);setRuleTotal(r.total)}}).catch(e=>{if(seq===workflowLoadSequence.current)notify(errorText(e))})
  },[box,notify,ruleOffset,rulePageSize]);useEffect(()=>{load();return()=>{workflowLoadSequence.current++}},[load])
  const addLabel=async(e:FormEvent)=>{e.preventDefault();try{
    await post(`/workflow/mailboxes/${box}/labels`,{name:labelForm.name,mailbox_ids:labelExtraMailboxes,
      ...(customLabelColor?{color:labelForm.color||'#B45309'}:{})})
    setLabelForm({name:'',color:''});setCustomLabelColor(false);setLabelExtraMailboxes([]);load()
  }catch(e){notify(errorText(e))}}
  const saveLabelColor=async(label:Label)=>{
    const color=editLabelColors[label.id]||label.color
    try{await patch(`/workflow/mailboxes/${box}/labels/${label.id}`,{color});load();notify(tr('Colore etichetta aggiornato'))}
    catch(e){notify(errorText(e))}
  }
  const clearRule=()=>{setEditingRule(null);setRuleForm({name:'',match_field:'subject',match_text:'',priority:100,active:true,stop_processing:false,assign_user_id:'',assign_group_id:'',state:'',label_id:''});setRuleExpression(initialRule());setRuleUser(null);setRuleGroup(null)}
  const startRule=(r:Rule)=>{setRuleForm({name:r.name,match_field:r.match_field,match_text:r.match_text,priority:r.priority,active:r.active,stop_processing:r.stop_processing,assign_user_id:'',assign_group_id:'',state:r.state||'',label_id:r.label_id||''});setRuleExpression(r.expression||{type:'condition',field:r.match_field as 'subject'|'sender'|'body'|'all',operator:'contains',value:r.match_text});setRuleUser(r.assign_user_id?{id:r.assign_user_id,name:r.assign_user_name||tr('Assegnatario non disponibile'),secondary:''}:null);setRuleGroup(r.assign_group_id?{id:r.assign_group_id,name:r.assign_group_name||tr('Assegnatario non disponibile'),secondary:''}:null);setEditingRule(r.id);setEditRequest(++editSequence.current)}
  const closeRule=()=>{if(!ruleBusy)clearRule()}
  const ruleRef=useRef<HTMLElement>(null)
  const editSequence=useRef(0)
  const [editRequest,setEditRequest]=useState(0)
  useEffect(()=>{if(!editingRule||!editRequest)return
    const frame=window.requestAnimationFrame(()=>{ruleRef.current?.scrollIntoView({block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});ruleRef.current?.focus({preventScroll:true})})
    return()=>window.cancelAnimationFrame(frame)
  },[editingRule,editRequest])
  const addRule=async(e:FormEvent)=>{e.preventDefault();if(ruleBusy)return;setRuleBusy(true);try{const payload={...ruleForm,expression:serializeRule(ruleExpression),assign_user_id:ruleUser?.id||null,assign_group_id:ruleGroup?.id||null,state:ruleForm.state||null,label_id:ruleForm.label_id||null};if(editingRule)await api(`/workflow/mailboxes/${box}/rules/${editingRule}`,{method:'PUT',body:JSON.stringify(payload)});else await post(`/workflow/mailboxes/${box}/rules`,payload);clearRule();load();notify(tr('Regola salvata'))}catch(e){notify(errorText(e))}finally{setRuleBusy(false)}}
  const remove=async(path:string)=>{if(!window.confirm(tr('Confermare eliminazione?')))return;try{await api(path,{method:'DELETE'});load()}catch(e){notify(errorText(e))}}
  const ruleEditor=<form className="stack-form" onSubmit={addRule}>
        <label className="ui-checkline"><input type="checkbox" checked={ruleForm.active} onChange={e=>setRuleForm(v=>({...v,active:e.target.checked}))}/>{tr('Regola attiva')}</label>
        <label className="field"><span>{tr("Nome")}</span><input required value={ruleForm.name} onChange={e=>setRuleForm({...ruleForm,name:e.target.value})}/></label>
        <RuleBuilder value={ruleExpression} onChange={setRuleExpression} />
        <label className="field"><span>{tr("Priorità (più basso = prima)")}</span><input type="number" min={0} max={10000} value={ruleForm.priority} onChange={e=>setRuleForm({...ruleForm,priority:Number(e.target.value)})}/></label>
        {!privateMode&&<div className="ui-section"><h3 className="ui-section-heading">{tr('Assegna automaticamente a utente o gruppo')}</h3>
          <div className="ui-form-grid"><div><PrincipalSearch kind="user" mailboxId={box} onSelect={p=>{setRuleUser(p);setRuleGroup(null)}}/>
            {ruleUser&&<div className="principal-picked"><span>{ruleUser.name}</span><button className="btn btn-quiet btn-sm" type="button" onClick={()=>setRuleUser(null)}>{tr('Rimuovi assegnatario')}</button></div>}</div>
            <div><PrincipalSearch kind="group" mailboxId={box} onSelect={p=>{setRuleGroup(p);setRuleUser(null)}}/>
            {ruleGroup&&<div className="principal-picked"><span>{ruleGroup.name}</span><button className="btn btn-quiet btn-sm" type="button" onClick={()=>setRuleGroup(null)}>{tr('Rimuovi assegnatario')}</button></div>}</div></div></div>}
        <label className="field"><span>{tr("Stato")}</span><select value={ruleForm.state} onChange={e=>setRuleForm({...ruleForm,state:e.target.value})}><option value="">{tr("Non modificare")}</option><option value="unmanaged">{tr("Da gestire")}</option><option value="managed">{tr("Gestita")}</option><option value="spam">{tr("Spam")}</option></select></label>
        <label className="field"><span>{tr("Etichetta")}</span><select value={ruleForm.label_id} onChange={e=>setRuleForm({...ruleForm,label_id:e.target.value})}><option value="">{tr("Nessuna")}</option>{labels.map(l=><option key={l.id} value={l.id}>{l.name}</option>)}</select></label>
        <label className="ui-checkline"><input type="checkbox" checked={ruleForm.stop_processing} onChange={e=>setRuleForm(v=>({...v,stop_processing:e.target.checked}))}/>{tr('Salta regole successive')}</label>
        <div className="ui-section"><strong>{tr('Anteprima della regola')}</strong><p className="rule-summary" aria-live="polite">{ruleNarrative(ruleExpression,{user:ruleUser?.name,group:ruleGroup?.name,state:ruleForm.state,label:labels.find(l=>l.id===ruleForm.label_id)?.name,stop:ruleForm.stop_processing},tr)}</p></div>
        <UiActionBar>{editingRule&&<button type="button" className="btn btn-secondary" disabled={ruleBusy} onClick={closeRule}>{tr('Annulla')}</button>}<button className="btn btn-primary" disabled={ruleBusy||preview} type="submit"><Save size={16}/> {tr(editingRule?'Salva modifiche':'Crea regola')}</button></UiActionBar></form>
  return <div className="page-stack"><div className="page-heading"><UiPageTitle page="workflow"/><p>{tr("Le regole si applicano ai nuovi messaggi. Usa Esegui ora per la posta già sincronizzata.")}</p></div>
    <div className="surface-panel"><label className="field"><span>{tr("Casella PEC")}</span><select value={box} disabled={ruleBusy} onChange={e=>{workflowLoadSequence.current++;clearRule();setRunTarget(null);setRules([]);setLabels([]);setRuleTotal(0);setBox(e.target.value);setRuleOffset(0)}}>{manageable.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label></div>
    {box && <div className="settings-grid"><section className="surface-panel ui-panel"><h2>{tr("Etichette")}</h2><UiResponsiveDisclosure title={tr("Crea etichetta")}><form className="stack-form" onSubmit={addLabel}><label className="field"><span>{tr("Nome etichetta")}</span><input required maxLength={80} value={labelForm.name} onChange={e=>setLabelForm({...labelForm,name:e.target.value})}/></label><label className="ui-checkline"><input type="checkbox" checked={customLabelColor}
        onChange={e=>setCustomLabelColor(e.target.checked)}/>{tr('Scegli un colore personalizzato')}</label>
        {customLabelColor&&<UiColorInput label={tr('Colore')} value={labelForm.color||'#B45309'} onChange={color=>setLabelForm({...labelForm,color})}/>}<div className="label-targets"><strong>{tr('Altre caselle dove rendere disponibile l’etichetta')}</strong>{manageable.filter(b=>b.id!==box).map(b=><label key={b.id} className="ui-checkline"><input type="checkbox" checked={labelExtraMailboxes.includes(b.id)} onChange={e=>setLabelExtraMailboxes(ids=>e.target.checked?[...ids,b.id]:ids.filter(id=>id!==b.id))}/>{b.name}</label>)}</div><button className="btn btn-primary" type="submit"><Plus size={16}/> {tr("Crea etichetta")}</button></form></UiResponsiveDisclosure>
      <div className="simple-list">{labels.map(l=><div key={l.id} className="simple-item ui-label-row"><LabelBadge label={l}/> <small className="muted-line">({l.mailbox_ids?.length||1} {tr('caselle')})</small>
        <UiColorInput label={tr('Colore')} ariaLabel={`${tr('Colore')} · ${l.name}`} value={editLabelColors[l.id]||l.color}
          onChange={color=>setEditLabelColors(v=>({...v,[l.id]:color}))}/>
        <button type="button" className="btn btn-secondary btn-sm" disabled={!editLabelColors[l.id]||editLabelColors[l.id]===l.color}
          onClick={()=>void saveLabelColor(l)}>{tr('Salva colore')}</button>
        <button className="icon-button" aria-label={`${tr('Elimina etichetta')} ${l.name}`} onClick={()=>void remove(`/workflow/mailboxes/${box}/labels/${l.id}`)}><Trash2 size={15}/></button></div>)}</div></section>
      <section ref={ruleRef} tabIndex={-1} aria-label={tr(editingRule?"Modifica regola":"Nuova regola")} className="surface-panel ui-panel ui-scroll-target"><UiResponsiveDisclosure title={tr(editingRule?"Modifica regola":"Nuova regola")} forceOpen={!!editingRule}><h2 className="ui-desktop-only">{tr(editingRule?"Modifica regola":"Nuova regola")}</h2>{ruleEditor}</UiResponsiveDisclosure></section></div>}
    {box && <div className="surface-panel table-panel"><div className="panel-head table-title-row"><h2>{tr("Regole")} <span className="count-badge">{ruleTotal}</span></h2></div><div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr("Regola")}</th><th role="columnheader" scope="col">{tr("Condizione")}</th><th role="columnheader" scope="col">{tr("Azioni della regola")}</th><th role="columnheader" scope="col">{tr("Priorità")}</th><th role="columnheader" scope="col">{tr("Azioni")}</th></tr></thead><tbody role="rowgroup">{rules.map(r=><tr key={r.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr("Regola")}>{r.name} {r.active?'':tr('(disattivata)')}</td><td className="rule-summary" role="cell" data-mobile-cell="field" data-label={tr("Condizione")}>{ruleNarrative(r.expression||{type:'condition',field:r.match_field as 'subject'|'sender'|'body'|'all',operator:'contains',value:r.match_text},{user:r.assign_user_id?(r.assign_user_name||tr('Assegnatario non disponibile')):null,group:r.assign_group_id?(r.assign_group_name||tr('Assegnatario non disponibile')):null,state:r.state,label:r.label_id?(labels.find(l=>l.id===r.label_id)?.name||tr('Etichetta non disponibile')):null,stop:r.stop_processing},tr)}</td><td role="cell" data-mobile-cell="field" data-label={tr("Azioni della regola")}><div className="ui-state-stack">{r.assign_user_id&&<span>{tr('Assegna a utente')}: {r.assign_user_name||tr('Assegnatario non disponibile')}</span>}{r.assign_group_id&&<span>{tr('Assegna a gruppo')}: {r.assign_group_name||tr('Assegnatario non disponibile')}</span>}{r.state&&<span>{tr('Stato')}: {tr(r.state==='managed'?'Gestita':r.state==='spam'?'Spam':'Da gestire')}</span>}{r.label_id&&<span>{tr('Etichetta')}: {labels.find(l=>l.id===r.label_id)?.name||tr('Etichetta non disponibile')}</span>}{!r.assign_user_id&&!r.assign_group_id&&!r.state&&!r.label_id&&<span>{tr('Nessuna azione')}</span>}</div></td><td role="cell" data-mobile-cell="compact" data-label={tr("Priorità")}>{r.priority}</td><td role="cell" data-mobile-cell="action" data-label={tr("Azioni")}><UiActionMenu label={tr('Azioni')} items={[{label:tr('Modifica'),disabled:ruleBusy,onClick:()=>startRule(r)},...(!preview?[{label:tr('Esegui ora'),disabled:ruleBusy||!r.active,onClick:()=>setRunTarget({id:r.id,name:r.name})}]:[]),{label:tr('Elimina'),danger:true,disabled:ruleBusy,onClick:()=>void remove(`/workflow/mailboxes/${box}/rules/${r.id}`)}]}/></td></tr>)}</tbody></table></div><Pagination total={ruleTotal} offset={ruleOffset} pageSize={rulePageSize} onChange={setRuleOffset} onPageSizeChange={setRulePageSize}/></div>}
    {box&&!preview&&<RuleRunPanel key={box} box={box} selected={runTarget} onClose={()=>setRunTarget(null)} notify={notify}/>}
  </div>
}

type Token = { id: string; label: string; scopes: string[]; mailbox_ids: string[]; revoked_at: string | null; expires_at: string }
export function IntegrationsPage({ boxes, notify }: ExtraProps) {
  const tr = useI18n()

  const locale = useLocale()
  const [tokens,setTokens] = useState<Token[]>([])
  const [tokenOffset,setTokenOffset] = useState(0)
  const [tokenPageSize,setTokenPageSize]=useState(20)
  const [tokenTotal,setTokenTotal] = useState(0)
  const [label,setLabel] = useState('')
  const [scope,setScope] = useState({read:true,download:false,send:false,manage:false})
  const [ids,setIds] = useState<string[]>([])
  const [secret,setSecret] = useState('')
  const load=useCallback(()=>{void get<Paginated<Token>>(`/integrations/tokens?paginated=true&offset=${tokenOffset}&limit=${tokenPageSize}`).then(data=>{setTokens(data.items);setTokenTotal(data.total)}).catch(e=>notify(errorText(e)))},[notify,tokenOffset,tokenPageSize]);useEffect(load,[load])
  const create=async(e:FormEvent)=>{e.preventDefault();try{const r=await post<Token&{token:string}>('/integrations/tokens',{label,scopes:Object.entries(scope).filter(([,v])=>v).map(([k])=>k),mailbox_ids:ids,expires_in_days:90});setSecret(r.token);setLabel('');load()}catch(e){notify(errorText(e))}}
  const revoke=async(id:string)=>{if(!window.confirm(tr('Revocare definitivamente il token?')))return;try{await api(`/integrations/tokens/${id}`,{method:'DELETE'});load()}catch(e){notify(errorText(e))}}
  return <div className="page-stack"><div className="page-heading"><UiPageTitle page="integrations"/><p>{tr("Token indipendenti dalle sessioni GUI, limitati a caselle e azioni esplicite.")}</p></div>
    <section className="surface-panel"><UiResponsiveDisclosure title={tr("Crea token")}><form className="stack-form" onSubmit={create}><h2 className="ui-desktop-only">{tr("Crea token")}</h2><label className="field"><span>{tr("Nome")}</span><input required value={label} onChange={e=>setLabel(e.target.value)}/></label>
      <p>{tr("Permessi")}</p><div className="ui-pref-checks">{(['read','download','send','manage'] as const).map(s=><label className="ui-checkline" key={s}><input type="checkbox" checked={scope[s]} onChange={e=>setScope({...scope,[s]:e.target.checked})}/>{tr({read:'Lettura',download:'Download',send:'Invio',manage:'Gestione'}[s])}</label>)}</div>
      <p>{tr("Caselle autorizzate")}</p><div className="ui-pref-checks">{boxes.map(b=><label className="ui-checkline" key={b.id}><input type="checkbox" checked={ids.includes(b.id)} onChange={e=>setIds(old=>e.target.checked?[...old,b.id]:old.filter(x=>x!==b.id))}/>{b.name}</label>)}</div>
      <button type="submit" className="btn btn-primary" disabled={ids.length===0||!Object.values(scope).some(Boolean)}><KeyRound size={16}/> {tr("Genera token")}</button>
      {secret && <div className="note-warning"><strong>{tr("Visualizzato una sola volta.")}</strong><textarea readOnly value={secret} rows={3} onFocus={e=>e.currentTarget.select()} /></div>}
    </form></UiResponsiveDisclosure></section>
    <div className="surface-panel table-panel"><div className="table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr("Nome")}</th><th role="columnheader" scope="col">{tr("Scopes")}</th><th role="columnheader" scope="col">{tr("Caselle")}</th><th role="columnheader" scope="col">{tr("Scadenza")}</th><th role="columnheader" scope="col">{tr("Stato")}</th></tr></thead><tbody role="rowgroup">{tokens.map(t=><tr key={t.id} role="row"><td role="cell" data-mobile-cell="primary" data-label={tr("Nome")}>{t.label}</td><td role="cell" data-mobile-cell="field" data-label={tr("Scopes")}>{t.scopes.join(', ')}</td><td role="cell" data-mobile-cell="field" data-label={tr("Caselle")}>{t.mailbox_ids.length}</td><td role="cell" data-mobile-cell="compact" data-label={tr("Scadenza")}>{new Date(t.expires_at).toLocaleDateString(locale === 'it' ? 'it-IT' : 'en-GB')}</td><td role="cell" data-mobile-cell="compact" data-label={tr("Stato")}>{t.revoked_at?tr('Revocato'):<button className="btn btn-danger" onClick={()=>void revoke(t.id)}>{tr("Revoca")}</button>}</td></tr>)}</tbody></table></div><Pagination total={tokenTotal} offset={tokenOffset} pageSize={tokenPageSize} onChange={setTokenOffset} onPageSizeChange={setTokenPageSize}/></div>
  </div>
}

export function NotificationBell({ openMessage, navigateBoxes, navigateAdmin, preview=false }: { openMessage: (id:string)=>void; navigateBoxes:()=>void; navigateAdmin:()=>void; preview?:boolean }) {
  const tr=useI18n(),locale=useLocale()
  type Item={id:string;message_id:string|null;kind:string;title:string;created_at:string;read_at:string|null}
  const [items,setItems]=useState<Item[]>([]),[count,setCount]=useState(0),[total,setTotal]=useState(0),[offset,setOffset]=useState(0),[open,setOpen]=useState(false),[busy,setBusy]=useState(false),[failed,setFailed]=useState(false)
  const seq=useRef(0),pageSize=25
  const reload=useCallback(async()=>{const n=++seq.current;try{const r=await get<{items:Item[];unread:number;total:number}>(`/notifications?offset=${offset}&limit=${pageSize}`);if(n!==seq.current)return;setCount(r.unread);setTotal(r.total);setFailed(false);setItems(r.items);if(offset>0&&offset>=r.total)setOffset(Math.max(0,Math.floor((r.total-1)/pageSize)*pageSize))}catch{if(n===seq.current)setFailed(true)}},[offset])
  useEffect(()=>{void reload();const timer=window.setInterval(()=>void reload(),60000);return()=>{seq.current++;window.clearInterval(timer)}},[reload])
  const change=async(path:string,method:'POST'|'DELETE')=>{if(busy)return;setBusy(true);seq.current++;try{await api(path,{method});await reload()}catch{setFailed(true)}finally{setBusy(false)}}
  const choose=async(item:Item)=>{try{if(!preview){await post(`/notifications/${item.id}/read`);void reload()}}catch{/* navigation still revalidates ACL */}setOpen(false);if(item.kind==='backup_failure'||item.kind==='audit_integrity_alert'||item.kind.startsWith('disk_'))navigateAdmin();else if(item.message_id)openMessage(item.message_id);else navigateBoxes()}
  return <div className="notification-shell"><button className="icon-button notification-trigger" title={tr('Notifiche')} aria-label={`${tr('Notifiche')}: ${count} ${tr('da leggere')}`} aria-expanded={open} onClick={()=>{setOpen(!open);void reload()}}><Bell size={20} aria-hidden="true"/>{count>0&&<span className="notification-counter">{count>99?'99+':count}</span>}</button>{open&&<div className="notification-popover"><div className="panel-head"><h3>{tr('Notifiche')}</h3><div className="ui-notification-toolbar">{!preview&&count>0&&<button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void change('/notifications/read-all','POST')}>{tr('Segna tutte come lette')}</button>}{!preview&&total>0&&<button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={()=>void change('/notifications','DELETE')}>{tr('Elimina tutte')}</button>}<button type="button" className="icon-button" aria-label={tr('Chiudi')} onClick={()=>setOpen(false)}><X size={16}/></button></div></div>{failed&&<p role="alert">{tr('Operazione notifiche non riuscita')}</p>}{!items.length?(failed?null:<p>{tr('Nessuna notifica')}</p>):<div className="ui-notification-list">{items.map(n=><div className={`ui-notification-row ${n.read_at?'':'unread'}`} key={n.id}><button type="button" className="notification-item" onClick={()=>void choose(n)}><strong>{n.kind.startsWith('disk_')?`${tr(n.title.split(' — ')[0])} — ${(n.title.split(' — ')[1]||'').split(',').filter(Boolean).map(r=>tr(storageRole(r))).join(', ')}`:tr(n.title)}</strong><small>{new Date(n.created_at).toLocaleString(locale==='it'?'it-IT':'en-GB')} · {tr(n.kind==='backup_failure'?'Backup':n.kind.startsWith('disk_')?'Spazio disco host':n.kind==='sync_error'?'Sincronizzazione':'Messaggio')}</small></button>{!preview&&<button type="button" className="icon-button" aria-label={tr('Elimina notifica')} title={tr('Elimina notifica')} disabled={busy} onClick={()=>void change(`/notifications/${n.id}`,'DELETE')}><X size={16}/></button>}</div>)}</div>}{total>pageSize&&<Pagination total={total} offset={offset} pageSize={pageSize} onChange={setOffset}/>}</div>}</div>
}
