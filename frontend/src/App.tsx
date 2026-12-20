import { InternalDiscussion } from './components/InternalDiscussion'
import {CompactHealth} from './components/CompactHealth'
import {UsageStatistics} from './components/UsageStatistics'
import {PasswordPolicyAdmin} from './components/PasswordPolicyAdmin'
import {AccountRecovery,ForcedPasswordChange} from './components/AccountRecovery'
import {InstallationOnboarding,PrivateMailboxPreferences} from './components/InstallationMode'
import { reloadSessionContext, SESSION_CONTEXT_REVISION } from './lib/api'
import { ImpersonationBanner } from './components/Impersonation'
import type { ImpersonationPreview } from './lib/types'
import { BodyComposer } from './components/BodyComposer'
import { MailHtmlView } from './components/MailHtmlView'
import { BackupAdmin } from './components/BackupAdmin'
import { UiSearchInput, UiInfoDialog } from './components/UiPrimitives'
import { SidebarSearch, revealSearchTarget, type SearchDestination } from './components/SidebarSearch'
import { LogPolicyAdmin } from './components/LogPolicyAdmin'
import { OperationsAdmin } from './components/OperationsAdmin'
import { BrowserPushAdmin, BrowserPushPreferences, BrowserPushReminder } from './components/BrowserPush'
import { UiPanel, UiDisclosure, UiFilterDialog, UiField, UiPageTitle, UiActionBar, UiActionMenu, useDialogFocus } from './components/UiPrimitives'
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type MouseEvent as ReactMouseEvent, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { Activity, AlertCircle, Archive, ArrowRight, AtSign, BookOpen, Check, CheckCheck, ChevronRight, CircleHelp, Clock3, Download, FileText, Inbox, LayoutDashboard, LockKeyhole, LogOut, Mail, MailCheck, MailPlus, Menu, Plus, RefreshCcw, Reply, ReplyAll, Forward, Search, Send, Settings2, ShieldCheck, ShieldAlert, MessageSquare, MoreHorizontal, Tags, KeyRound, UsersRound, Undo2, Palette, X } from 'lucide-react'
import { Brand, AppFooter } from './components/Brand'
import { BrandCustomization } from './components/BrandCustomization'
import { LabelBadge } from './components/LabelBadge'
import { MailboxPermissions } from './components/MailboxPermissions'
import { MailboxFolderPanel } from './components/MailboxFolderPanel'
import { MailboxArchivePanel } from './components/MailboxArchivePanel'
import { ProviderRetentionPanel } from './components/ProviderRetentionPanel'
import { ImapFolderDiscovery, type FolderMap } from './components/ImapFolderDiscovery'
import { PlatformExtrasAdmin, AndroidGatewayAdmin } from './components/PlatformExtrasAdmin'
import { ClientIPAdmin } from './components/ClientIPAdmin'
import { SystemMailAdmin } from './components/SystemMailAdmin'
import { BulkCampaignSettings } from './components/BulkCampaignSettings'
import { AuditWorkspace, auditEventLabel, type AuditContext } from './components/AuditWorkspace'
import { IdentityAdmin } from './components/IdentityAdmin'
import { useThemeSettings, useCardMotif } from './lib/theme'
import { UsersAdminPage } from './components/UsersAdminPage'
import { useContactNames, useContactLookup } from './lib/contactNames'
import {ContactQuickAdd, ContactDetails} from './components/ContactQuickAdd'
import { BulkCampaignsPage } from './components/BulkCampaignsPage'
import { StrongAuthAdmin } from './components/StrongAuthAdmin'
import { MailboxQuotaDashboard } from './components/MailboxQuotaDashboard'
import { NotificationPreferences } from './components/NotificationPreferences'
import { MessageAssignments } from './components/MessageAssignments'
import { displaySender, displaySubject, contactSender, contactRecipients, senderEmail } from './lib/display'
import { api, download, downloadPost, get, patch, post, put } from './lib/api'
import { t, useI18n, LocaleProvider, translateText, useLocale, type Locale } from './lib/i18n'
import { ContactsPage, DraftsPage, WorkflowPage, IntegrationsPage, NotificationBell, type ComposeSeed, type DraftRecord } from './components/Extras'
import { Pagination } from './components/Pagination'
import { RecipientChips } from './components/RecipientChips'
import { replyAllCc } from './lib/replyAll'
import { PersonalSignatures,SignatureDefaults,type Signature } from './components/Signatures'
import { CompositionAdmin, MandatorySignatures } from './components/CompositionAdmin'
import { AssignmentSummary } from './components/AssignmentSummary'
import { usesOperatorWorkflow } from './lib/personalWorkflow'
import { SecurityFactors, LoginSecondFactor } from './components/SecurityFactors'
import { SecurityPage, SessionPolicyAdmin } from './components/SessionSecurity'
import { pageTitle, type Page } from './lib/pageNames'
import type { Mailbox, Message, Paginated, User } from './lib/types'

type MailboxSummary = { total_unassigned?:number; items:{mailbox_id:string;unmanaged:number;managed?:number;total?:number;unassigned?:number|null;error:boolean;offline:boolean;online?:boolean;last_error:string|null}[];total_unmanaged:number;error_count:number;offline_count:number }
const fmt = (value: string | null | undefined, locale: Locale = 'it') => value
  ? new Intl.DateTimeFormat(locale === 'it' ? 'it-IT' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
  : '—'
const initials = (value: string) => value.split(/[ ._-]/).filter(Boolean).map(v => v[0]).join('').slice(0, 2).toUpperCase()
const qs = (values: Record<string, string | number | null | undefined>) => '?' + new URLSearchParams(
  Object.entries(values).filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => [k, String(v)]))

function ErrorBanner({ message, onClose }: { message: string; onClose: () => void }) {
  const tr = useI18n()

  return <div className="toast" role="alert"><CircleHelp size={19} /><span>{tr(message)}</span><button className="icon-button" onClick={onClose} aria-label={tr("Chiudi")}><X size={16} /></button></div>
}
function Button({ children, onClick, icon, variant = 'primary', type = 'button', disabled = false }: {
  children: ReactNode; onClick?: () => void; icon?: ReactNode; variant?: 'primary' | 'ghost' | 'secondary' | 'danger' | 'success';
  type?: 'button' | 'submit'; disabled?: boolean
}) { return <button type={type} disabled={disabled} onClick={onClick} className={`btn btn-${variant}`}>{icon}{children}</button>
}
function Empty({ title, hint, icon }: { title: string; hint: string; icon?: ReactNode }) { return <div className="empty"><div className="empty-icon">{icon || <Inbox size={24} />}</div><strong>{title}</strong><p>{hint}</p></div>
}
function FormField({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) { return <UiField title={label} hint={hint}>{children}</UiField>
}
function StateTag({ value }: { value: string | null }) {
  const tr = useI18n()
  const code = value || 'unmanaged'
  const labels: Record<string, string> = {
    unmanaged: 'Da gestire', managed: 'Gestita', spam: 'Spam', submitted: 'Inviata (SMTP)',
    sending: 'Invio in corso', partial: 'Invio parziale', error: 'Errore SMTP',
    unknown: 'Esito incerto', imported: 'Importata da IMAP', delivery_error: 'Errore recapito',
    accepted: 'Accettata', delivered: 'Consegnata'
  }
  return <span className={`tag tag-${code}`}>{tr(labels[code] || code)}</span>
}

function TransportTag({item}:{item:Message}) {
  const tr=useI18n()
  if(item.direction!=='inbound'||item.is_receipt)return null
  const pec = item.transport_state === 'verified' || item.transport_state === 'recognized_unverified'
  if (!pec && item.transport_state !== 'ordinary') {
    return <span className="tag">{tr(item.transport_state === 'anomalous' ? 'Trasporto anomalo' : 'Trasporto non classificato')}</span>
  }
  const label = pec ? tr('Posta elettronica certificata') : tr('Posta ordinaria')
  return <span className="tag ui-message-status" data-pec={pec || undefined} title={label} aria-label={label} role="img">
    {pec ? <ShieldCheck size={16} aria-hidden="true"/> : <ShieldAlert size={16} aria-hidden="true"/>}
  </span>
}

function ReplyLock({item}:{item:Message}) {
  const tr=useI18n()
  if(!item.reply_lock)return null
  const text=`${item.reply_lock.name} ${tr('sta già rispondendo a questa PEC')}`
  return <span className="error-text" tabIndex={0} title={text} aria-label={text}><LockKeyhole size={16}/></span>
}
function canClaim(item:Message,box?:Mailbox){return !!box?.permissions.claim&&item.direction==='inbound'&&!item.is_receipt&&item.workflow_state==='unmanaged'&&!item.reply_lock&&!item.assigned_users?.length&&!item.assigned_groups?.length&&!item.assigned_to_user_id}
function messageComposeSeed(item:Message, forward:boolean, tr:(value:string)=>string, locale:Locale, mailboxEmail:string, all=false):ComposeSeed {
  const source=displaySender(item.original_sender || item.sender)
  const bracket=source.match(/<([^<>]+)>/)
  const replyAddress=bracket?bracket[1]:source.trim()
  const cc=all&&!forward?replyAllCc(item,mailboxEmail,replyAddress):''
  return {mailbox_id:item.mailbox_id,to:forward?'':replyAddress,cc,
    subject:`${forward?'I:':'Re:'} ${item.original_subject||item.subject}`,
    body:`${forward?tr('\n\n--- Messaggio inoltrato ---'):tr('\n\n--- Messaggio originale ---')}\n${tr('Da')}: ${source}\n${tr('Data')}: ${fmt(item.received_at,locale)}\n\n${item.body_text||''}`,
    reply_message_id:forward?undefined:item.id,reply_mode:forward?undefined:all?'reply_all':'reply',in_reply_to:forward?undefined:item.rfc_message_id||item.internet_message_id||undefined,forward_message_id:forward?item.id:undefined}
}

function Login({ onLogged, notify, onLocale }: { onLogged: (user: User) => void; notify: (message: string) => void; onLocale: (locale: Locale) => void }) {
  const tr = useI18n()
  const locale = useLocale()

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [rememberEnabled,setRememberEnabled]=useState(false)
  const [rememberMe,setRememberMe]=useState(false)
  useEffect(()=>{let active=true;void get<{remember_enabled:boolean;remember_default:boolean}>('/auth/login-options').then(data=>{if(active){setRememberEnabled(data.remember_enabled);setRememberMe(data.remember_enabled&&data.remember_default)}}).catch(()=>{});return()=>{active=false}},[])
  const [pending, setPending] = useState(false)
  const [mfa, setMfa] = useState<{challenge_token:string; methods:string[]} | null>(null)
  const [recover,setRecover]=useState(false)
  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setPending(true)
    try {
      const data = await post<{ user?: User; mfa_required?: boolean; challenge_token?: string; methods?:string[] }>('/auth/login', { username, password, remember_me:rememberEnabled&&rememberMe })
      if (data.mfa_required && data.challenge_token) setMfa({challenge_token:data.challenge_token,methods:data.methods||[]})
      else if(data.user) onLogged(data.user)
    } catch (e) { notify(e instanceof Error ? e.message : 'Accesso non riuscito') }
    finally { setPending(false) }
  }
  return <div className="login-screen">
    <div className="login-decoration login-decoration-one" /><div className="login-decoration login-decoration-two" />
    <div className="login-top"><Brand /><div className="login-language"><select aria-label={tr("Lingua interfaccia")} value={locale} onChange={e=>onLocale(e.target.value as Locale)}><option value="it">Italiano</option><option value="en">English</option></select><span className="version-chip">{tr('v1.2.0')}</span></div></div>
    <div className="login-layout">
      <section className="login-box"><div className="login-box-heading"><div className="login-avatar"><LockKeyhole size={23} /></div><h2>{tr("Accedi a XtraPEC")}</h2><p>{tr("Inserisci le tue credenziali per continuare.")}</p></div>
        {recover?<AccountRecovery kind="password" username={username} notify={notify} onBack={()=>{setRecover(false);setPassword('')}}/>:mfa ? <LoginSecondFactor challenge={mfa.challenge_token} methods={mfa.methods} onLogged={onLogged} notify={notify} onBack={()=>{setMfa(null);setPassword('')}} /> :
        <form onSubmit={submit}><FormField label={tr("Username o email")}><input autoComplete="username" required value={username} onChange={e => setUsername(e.target.value)} placeholder={tr("nome@dominio.it")} /></FormField>
          <FormField label={tr("Password")}><input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} placeholder="••••••••••••" /></FormField>
          {rememberEnabled&&<label className="ui-checkline"><input type="checkbox" checked={rememberMe} onChange={e=>setRememberMe(e.target.checked)}/>{tr('Ricordami per 30 giorni')}</label>}
          <Button type="submit" disabled={pending} icon={<ArrowRight size={18} />}>{tr(pending ? 'Accesso in corso...' : 'Accedi alla piattaforma')}</Button><button type="button" className="text-action" disabled={pending} onClick={()=>{setPassword('');setRecover(true)}}>{tr('Password dimenticata?')}</button></form>}
      </section>
    </div><AppFooter/>
  </div>
}

function Dashboard({ boxes, messages, summary, totals, navigate, openMessage, privateMode=false }: { privateMode?:boolean; boxes: Mailbox[]; messages: Message[];
 summary: MailboxSummary; totals:{incoming:number; managed:number}; openMessage:(id:string)=>void; navigate: (p: Page, options?:{state?:string;mailboxId?:string}) => void }) {
  const tr = useI18n()
  const contactNames=useContactNames(messages.flatMap(m=>[m.sender,...m.recipients,...m.cc,...m.bcc]))

  const incoming = messages.filter(m => m.direction === 'inbound')
  const controlled = boxes.filter(m => m.mode === 'controlled')
  return <div className="page-stack">
    <div className="welcome"><div><UiPageTitle page="dashboard"/><p>{tr('Caselle, messaggi e attività da gestire.')}</p></div><div className="welcome-icon"><MailCheck size={43} /></div></div>
    <div className="kpi-grid">
      <button type="button" className="kpi kpi-link" onClick={() => navigate('mailboxes')}><span className="kpi-symbol blue"><Mail size={22} /></span><span className="kpi-caption">{tr('Caselle')}</span><strong>{boxes.length}</strong><span className="kpi-sub">{tr('Apri caselle PEC')}</span></button>
      <button type="button" className="kpi kpi-link" onClick={() => navigate('inbox',{state:''})}><span className="kpi-symbol turquoise"><Inbox size={22} /></span><span className="kpi-caption">{tr('Messaggi in arrivo')}</span><strong>{totals.incoming}</strong><span className="kpi-sub">{tr('Apri posta in arrivo')}</span></button>
      {!privateMode&&boxes.some(b=>b.permissions.manage)&&<button type="button" className="kpi kpi-link" onClick={()=>navigate('inbox',{state:'unassigned'})}><span className="kpi-symbol amber"><UsersRound size={22}/></span><span className="kpi-caption">{tr('Da assegnare')}</span><strong>{summary.total_unassigned??0}</strong><span className="kpi-sub">{tr('Apri le PEC da assegnare')}</span></button>}
      <button type="button" className="kpi kpi-link" onClick={() => navigate('inbox',{state:'unmanaged'})}><span className="kpi-symbol amber"><Clock3 size={22}/></span><span className="kpi-caption">{tr('Da gestire')}</span><strong>{summary.total_unmanaged}</strong><span className="kpi-sub">{tr('Apri i messaggi da gestire')}</span></button>
      <button type="button" className="kpi kpi-link" onClick={() => navigate('inbox',{state:'managed'})}><span className="kpi-symbol violet"><CheckCheck size={22}/></span><span className="kpi-caption">{tr('Gestite')}</span><strong>{totals.managed}</strong><span className="kpi-sub">{tr('Apri le PEC gestite')}</span></button>
      {summary.offline_count>0&&<button type="button" className="kpi kpi-link" onClick={()=>navigate('mailboxes')}><span className="kpi-symbol ui-kpi-danger"><AlertCircle size={22}/></span><span className="kpi-caption">{tr('Caselle offline')}</span><strong className="error-text">{summary.offline_count}</strong><span className="kpi-sub">{tr('Almeno 3 tentativi consecutivi falliti')}</span></button>}
    </div>
    <UsageStatistics/>
    <div className="dashboard-columns"><div className="surface-panel">
      <div className="panel-head"><div><h2>{tr("Ultimi messaggi")}</h2><p>{tr("La corrispondenza più recente")}</p></div><button className="text-action" onClick={() => navigate('inbox')}>{tr("Apri posta ")}<ArrowRight size={16} /></button></div>
      {incoming.length === 0 ? <Empty title={tr("Nessun messaggio ancora")} hint={tr("Aggiungi una casella PEC per iniziare a sincronizzare i messaggi.")} /> :
        <div className="recent-list">{incoming.slice(0, 6).map(m => <button type="button" key={m.id} className="recent-item ui-recent-button" onClick={()=>openMessage(m.id)}><div className="recent-icon"><Mail size={18} /></div><div className="recent-content"><strong>{displaySubject(m.subject) || tr('(senza oggetto)')}</strong><small>{contactSender(m.sender,contactNames)}</small></div><div className="recent-date">{fmt(m.received_at)}</div></button>)}</div>}
      </div>
      <div className="surface-panel"><div className="panel-head"><div><h2>{tr("Stato caselle")}</h2><p>{tr("Sincronizzazione e operatività")}</p></div></div>
        {boxes.length === 0 ? <Empty title={tr("Nessuna casella configurata")} hint={tr("Un amministratore può aggiungere la prima casella PEC.")} /> :
          <div className="box-status-list">{boxes.slice(0, 7).map(b => <div key={b.id} className="box-status"><span className="box-dot" /><div><strong>{b.name}</strong><small>{b.email_address}</small></div><span className={`sync-indicator ${!b.active||summary.items.find(x=>x.mailbox_id===b.id)?.error ? 'warning' : ''}`}>{tr(summary.items.some(x=>x.mailbox_id===b.id&&x.offline)?'Offline':summary.items.find(x=>x.mailbox_id===b.id)?.error?'Errore':b.active?'Attiva':'Disattiva')}</span></div>)}</div>}
        <div className="panel-foot">{!privateMode&&<div><ShieldCheck size={18} /><span>{controlled.length} {tr("caselle a gestione controllata")}</span></div>}<button className="text-action" onClick={() => navigate('mailboxes')}>{tr("Dettagli ")}<ArrowRight size={15} /></button></div>
      </div></div>
  </div>
}

type MessageExtraFilters = {label_id:string;label_state:string;sender:string;recipient:string;subject:string;source:string;search_mode:string}
const EMPTY_MESSAGE_FILTERS:MessageExtraFilters = {label_id:'',label_state:'',sender:'',recipient:'',subject:'',source:'',search_mode:''}

function MessageList({ direction, boxes, messages, total, busy, selectedBox, setSelectedBox, search, setSearch,
  state, setState, offset, setOffset, pageSize, setPageSize, open, refresh, compose, showReceipts, setShowReceipts, currentUser,
  fromDate, setFromDate, toDate, setToDate, extraFilters, setExtraFilters, startCompose, notify, openAudit, previewMode=false }: {
  openAudit:(context:AuditContext)=>void; previewMode?:boolean; direction: 'inbound' | 'outbound'; boxes: Mailbox[]; messages: Message[]; total: number; busy: boolean; currentUser: User;
  selectedBox: string; setSelectedBox: (v: string) => void; search: string; setSearch: (v: string) => void;
  state: string; setState: (v: string) => void; offset: number; setOffset: (v: number) => void; pageSize:number; setPageSize:(n:number)=>void;
  open: (m: Message, section?: 'history'|'conversation'|'assignments') => void; refresh: () => void; compose: () => void;
  showReceipts: boolean; setShowReceipts: (v: boolean) => void;
  fromDate: string; setFromDate: (v: string) => void; toDate: string; setToDate: (v: string) => void;
  extraFilters:MessageExtraFilters; setExtraFilters:(v:MessageExtraFilters)=>void; startCompose: (seed: ComposeSeed) => void; notify: (value:string)=>void;
}) {
  const tr = useI18n()
  const locale = useLocale()
  const {names:contactNames,ready:contactsReady} = useContactLookup(messages.flatMap(m=>[m.sender,...m.recipients,...m.cc,...m.bcc]))
  const [contactEmails,setContactEmails]=useState<string[]>([])
  const [contactDetails,setContactDetails]=useState<string[]>([])
  const savedContacts=(m:Message)=>contactsReady&&!m.is_receipt?[...new Set((m.direction==='inbound'?[m.sender]:[...m.recipients,...m.cc,...m.bcc]).map(senderEmail).filter(Boolean))].filter(email=>Boolean(contactNames[email])):[]
  const unknownContacts=(m:Message)=>contactsReady&&!m.is_receipt?[...new Set((m.direction==='inbound'?[m.sender]:[...m.recipients,...m.cc,...m.bcc]).map(senderEmail).filter(Boolean))].filter(email=>!contactNames[email]&&!boxes.some(b=>b.email_address.toLowerCase()===email)):[]
  const [draftExtra,setDraftExtra]=useState<MessageExtraFilters>(extraFilters)
  const [labelChoices,setLabelChoices]=useState<{id:string;name:string;mailboxes:string[]}[]>([])
  const inbox = direction === 'inbound'
  const operatorWorkflow = usesOperatorWorkflow(currentUser.installation_mode)
  useEffect(()=>{setDraftExtra({...extraFilters})},[extraFilters])
  useEffect(()=>{
    let mounted=true
    const scope=selectedBox?boxes.filter(b=>b.id===selectedBox):boxes.filter(b=>b.permissions.read)
    if(scope.length>50){setLabelChoices([]);return}
    void Promise.allSettled(scope.map(b=>get<{id:string;name:string}[]>(`/workflow/mailboxes/${b.id}/labels`)))
      .then(rows=>{
        if(!mounted)return
        const found=new Map<string,{id:string;name:string;mailboxes:string[]}>()
        rows.forEach((row,index)=>{if(row.status==='fulfilled')row.value.forEach(label=>{
          const prior=found.get(label.id)
          if(prior)prior.mailboxes.push(scope[index].name)
          else found.set(label.id,{...label,mailboxes:[scope[index].name]})
        })})
        setLabelChoices([...found.values()].sort((a,b)=>a.name.localeCompare(b.name)))
      })
    return()=>{mounted=false}
  },[boxes,selectedBox])

  type EditAction = 'managed' | 'unmanaged' | 'spam' | 'add_label' | 'remove_label'
  type DeferredAction = { ids:string[]; action:'managed' | 'add_label' | 'remove_label' }
  const [selectedIds,setSelectedIds]=useState<string[]>([])
  const [rowMenu,setRowMenu]=useState<{id:string;x:number;y:number}|null>(null)
  const [bulkMenuOpen,setBulkMenuOpen]=useState(false)
  const [bulkMenuPosition,setBulkMenuPosition]=useState({x:12,y:12})
  const [actionDialog,setActionDialog]=useState<DeferredAction|null>(null)
  const [focusedAction,setFocusedAction]=useState<{item:Message;section:FocusedMessageAction}|null>(null)
  const focusAction=(item:Message,section:FocusedMessageAction)=>{setRowMenu(null);setFocusedAction({item,section})}
  const [actionNote,setActionNote]=useState('')
  const [actionLabel,setActionLabel]=useState('')
  const [availableLabels,setAvailableLabels]=useState<{id:string;name:string}[]>([])
  const [actionBusy,setActionBusy]=useState(false)
  const actionDialogRef=useDialogFocus<HTMLFormElement>(Boolean(actionDialog),()=>setActionDialog(null),actionBusy)
  // Avoid simultaneous submissions, even when a user double-clicks before React rerenders.
  useEffect(()=>{
    if(!rowMenu&&!bulkMenuOpen)return
    const trigger=document.activeElement instanceof HTMLElement?document.activeElement:null
    const menu=document.querySelector<HTMLElement>('.message-menu[role="menu"]')
    const enabled=()=>Array.from(menu?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)')||[])
    enabled()[0]?.focus()
    const close=()=>{setRowMenu(null);setBulkMenuOpen(false)}
    const key=(e:KeyboardEvent)=>{
      if(e.key==='Escape'){e.preventDefault();close();trigger?.focus()}
      if(['ArrowDown','ArrowUp','Home','End'].includes(e.key)&&menu?.contains(document.activeElement)){
        const items=enabled();if(!items.length)return
        const i=items.indexOf(document.activeElement as HTMLButtonElement)
        const next=e.key==='Home'?0:e.key==='End'?items.length-1:(i+(e.key==='ArrowDown'?1:-1)+items.length)%items.length
        e.preventDefault();items[next]?.focus()
      }
    }
    const scroll=(e:Event)=>{if(!(e.target instanceof Node)||!menu?.contains(e.target))close()}
    document.addEventListener('keydown',key);window.addEventListener('resize',close);window.addEventListener('scroll',scroll,true)
    return()=>{document.removeEventListener('keydown',key);window.removeEventListener('resize',close);window.removeEventListener('scroll',scroll,true)}
  },[rowMenu,bulkMenuOpen])
  const actionLock=useRef(false)
  useEffect(()=>{setSelectedIds([]);setRowMenu(null);setBulkMenuOpen(false);setActionDialog(null);setFocusedAction(null)},
    [direction,selectedBox,search,state,fromDate,toDate,showReceipts,offset,pageSize,extraFilters])
  const editable=(m:Message)=>currentUser.role!=='readonly'&&!m.is_receipt&&Boolean(boxes.find(b=>b.id===m.mailbox_id)?.permissions.workflow)
  const downloadable=(m:Message)=>Boolean(boxes.find(b=>b.id===m.mailbox_id)?.permissions.download)
  const selectedRows=useMemo(()=>messages.filter(m=>selectedIds.includes(m.id)),[messages,selectedIds])
  const selectedRow=messages.find(m=>m.id===rowMenu?.id)
  const editableSelection=selectedRows.length>0&&selectedRows.every(editable)
  const stateSelection=editableSelection&&selectedRows.every(m=>m.direction==='inbound')
  const openRowActions=(e:ReactMouseEvent<HTMLButtonElement>,m:Message)=>{
    e.stopPropagation();setBulkMenuOpen(false)
    const rect=e.currentTarget.getBoundingClientRect()
    setRowMenu(v=>v?.id===m.id?null:{id:m.id,x:Math.max(12,Math.min(rect.right-290,window.innerWidth-310)),y:Math.max(12,Math.min(rect.bottom+5,window.innerHeight-405))})
  }
  const runAction=async(ids:string[],action:EditAction,note='',labelId='')=>{
    if(actionLock.current||ids.length<1)return
    actionLock.current=true;setActionBusy(true)
    try{
      await post('/messages/batch/actions',{message_ids:ids,action,confirmed:action==='managed'&&operatorWorkflow,
        note:action==='managed'&&operatorWorkflow?note.trim():null,
        label_id:action==='add_label'||action==='remove_label'?labelId:null})
      setActionDialog(null);setSelectedIds([]);refresh()
    }catch(e){window.alert(e instanceof Error?e.message:tr('Operazione non riuscita'))}
    finally{actionLock.current=false;setActionBusy(false)}
  }
  const requestAction=(ids:string[],action:EditAction)=>{
    setRowMenu(null);setBulkMenuOpen(false)
    if(actionLock.current)return
    if((action==='managed'&&operatorWorkflow)||action==='add_label'||action==='remove_label'){
      setActionNote('');setActionLabel('');setAvailableLabels([]);setActionDialog({ids:[...ids],action})
    }else{
      // Unmanaged/spam are one-click operations: no transfer to a second form.
      void runAction(ids,action)
    }
  }
  useEffect(()=>{
    if(!actionDialog||actionDialog.action==='managed')return
    let active=true
    const mailboxIds=[...new Set(messages.filter(m=>actionDialog.ids.includes(m.id)).map(m=>m.mailbox_id))]
    if(!mailboxIds.length){setAvailableLabels([]);return}
    void Promise.all(mailboxIds.map(id=>get<{id:string;name:string}[]>(`/workflow/mailboxes/${id}/labels`)))
      .then(lists=>{
        if(active)setAvailableLabels(lists[0]?.filter(label=>lists.every(items=>items.some(x=>x.id===label.id)))||[])
      }).catch(()=>{if(active)setAvailableLabels([])})
    return()=>{active=false}
  },[actionDialog,messages])
  const submitAction=(event:FormEvent)=>{
    event.preventDefault()
    if(!actionDialog||actionBusy)return
    if(actionDialog.action==='managed'&&!actionNote.trim())return
    if(actionDialog.action!=='managed'&&!availableLabels.some(l=>l.id===actionLabel))return
    void runAction(actionDialog.ids,actionDialog.action,actionNote,actionLabel)
  }
  const downloadMessages=async(ids:string[])=>{
    if(actionLock.current||ids.length<1)return
    setRowMenu(null);setBulkMenuOpen(false)
    actionLock.current=true;setActionBusy(true)
    try{
      if(ids.length===1)await download(`/messages/${ids[0]}/eml`,`${ids[0]}.eml`)
      else await downloadPost('/messages/export/eml.zip',{message_ids:ids},'XtraPEC-PEC-selezionate.zip')
    }catch(e){window.alert(e instanceof Error?e.message:tr('Download non riuscito'))}
    finally{actionLock.current=false;setActionBusy(false)}
  }
  const replyFromRow=async(m:Message,forward:boolean,all=false)=>{
    setRowMenu(null)
    try{
      const detail=await get<Message>(`/messages/${m.id}`)
      startCompose(messageComposeSeed(detail,forward,tr,locale,boxes.find(b=>b.id===m.mailbox_id)?.email_address||'',all))
    }catch(e){window.alert(e instanceof Error?e.message:tr('Operazione non riuscita'))}
  }
  // Selections include read-only and technical PEC for EML export; mutations are restricted.
  const selectable=messages
  const update = (set: (v: string) => void, value: string) => { set(value); setOffset(0) }
  const options = inbox ? [
    ['', 'Tutti gli stati'], ...(operatorWorkflow&&boxes.some(b=>b.mode==='controlled'&&b.permissions.manage)?[['unassigned','Da assegnare']]:[]), ['unmanaged','Da gestire'], ['managed','Gestite'], ['spam','Spam']
  ] : [
    ['', 'Tutti gli stati di consegna'], ['sending','Invio in corso'], ['submitted','Inviata (SMTP)'],
    ['accepted','Accettata'], ['delivered','Consegnata'], ['delivery_error','Errore recapito'],
    ['unknown','Esito incerto'], ['error','Errore SMTP'], ['partial','Invio parziale']
  ]
  return <div className="page-stack"><div className="page-heading">
      <UiPageTitle page={inbox?'inbox':'outbox'}/>
      <p>{tr(inbox ? 'Consulta, gestisci e assegna le comunicazioni ricevute.' : 'Visualizza gli invii SMTP e il loro stato tecnico.')}</p>
    </div>
    <div className="surface-panel table-panel"><div className="toolbar ui-message-toolbar">


    <UiFilterDialog className="ui-message-filter-shell" title={`${tr('Filtri')} · ${[search,selectedBox,state,fromDate,toDate,extraFilters.label_id,extraFilters.label_state,extraFilters.sender,extraFilters.recipient,extraFilters.subject,extraFilters.source,showReceipts?'1':''].filter(Boolean).length}`}>    <div className="message-filters ui-standard-filters"><UiField title={tr('Cerca messaggi')}> <UiSearchInput aria-label={tr('Cerca messaggi')} placeholder={tr('Cerca in oggetto, mittente, destinatari e testo...')}
        value={search} onChange={e=>update(setSearch,e.target.value)}/></UiField>
      <div className="ui-filter-selects">      <label className="field"><span>{tr('Filtra casella')}</span><select value={selectedBox} onChange={e=>update(setSelectedBox,e.target.value)} aria-label={tr('Filtra casella')}>
        <option value="">{tr('Tutte le caselle')}</option>{boxes.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}
      </select></label>
      <label className="field"><span>{tr(inbox?'Stato messaggio':'Filtro stato spedizione')}</span><select value={state} onChange={e=>update(setState,e.target.value)} aria-label={tr(inbox ? 'Stato messaggio' : 'Filtro stato spedizione')}>
        {options.map(([code,label])=><option value={code} key={code}>{tr(label)}</option>)}
      </select></label>
</div>
      <div className="message-filters-dates"><label>{tr('Data dal')}<input type="date" value={fromDate} onChange={e=>update(setFromDate,e.target.value)}/></label>
        <label>{tr('Data al')}<input type="date" min={fromDate||undefined} value={toDate} onChange={e=>update(setToDate,e.target.value)}/></label></div>
      <label className="select-inline">{tr('Etichetta')}
        <select aria-label={tr('Filtra per etichetta')} value={extraFilters.label_id}
          onChange={e=>{setExtraFilters({...extraFilters,label_id:e.target.value,label_state:''});setOffset(0)}}>
          <option value="">{tr('Tutte le etichette')}</option>
          {labelChoices.map(label=><option key={label.id} value={label.id}>
            {label.name}{!selectedBox&&label.mailboxes.length===1?` · ${label.mailboxes[0]}`:''}
          </option>)}
        </select>
      </label>
      {inbox && <label className="receipt-toggle"><input type="checkbox" checked={showReceipts} onChange={e=>{setShowReceipts(e.target.checked);setOffset(0)}}/>
        {tr('Mostra le ricevute tecniche in Posta in arrivo')}</label>}
    </div>
    <UiDisclosure className="ui-message-advanced" title={tr('Filtri avanzati')}>
      <div className="ui-form-grid"><UiField title={tr('Modalità ricerca')}><select value={draftExtra.search_mode} onChange={e=>setDraftExtra(v=>({...v,search_mode:e.target.value}))}><option value="">{tr('Contiene testo')}</option><option value="fulltext">{tr('Ricerca per parole')}</option></select></UiField>
        <label className="field"><span>{tr('Mittente')}</span><input value={draftExtra.sender} maxLength={150}
          onChange={e=>setDraftExtra(v=>({...v,sender:e.target.value}))}/></label>
        <label className="field"><span>{tr('Destinatario')}</span><input value={draftExtra.recipient} maxLength={150}
          onChange={e=>setDraftExtra(v=>({...v,recipient:e.target.value}))}/></label>
        <label className="field"><span>{tr('Oggetto')}</span><input value={draftExtra.subject} maxLength={150}
          onChange={e=>setDraftExtra(v=>({...v,subject:e.target.value}))}/></label>
        <label className="field"><span>{tr('Etichette presenti')}</span>
          <select value={draftExtra.label_state} onChange={e=>setDraftExtra(v=>({...v,label_state:e.target.value,label_id:e.target.value==='without'?'':v.label_id}))}>
            <option value="">{tr('Indifferente')}</option>
            <option value="with">{tr('Con etichette')}</option>
            <option value="without">{tr('Senza etichette')}</option>
          </select></label>
        {!inbox&&<label className="field"><span>{tr('Origine invio')}</span>
          <select value={draftExtra.source} onChange={e=>setDraftExtra(v=>({...v,source:e.target.value}))}>
            <option value="">{tr('Tutte le origini')}</option>
            <option value="xtrapec">{tr('Inviate da XtraPEC')}</option>
            <option value="provider">{tr('Importate dal provider')}</option>
          </select></label>}
      </div>
      <div className="ui-row-actions">
        <button type="button" className="btn btn-quiet" onClick={()=>{
          setDraftExtra({...EMPTY_MESSAGE_FILTERS});setExtraFilters({...EMPTY_MESSAGE_FILTERS});setOffset(0)
        }}>{tr('Reimposta filtri avanzati')}</button>
        <button type="button" className="btn btn-primary" onClick={()=>{
          setExtraFilters({...draftExtra,label_id:draftExtra.label_state==='without'?'':extraFilters.label_id});setOffset(0)
        }}>{tr('Applica filtri')}</button>
      </div>
    </UiDisclosure>
    </UiFilterDialog>
      <button className="icon-button soft" onClick={refresh} title={tr('Aggiorna')} aria-label={tr('Aggiorna')}><RefreshCcw size={18} className={busy?'spinning':''}/></button>
      <div className="ui-toolbar-spacer" aria-hidden="true"/>
      {boxes.some(b=>b.active&&b.permissions.send&&(!selectedBox||b.id===selectedBox))&&<Button icon={<Plus size={17}/>} onClick={compose}>{tr('Nuova PEC')}</Button>}
    </div>
    {selectedIds.length>0&&<div className="bulk-bar ui-toolbar" role="region" aria-label={tr('Operazioni sulla selezione')}>
      <strong>{selectedIds.length} {tr(selectedIds.length===1?'PEC selezionata':'PEC selezionate')}</strong>
      <button type="button" className="btn btn-quiet btn-sm" disabled={actionBusy}
        onClick={()=>{setSelectedIds([]);setBulkMenuOpen(false)}}>{tr('Annulla selezione')}</button>
      <div className="bulk-actions-anchor">
        <button type="button" className="btn btn-primary btn-sm" aria-haspopup="menu" aria-expanded={bulkMenuOpen}
          disabled={actionBusy} onClick={e=>{const r=e.currentTarget.getBoundingClientRect();setBulkMenuPosition({x:Math.max(12,Math.min(r.right-290,window.innerWidth-310)),y:Math.max(12,Math.min(r.bottom+5,window.innerHeight-350))});setRowMenu(null);setBulkMenuOpen(v=>!v)}}>
          <MoreHorizontal size={17}/>{tr(selectedIds.length>1?'Azioni massive':'Azioni PEC')}
        </button>
        {bulkMenuOpen&&createPortal(<><div className="message-menu-overlay" onClick={()=>setBulkMenuOpen(false)}/><div role="menu" className="message-menu" style={{left:bulkMenuPosition.x,top:bulkMenuPosition.y,maxHeight:Math.max(48,window.innerHeight-bulkMenuPosition.y-12)}} aria-label={tr('Azioni sulla selezione')}>
          {stateSelection&&<>
            <button type="button" role="menuitem" onClick={()=>requestAction(selectedIds,'managed')}><CheckCheck size={16}/>{tr(selectedIds.length===1?'Segna gestita':'Segna gestite')}</button>
            <button type="button" role="menuitem" onClick={()=>requestAction(selectedIds,'unmanaged')}><CheckCheck size={16}/>{tr(selectedIds.length===1?'Segna non gestita':'Segna non gestite')}</button>
            <button type="button" role="menuitem" onClick={()=>requestAction(selectedIds,'spam')}><Archive size={16}/>{tr('Segna spam')}</button>
          </>}
          {editableSelection&&<>
            <button type="button" role="menuitem" onClick={()=>requestAction(selectedIds,'add_label')}><Tags size={16}/>{tr('Aggiungi etichetta')}</button>
            <button type="button" role="menuitem" onClick={()=>requestAction(selectedIds,'remove_label')}><Tags size={16}/>{tr('Rimuovi etichetta')}</button>
          </>}
          <button type="button" role="menuitem" disabled={selectedIds.length>50||!selectedRows.every(downloadable)}
            onClick={()=>void downloadMessages([...selectedIds])}><Download size={16}/>{tr(selectedIds.length===1?'Scarica EML':'Scarica EML selezionati (ZIP)')}</button>
          {selectedIds.length>50&&<small className="bulk-menu-hint">{tr('Seleziona massimo 50 PEC per esportare gli EML.')}</small>}
        </div></>,document.body)}
      </div>
    </div>}
    {messages.length === 0 ? <Empty title={tr(busy ? 'Caricamento messaggi...' : 'Nessun messaggio trovato')}
      hint={tr('Modifica i filtri oppure verifica la sincronizzazione delle caselle.')}/> :
      <div className="table-wrap"><table className="messages-table ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row">
        {<th role="columnheader" scope="col" data-select-all="true"><input type="checkbox" aria-label={tr('Seleziona tutte le PEC della pagina')} checked={selectable.length>0&&selectable.every(m=>selectedIds.includes(m.id))} onKeyDown={e=>e.stopPropagation()} onChange={e=>setSelectedIds(ids=>e.target.checked?[...new Set([...ids,...selectable.map(m=>m.id)])]:ids.filter(id=>!selectable.some(m=>m.id===id)))}/><span className="ui-mobile-only">{tr('Seleziona pagina')}</span></th>}<th role="columnheader" scope="col">{tr('Mittente / destinatario')}</th><th role="columnheader" scope="col">{tr('Oggetto')}</th><th role="columnheader" scope="col">{tr('Data')}</th><th role="columnheader" scope="col">{tr('Stato')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th>
      </tr></thead><tbody role="rowgroup">{messages.map(m=><tr key={m.id} onClick={()=>open(m)} tabIndex={0}
        onKeyDown={e=>{if(e.key==='Enter'&&e.target===e.currentTarget)open(m)}} role="row">
        {<td role="cell" data-mobile-cell="select"><input type="checkbox" aria-label={tr('Seleziona PEC')} checked={selectedIds.includes(m.id)} onClick={e=>e.stopPropagation()} onKeyDown={e=>e.stopPropagation()} onChange={e=>setSelectedIds(ids=>e.target.checked?[...ids,m.id]:ids.filter(id=>id!==m.id))}/></td>}
        <td role="cell" data-mobile-cell="primary" data-label={tr('Mittente / destinatario')}><div className="sender-cell"><span className="sender-avatar">{initials(m.direction==='inbound'?contactSender(m.sender,contactNames):(contactSender(m.recipients[0],contactNames)||'PEC'))}</span>
          <div className="sender-text"><strong>{m.direction==='inbound'?contactSender(m.sender,contactNames):contactRecipients(m.recipients,contactNames)}</strong>
            <small>{boxes.find(b=>b.id===m.mailbox_id)?.name}{m.direction==='outbound'&&` · ${tr('Inviata da')}: ${m.sent_by_name||tr('Operatore non disponibile (storico provider)')}`}</small></div></div></td>
        <td role="cell" data-mobile-cell="subject" data-label={tr('Oggetto')}><div className="subject-cell"><strong>{displaySubject(m.subject)||tr('(senza oggetto)')}</strong><small>{m.preview||tr('Messaggio PEC')}</small>{Boolean(m.labels?.length)&&<div className="message-labels">{m.labels?.map(label=><LabelBadge key={label.id} label={label}/>)}</div>}</div></td>
        <td className="date-cell" role="cell" data-mobile-cell="compact" data-label={tr('Data')}>{fmt(m.received_at,locale)}</td>
        <td role="cell" data-mobile-cell="compact" data-label={tr('Stato')}>{m.is_receipt ? <span className="tag">{tr('Ricevuta tecnica')}</span> : <div className="ui-state-stack"><span className="ui-inline-status"><StateTag value={m.direction==='inbound'?m.workflow_state:m.delivery_status}/>{m.direction==='inbound'&&m.replied_at&&<span className="tag tag-managed">{tr('Risposta')}</span>}<ReplyLock item={m}/><TransportTag item={m}/></span>{!previewMode&&!!m.unread_comments&&<button type="button" className="btn btn-secondary btn-sm"
          aria-label={`${tr('Commenti non letti')} (${m.unread_comments})`} onKeyDown={e=>e.stopPropagation()}
          onClick={e=>{e.stopPropagation();focusAction(m,'discussion')}}><MessageSquare size={16} aria-hidden="true"/>{m.unread_comments}</button>}{currentUser.installation_mode!=='private'&&(inbox||boxes.find(b=>b.id===m.mailbox_id)?.mode==='controlled')&&<AssignmentSummary item={m}/>}</div>}</td><td className="message-action-cell" role="cell" data-mobile-cell="action" data-label={tr('Azioni')}><button type="button" className="btn btn-secondary btn-sm message-action-trigger" aria-label={`${tr('Azioni PEC')}: ${displaySubject(m.subject)}`} aria-haspopup="menu" aria-expanded={rowMenu?.id===m.id} onClick={e=>openRowActions(e,m)} onKeyDown={e=>e.stopPropagation()}><MoreHorizontal size={18}/><span>{tr('Azioni')}</span></button></td>
      </tr>)}</tbody></table></div>}
      <Pagination total={total} offset={offset} pageSize={pageSize} onChange={setOffset} onPageSizeChange={setPageSize} />
    </div>
    {rowMenu&&selectedRow&&createPortal(<>
      <div className="message-menu-overlay" onClick={()=>setRowMenu(null)}/>
      <div className="message-menu" style={{left:rowMenu.x,top:rowMenu.y,maxHeight:Math.max(48,window.innerHeight-rowMenu.y-12)}} role="menu" aria-label={tr('Azioni PEC')}>
        {editable(selectedRow)&&inbox&&selectedRow.workflow_state!=='managed'&&<button type="button" role="menuitem" onClick={()=>requestAction([selectedRow.id],'managed')}><CheckCheck size={16}/>{tr('Segna gestita')}</button>}
        {editable(selectedRow)&&inbox&&selectedRow.workflow_state!=='unmanaged'&&<button type="button" role="menuitem" onClick={()=>requestAction([selectedRow.id],'unmanaged')}><CheckCheck size={16}/>{tr('Segna non gestita')}</button>}
        {editable(selectedRow)&&inbox&&selectedRow.workflow_state!=='spam'&&<button type="button" role="menuitem" onClick={()=>requestAction([selectedRow.id],'spam')}><Archive size={16}/>{tr('Segna spam')}</button>}
        {currentUser.installation_mode!=='private'&&(inbox||boxes.find(b=>b.id===selectedRow.mailbox_id)?.mode==='controlled')&&!selectedRow.is_receipt&&boxes.find(b=>b.id===selectedRow.mailbox_id)?.permissions.manage&&<button type="button" role="menuitem" onClick={()=>focusAction(selectedRow,'assignments')}><UsersRound size={16}/>{tr('Assegna')}</button>}
        {operatorWorkflow&&!previewMode&&selectedRow.can_reject_assignment&&<button type="button" role="menuitem" onClick={()=>focusAction(selectedRow,'reject')}><Undo2 size={16}/>{tr('Rifiuta assegnazione')}</button>}
        {editable(selectedRow)&&<>
          <button type="button" role="menuitem" onClick={()=>requestAction([selectedRow.id],'add_label')}><Tags size={16}/>{tr('Aggiungi etichetta')}</button>
          <button type="button" role="menuitem" onClick={()=>requestAction([selectedRow.id],'remove_label')}><Tags size={16}/>{tr('Rimuovi etichetta')}</button>
        </>}
        {!previewMode&&currentUser.installation_mode==='enterprise'&&inbox&&!selectedRow.is_receipt&&<button type="button" role="menuitem" onClick={()=>focusAction(selectedRow,'discussion')}><MessageSquare size={16}/>{tr('Aggiungi commento')}</button>}
        {!previewMode&&!selectedRow.is_receipt&&boxes.some(b=>b.id===selectedRow.mailbox_id&&(inbox?b.permissions.reply:b.permissions.send))&&<><button type="button" role="menuitem" disabled={!!selectedRow.reply_lock} onClick={()=>void replyFromRow(selectedRow,false)}><Reply size={16}/>{tr('Rispondi')}</button><button type="button" role="menuitem" disabled={!!selectedRow.reply_lock} onClick={()=>void replyFromRow(selectedRow,false,true)}><ReplyAll size={16}/>{tr('Rispondi a tutti')}</button></>}
        {boxes.find(b=>b.id===selectedRow.mailbox_id)?.permissions.send&&<button type="button" role="menuitem" onClick={()=>void replyFromRow(selectedRow,true)}><Forward size={16}/>{tr('Inoltra')}</button>}
        {operatorWorkflow&&canClaim(selectedRow,boxes.find(b=>b.id===selectedRow.mailbox_id))&&<button type="button" role="menuitem" onClick={()=>{setRowMenu(null);void post(`/messages/${selectedRow.id}/claim`).then(refresh).catch(e=>window.alert(tr(String(e.message||e))))}}>{tr('Prendi in carico')}</button>}
        {currentUser.role==='admin'&&selectedRow.reply_lock&&<button type="button" role="menuitem" onClick={()=>{setRowMenu(null);if(window.confirm(tr('Verificare che non ci siano invii SMTP in corso. Sbloccare la PEC?')))void post(`/messages/${selectedRow.id}/reply-lease/force-release`).then(refresh).catch(e=>window.alert(tr(String(e.message||e))))}}>{tr('Sblocca PEC')}</button>}
        {savedContacts(selectedRow).length>0&&<button type="button" role="menuitem" onClick={()=>{setContactDetails(savedContacts(selectedRow));setRowMenu(null)}}><UsersRound size={16}/>{tr('Mostra contatto')}</button>}
        {unknownContacts(selectedRow).length>0&&<button type="button" role="menuitem" onClick={()=>{setContactEmails(unknownContacts(selectedRow));setRowMenu(null)}}><Plus size={16}/>{tr('Aggiungi contatto')}</button>}
        {downloadable(selectedRow)&&<button type="button" role="menuitem" onClick={()=>void downloadMessages([selectedRow.id])}><Download size={16}/>{tr('Scarica EML')}</button>}
        {!previewMode&&(currentUser.role==='admin'||boxes.some(b=>b.id===selectedRow.mailbox_id&&(b.mode==='shared'?b.permissions.read||b.permissions.manage:currentUser.role!=='readonly'&&b.permissions.manage)))&&<button type="button" role="menuitem" onClick={()=>{setRowMenu(null);openAudit({message_id:selectedRow.id})}}><Activity size={16}/>{tr('Audit PEC')}</button>}
        <button type="button" role="menuitem" onClick={()=>focusAction(selectedRow,'history')}><Activity size={16}/>{tr('Storico azioni')}</button>
        <button type="button" role="menuitem" onClick={()=>focusAction(selectedRow,'conversation')}><Search size={16}/>{tr('Cerca nella conversazione')}</button>
      </div>
    </>,document.body)}
    {contactDetails.length>0&&<ContactDetails emails={contactDetails} onClose={()=>setContactDetails([])}/>}
    {contactEmails.length>0&&<ContactQuickAdd emails={contactEmails} onClose={()=>setContactEmails([])} notify={notify}/>}
    {focusedAction&&<MessageActionDialog onRead={refresh} key={`${focusedAction.item.id}:${focusedAction.section}`} item={focusedAction.item} section={focusedAction.section} notify={notify} onClose={()=>setFocusedAction(null)} onSaved={()=>{setFocusedAction(null);refresh()}} openRelated={m=>{setFocusedAction(null);open(m)}}/>}
    {actionDialog&&createPortal(<div className="action-modal-backdrop" onClick={()=>{if(!actionBusy)setActionDialog(null)}}>
      <form ref={actionDialogRef} tabIndex={-1} className="surface-panel action-modal" role="dialog" aria-modal="true" aria-label={tr('Conferma operazione PEC')}
        onClick={e=>e.stopPropagation()} onSubmit={submitAction}>
        <h2>{tr(actionDialog.action==='managed'?'Segna gestita':actionDialog.action==='add_label'?'Aggiungi etichetta':'Rimuovi etichetta')}</h2>
        <p>{actionDialog.ids.length} {tr(actionDialog.ids.length===1?'PEC selezionata':'PEC selezionate')}</p>
        {actionDialog.action==='managed'?<label className="field"><span>{tr('Nota operatore obbligatoria')}</span>
          <textarea rows={3} required maxLength={2000} data-ui-autofocus value={actionNote} onChange={e=>setActionNote(e.target.value)}/></label>:
          <label className="field"><span>{tr('Etichetta')}</span><select value={actionLabel} required onChange={e=>setActionLabel(e.target.value)} data-ui-autofocus>
            <option value="">{tr('Seleziona etichetta')}</option>{availableLabels.map(label=><option key={label.id} value={label.id}>{label.name}</option>)}
          </select></label>}
        {actionDialog.action!=='managed'&&availableLabels.length===0&&<small>{tr('Nessuna etichetta comune alle caselle selezionate.')}</small>}
        <div className="action-modal-footer"><button type="button" className="btn btn-secondary" disabled={actionBusy} onClick={()=>setActionDialog(null)}>{tr('Annulla')}</button>
          <button type="submit" className="btn btn-primary" disabled={actionBusy||(actionDialog.action==='managed'?!actionNote.trim():!availableLabels.some(l=>l.id===actionLabel))}>{tr('Applica azione')}</button>
        </div>
      </form>
    </div>,document.body)}
    </div>
}

type FocusedMessageAction = 'assignments'|'history'|'conversation'|'reject'|'discussion'
type MessageHistoryData = {total:number;items:{id:string;at:string;action:string;actor_username:string|null;details:Record<string,unknown>}[]}
type MessageConversationData = Paginated<Message> & {truncated?:boolean;method?:'rfc'|'subject_fallback'}
function MessageHistory({history}:{history:MessageHistoryData|null}){
  const tr=useI18n(),locale=useLocale()
  return <div className="history-list">{!history?<span>{tr('Caricamento storico...')}</span>:history.items.length===0?<p>{tr('Nessuna azione registrata')}</p>:history.items.map(e=><div className="history-event" key={e.id}><strong>{auditEventLabel(e.action,tr)}</strong><span>{e.actor_username||tr('Sistema')} · {fmt(e.at,locale)}</span>
          {e.action==='message.state_changed'&&<div className="history-transition"><span className="from-state">{tr('Da')}: {tr(({unmanaged:'Da gestire',managed:'Gestita',spam:'Spam'} as Record<string,string>)[String(e.details?.from)]||String(e.details?.from||'—'))}</span><ArrowRight size={15}/><span className="to-state">{tr('A')}: {tr(({unmanaged:'Da gestire',managed:'Gestita',spam:'Spam'} as Record<string,string>)[String(e.details?.to)]||String(e.details?.to||'—'))}</span></div>}
          {typeof e.details?.note==='string' && Boolean(e.details.note) && <p>{e.details.note}</p>}</div>)}</div>
}
function MessageConversation({conversation,openRelated}:{conversation:MessageConversationData|null;openRelated:(message:Message)=>void}){
  const tr=useI18n(),locale=useLocale()
  return <div className="conversation-list">{conversation?.method&&<p className="tiny-text">{tr(conversation.method==='rfc'?'Conversazione RFC':'Ricerca per oggetto (storico non indicizzato)')}</p>}{!conversation?<p className="tiny-text">{tr('Ricerca della conversazione...')}</p>:conversation.items.length===0?<p>{tr('Nessun messaggio correlato')}</p>:conversation.items.map(msg=><button key={msg.id} className="conversation-item" type="button" onClick={()=>openRelated(msg)}>
          <span><strong>{displaySubject(msg.subject) || tr('(senza oggetto)')}</strong><small>{tr(msg.direction==='outbound'?'Inviata':'Ricevuta')} · {displaySender(msg.sender)} · {fmt(msg.received_at,locale)}</small></span><ChevronRight size={17}/>
        </button>)}{conversation?.truncated && <span className="tiny-text">{tr('Risultati parziali: restringi la ricerca')}</span>}</div>
}
function RejectAssignmentDialog({item,onClose,onSaved,notify}:{item:Message;onClose:()=>void;onSaved:()=>void;notify:(s:string)=>void}){
  const tr=useI18n(),[reason,setReason]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const submit=async()=>{if(busy||!reason.trim())return;setBusy(true);setError('');try{await post(`/messages/${item.id}/reject-assignment`,{reason:reason.trim()});notify(tr('Assegnazione rifiutata'));onSaved()}catch(e){setError(tr(e instanceof Error?e.message:String(e)))}finally{setBusy(false)}}
  return <UiInfoDialog title={tr('Rifiuta assegnazione')} onClose={()=>{if(!busy)onClose()}}>
    <strong>{displaySubject(item.subject)||tr('(senza oggetto)')}</strong><p>{tr('La PEC torna da assegnare. Se assegnata a un gruppo, il rifiuto riguarda l’intero gruppo. Il manager vedrà la motivazione. Le risposte già inviate restano inalterate.')}</p>
    <UiField title={tr('Motivazione del rifiuto')}><textarea required maxLength={1000} rows={4} value={reason} disabled={busy} onChange={e=>setReason(e.target.value)}/></UiField>
    {error&&<p role="alert">{error}</p>}<UiActionBar><button type="button" className="btn btn-danger" disabled={busy||!reason.trim()} onClick={()=>void submit()}>{tr('Conferma rifiuto')}</button></UiActionBar>
  </UiInfoDialog>
}
function MessageActionDialog({item,section,notify,onClose,onSaved,openRelated,onRead}:{onRead:()=>void;item:Message;section:FocusedMessageAction;notify:(value:string)=>void;onClose:()=>void;onSaved:()=>void;openRelated:(message:Message)=>void}){
  const tr=useI18n()
  const [history,setHistory]=useState<MessageHistoryData|null>(null)
  const [conversation,setConversation]=useState<MessageConversationData|null>(null)
  const [error,setError]=useState('')
  useEffect(()=>{
    let active=true
    const failed=(e:unknown)=>{if(active)setError(e instanceof Error?e.message:String(e))}
    if(section==='history')void get<MessageHistoryData>(`/messages/${item.id}/history?limit=250`).then(v=>{if(active)setHistory(v)}).catch(failed)
    if(section==='conversation')void get<MessageConversationData>(`/messages/${item.id}/conversation?limit=150`).then(v=>{if(active)setConversation(v)}).catch(failed)
    return()=>{active=false}
  },[item.id,section])
  if(section==='discussion')return <UiInfoDialog title={tr('Discussione interna')} onClose={onClose}>
    <strong>{displaySubject(item.subject)||tr('(senza oggetto)')}</strong>
    <InternalDiscussion messageId={item.id} standalone onRead={onRead}/>
  </UiInfoDialog>
  if(section==='reject')return <RejectAssignmentDialog item={item} notify={notify} onClose={onClose} onSaved={onSaved}/>
  return <UiInfoDialog title={tr(section==='assignments'?'Assegna':section==='history'?'Storico azioni':'Cerca nella conversazione')} onClose={onClose}>
    <strong>{displaySubject(item.subject)||tr('(senza oggetto)')}</strong>
    {error?<p role="alert">{tr(error)}</p>:section==='assignments'?<MessageAssignments messageId={item.id} mailboxId={item.mailbox_id} notify={notify} onSaved={onSaved}/>:section==='history'?<MessageHistory history={history}/>:<MessageConversation conversation={conversation} openRelated={openRelated}/>}
  </UiInfoDialog>
}

function ContactAddresses({values,names}:{values:string[];names:Record<string,string>}){
  return <div className="message-contact-addresses">{values.length?values.map((value,i)=>{const address=senderEmail(value);return <div key={`${i}:${value}`}><strong>{contactSender(value,names)}</strong>{address&&names[address]&&<small>{address}</small>}</div>}):<strong>—</strong>}</div>
}

const antivirusStates: Record<string,string> = {
  pending:'Scansione in attesa', detected:'Minaccia rilevata', error:'Scansione non disponibile',
  limited:'Limite di scansione raggiunto', encrypted:'Contenuto cifrato', unsupported:'Contenuto non supportato',
}
function MessageDrawer({ id, boxes, onClose, notify, refresh, currentUser, onCompose, initialSection, openRelated, preview, onStopPreview,openAudit }: { openAudit:(context:AuditContext)=>void;id: string; boxes: Mailbox[];
  onClose: () => void; notify: (v: string) => void; refresh: () => void; currentUser: User; onCompose: (s: ComposeSeed) => void; initialSection?: 'history'|'conversation'|'assignments'|null; openRelated: (id: string) => void; preview?:ImpersonationPreview|null; onStopPreview?:()=>void }) {
  const tr = useI18n()
  const locale = useLocale()

  const drawerRef=useDialogFocus<HTMLElement>(true,onClose)
  const [item, setItem] = useState<Message | null>(null)
  const contactNames = useContactNames([item?.original_sender || item?.sender,...(item?.original_recipients||[]),...(item?.recipients||[]),...(item?.original_cc||[]),...(item?.cc||[]),...(item?.bcc||[])])
  const [labelOptions, setLabelOptions] = useState<{id:string;name:string;color:string}[]>([])
  const [attachedLabels, setAttachedLabels] = useState<{id:string;name:string;color:string}[]>([])
  const [rejectOpen,setRejectOpen]=useState(false)
  const operatorWorkflow = usesOperatorWorkflow(currentUser.installation_mode)
  const [manageNote, setManageNote] = useState('')
  const [manageOpen, setManageOpen] = useState(false)
  const [labelsOpen,setLabelsOpen]=useState(false)
  const [assignmentsOpen,setAssignmentsOpen]=useState(operatorWorkflow&&initialSection==='assignments')
  useEffect(()=>{if(assignmentsOpen&&item)requestAnimationFrame(()=>document.getElementById('message-assignments')?.scrollIntoView({block:'start'}))},[assignmentsOpen,item?.id])
  const [historyOpen, setHistoryOpen] = useState(initialSection === 'history')
  const [messageView,setMessageView] = useState<'html'|'text'>('html')
  const [conversationOpen,setConversationOpen] = useState(initialSection === 'conversation')
  const [conversation,setConversation] = useState<(Paginated<Message> & {truncated?:boolean;method?:'rfc'|'subject_fallback'}) | null>(null)
  const [history, setHistory] = useState<{total:number;items:{id:string;at:string;action:string;actor_username:string|null;details:Record<string,unknown>}[]} | null>(null)
  const [showReceiptDetails, setShowReceiptDetails] = useState(false)
  const [recipientStatuses,setRecipientStatuses]=useState<{recipient:string;status:string}[]>([])
  const [historicalResults,setHistoricalResults]=useState<Record<string,{historical:string;evidence_time:string|null}>>({})
  const [signatureResults,setSignatureResults]=useState<Record<string,string>>({})
  const [trustResults,setTrustResults]=useState<Record<string,string>>({})
  const [quarantineText,setQuarantineText]=useState<{id:string;text:string}|null>(null)
  const [checkingSignature,setCheckingSignature]=useState<string|null>(null)
  const [receipts, setReceipts] = useState<{id:string;receipt_type:string;recipient:string|null;signature_verified:boolean}[]>([])
  const load = useCallback(async () => {
    try { setItem(await get<Message>(`/messages/${id}`)) }
    catch (e) { notify(e instanceof Error ? e.message : 'Impossibile leggere il messaggio') }
  }, [id, notify])
  useEffect(() => { setShowReceiptDetails(false); void load() }, [load])
  useEffect(()=>{let live=true;const timer=window.setInterval(()=>{if(document.visibilityState==='visible')void get<{reply_lock:Message['reply_lock']}>(`/messages/${id}/reply-lease`).then(result=>{if(live)setItem(old=>old?.id===id?{...old,reply_lock:result.reply_lock}:old)}).catch(()=>{})},5000);return()=>{live=false;window.clearInterval(timer)}},[id])
  const box = boxes.find(b => b.id === item?.mailbox_id)
  const canWrite = Boolean(box?.permissions.workflow) && currentUser.role !== 'readonly'
  const canDownload=Boolean(box?.permissions.download)
  useEffect(() => {
    if (!item?.id) return
    void get<typeof attachedLabels>(`/workflow/messages/${item.id}/labels`).then(setAttachedLabels).catch(()=>setAttachedLabels([]))
    if (item.direction === 'outbound') {
      void get<typeof receipts>(`/messages/${item.id}/receipts`).then(setReceipts).catch(()=>setReceipts([]))
      void get<typeof recipientStatuses>(`/messages/${item.id}/recipient-statuses`).then(setRecipientStatuses).catch(()=>setRecipientStatuses([]))
    }
  }, [item?.id, item?.direction])
  useEffect(() => {
    if (!box?.id) return
    void get<typeof labelOptions>(`/workflow/mailboxes/${box.id}/labels`).then(setLabelOptions).catch(()=>setLabelOptions([]))
  }, [box?.id])
  const setLabel = async (labelId: string, attach: boolean) => {
    if (!item || !canWrite) return
    try {
      if (attach) await put(`/workflow/messages/${item.id}/labels/${labelId}`, {})
      else await api(`/workflow/messages/${item.id}/labels/${labelId}`, {method:'DELETE'})
      setAttachedLabels(await get<typeof attachedLabels>(`/workflow/messages/${item.id}/labels`))
      notify('Etichette aggiornate')
    } catch (e) { notify(e instanceof Error ? e.message : 'Operazione fallita') }
  }
  const composeReply = (forward = false,all=false) => {
    if(item)onCompose(messageComposeSeed(item,forward,tr,locale,box?.email_address||'',all))
  }

  const loadConversation = async () => {
    try { setConversation(await get<Paginated<Message> & {truncated?:boolean;method?:'rfc'|'subject_fallback'}>(`/messages/${id}/conversation?limit=150`)) }
    catch(e) { notify(e instanceof Error ? e.message : tr('Conversazione non disponibile')) }
  }
  useEffect(() => { setConversation(null);setMessageView('html');setHistory(null);setQuarantineText(null)
    setHistoryOpen(initialSection==='history');setConversationOpen(initialSection==='conversation')
    if(initialSection==='conversation') void get<Paginated<Message> & {truncated?:boolean;method?:'rfc'|'subject_fallback'}>(`/messages/${id}/conversation?limit=150`).then(setConversation).catch(e=>notify(String(e)))
    if(initialSection==='history') void get<NonNullable<typeof history>>(`/messages/${id}/history?limit=250`).then(setHistory).catch(e=>notify(String(e)))
  },[id,initialSection])
  const loadHistory = async () => {
    if (!item) return
    try { setHistory(await get<NonNullable<typeof history>>(`/messages/${item.id}/history?limit=250`)) }
    catch(e) { notify(e instanceof Error ? e.message : tr('Storico non disponibile')) }
  }
  const mutate = async (path: string, data: unknown) => {
    try { await patch(path, data); await load(); refresh(); notify('Modifica salvata') }
    catch (e) { notify(e instanceof Error ? e.message : 'Operazione non riuscita') }
  }
  const checkSignature=async(receiptId:string)=>{setCheckingSignature(receiptId);try{const result=await post<{integrity:string;trust:string;historical:string;evidence_time:string|null}>(`/messages/${id}/receipts/${receiptId}/verify`);setSignatureResults(v=>({...v,[receiptId]:result.integrity}));setTrustResults(v=>({...v,[receiptId]:result.trust}));setHistoricalResults(v=>({...v,[receiptId]:result}))}catch(e){notify(e instanceof Error?e.message:tr('Verifica non disponibile'))}finally{setCheckingSignature(null)}}
  const doDownload = async (path: string, file: string) => { try { await download(path, file) } catch (e) { notify(e instanceof Error ? e.message : 'Download non riuscito') } }
  return <div className="drawer-backdrop" onClick={onClose}><section ref={drawerRef} tabIndex={-1} className="drawer ui-drawer-wide" onClick={e => e.stopPropagation()} role="dialog" aria-modal="true" aria-label={tr("Dettaglio messaggio")}>
    {preview&&onStopPreview&&<ImpersonationBanner preview={preview} onStop={onStopPreview}/>}<div className="drawer-top"><div><h2>{tr("Dettaglio messaggio")}</h2></div><button onClick={onClose} className="icon-button" aria-label={tr("Chiudi dettaglio")}><X size={22} /></button></div>
    {!item ? <Empty title={tr("Caricamento messaggio")} hint={tr("Recupero dettagli e allegati...")} /> : <>
      {rejectOpen&&<RejectAssignmentDialog item={item} notify={notify} onClose={()=>setRejectOpen(false)} onSaved={()=>{refresh();onClose()}}/>}
      <div className="drawer-actionbar">{item.is_receipt ? <span className="tag">{tr('Ricevuta tecnica')}</span> : <span className="ui-inline-status"><StateTag value={item.direction === 'inbound' ? item.workflow_state : item.delivery_status}/>{item.direction==='inbound'&&item.replied_at&&<span className="tag tag-managed">{tr('Risposta')}</span>}<ReplyLock item={item}/><TransportTag item={item}/></span>}
      {item.source_kind==='pst'&&<p className="muted">{tr('Archivio PST: EML ricostruito, non prova originale PEC.')}</p>}
      <div className="action-group">{!preview&&!item.is_receipt&&(item.direction==='inbound'?box?.permissions.reply:box?.permissions.send)&&<><button type="button" className="btn btn-secondary" disabled={!!item.reply_lock} onClick={()=>composeReply(false)}><Reply size={16}/>{tr('Rispondi')}</button><button type="button" className="btn btn-secondary" disabled={!!item.reply_lock} onClick={()=>composeReply(false,true)}><ReplyAll size={16}/>{tr('Rispondi a tutti')}</button></>}{!preview&&box?.permissions.send&&<button type="button" className="btn btn-secondary" onClick={()=>composeReply(true)}><Forward size={16}/>{tr('Inoltra')}</button>}{canDownload&&<button className="btn btn-secondary" onClick={()=>void doDownload(`/messages/${item.id}/eml`,`${item.id}.eml`)}><Download size={16}/>{tr('EML originale')}</button>}
      <UiActionMenu label={tr('Azioni')} items={[
        ...(currentUser.installation_mode!=='private'&&(item.direction==='inbound'||box?.mode==='controlled')&&!item.is_receipt&&box?.permissions.manage?[{label:tr('Assegna'),onClick:()=>{setManageOpen(false);setLabelsOpen(false);setAssignmentsOpen(true)}}]:[]),
        ...(operatorWorkflow&&!preview&&item.can_reject_assignment?[{label:tr('Rifiuta assegnazione'),danger:true,onClick:()=>setRejectOpen(true)}]:[]),
        ...(operatorWorkflow&&canClaim(item,box)?[{label:tr('Prendi in carico'),onClick:()=>void post(`/messages/${id}/claim`).then(()=>{void load();refresh()}).catch(e=>notify(e.message))}]:[]),
        ...(!preview&&currentUser.role==='admin'&&item.direction==='inbound'&&!item.is_receipt&&item.transport_state==='ordinary'?[...[true,false].map(blocked=>({label:tr(blocked?'Blocca mittente (istanza)':'Rimuovi blocco mittente (istanza)'),onClick:()=>{if(window.confirm(tr('La regola vale per tutte le caselle della piattaforma. Le autorizzazioni esplicite prevalgono. Confermi?')))void post<{decision:string}>(`/messages/${item.id}/sender-feedback`,{blocked}).then(r=>notify(tr(r.decision==='allow'?'Mittente consentito dalla lista autorizzazioni':r.decision==='block'?'Mittente bloccato':'Mittente non bloccato'))).catch(e=>notify(e.message))}}))]:[]),
        ...(currentUser.role==='admin'&&item.reply_lock?[{label:tr('Sblocca PEC'),onClick:()=>{if(window.confirm(tr('Verificare che non ci siano invii SMTP in corso. Sbloccare la PEC?')))void post(`/messages/${id}/reply-lease/force-release`).then(()=>{void load();refresh()}).catch(e=>notify(e.message))}}]:[]),
        ...(labelOptions.length&&canWrite?[{label:tr('Gestisci etichette'),onClick:()=>{setAssignmentsOpen(false);setManageOpen(false);setLabelsOpen(true);requestAnimationFrame(()=>document.getElementById('message-label-editor')?.scrollIntoView({block:'start'}))}}]:[]),
        ...(item.direction==='inbound'&&!item.is_receipt&&canWrite?[{label:tr(item.workflow_state==='managed'?'Segna non gestita':'Segna gestita'),onClick:()=>{if(item.workflow_state==='managed')void mutate(`/messages/${id}/state`,{state:'unmanaged'});else if(!operatorWorkflow)void mutate(`/messages/${id}/state`,{state:'managed'});else{setLabelsOpen(false);setAssignmentsOpen(false);setManageOpen(true);requestAnimationFrame(()=>document.getElementById('message-manage-editor')?.scrollIntoView({block:'start'}))}}},{label:tr(item.workflow_state==='spam'?'Ripristina':'Spam'),onClick:()=>void mutate(`/messages/${id}/state`,{state:item.workflow_state==='spam'?'unmanaged':'spam'})}]:[])
      ]}/></div></div>
      {currentUser.installation_mode!=='private'&&(item.direction==='inbound'||box?.mode==='controlled')&&!item.is_receipt&&<AssignmentSummary item={item}/>}
      <h2 className="message-title">{displaySubject(item.original_subject || item.subject) || tr('(senza oggetto)')}</h2>
      <div className="message-meta"><div><span>{tr("Mittente")}</span><ContactAddresses values={[item.original_sender || item.sender]} names={contactNames}/></div><div><span>{tr("Destinatari")}</span><ContactAddresses values={item.original_recipients?.length?item.original_recipients:item.recipients} names={contactNames}/></div>{(item.original_cc?.length || item.cc.length) > 0 && <div><span>{tr("CC")}</span><ContactAddresses values={item.original_cc?.length?item.original_cc:item.cc} names={contactNames}/></div>}{item.direction==='outbound'&&item.bcc.length>0&&<div><span>{tr("CCN")}</span><ContactAddresses values={item.bcc} names={contactNames}/></div>}<div><span>{tr("Data")}</span><strong>{fmt(item.received_at,locale)}</strong></div><div><span>{tr("Casella")}</span><strong>{box?.name || item.mailbox_id}</strong></div>{item.direction==='outbound'&&<div><span>{tr('Inviata da')}</span><strong>{item.sent_by_name||tr('Operatore non disponibile (storico provider)')}</strong></div>}</div>
      {item.direction === 'outbound' && <div className="attachments receipt-panel">
        <button type="button" className="receipt-summary" aria-expanded={showReceiptDetails} onClick={()=>setShowReceiptDetails(!showReceiptDetails)}>
          <span><FileText size={18}/> {tr('Ricevute di accettazione e consegna')} ({receipts.length})</span>
          <span>{tr(showReceiptDetails?'Nascondi ricevute':'Mostra ricevute')} <ChevronRight size={17} className={showReceiptDetails?'rotate-down':''}/></span>
        </button>
        {showReceiptDetails && <div className="ui-section-stack">
          <UiPanel title={tr('Esiti per destinatario')} description={tr('Esiti osservati, non prova legale della consegna.')}>
            {recipientStatuses.map(r=><div className="action-group" key={r.recipient}><span>{contactSender(r.recipient,contactNames)} · {r.recipient}</span><span className="tag">{tr(({delivered:'Consegnata',delivery_error:'Errore recapito',accepted:'Accettata',conflict:'Esiti discordanti',no_evidence:'Nessuna evidenza individuale'} as Record<string,string>)[r.status]||r.status)}</span></div>)}
          </UiPanel>
          {receipts.length===0?<p className="tiny-text">{tr('Nessuna ricevuta disponibile')}</p>:receipts.map(r=><UiPanel key={r.id} title={tr(({'avvenuta-consegna':'Consegna','accettazione':'Accettazione','non-accettazione':'Non accettazione','errore-consegna':'Errore recapito','preavviso-errore-consegna':'Preavviso errore recapito','presa-in-carico':'Presa in carico','rilevazione-virus':'Rilevazione virus'} as Record<string,string>)[r.receipt_type]||r.receipt_type)}>
            <p>{r.recipient||tr('Destinatario non indicato')}</p><p className="tiny-text">{tr(({integrity_valid:'Integrità crittografica valida; attendibilità del gestore non verificata',invalid:'Verifica crittografica fallita',unsigned:'Firma assente',unsupported:'Formato firma non supportato',too_large:'Ricevuta troppo grande per la verifica',unavailable:'Verifica non disponibile'} as Record<string,string>)[signatureResults[r.id]]||'Firma non verificata')}</p>{trustResults[r.id]&&<p className="tiny-text">{tr(({chain_crl_current_valid:'Catena e CRL valide alla data della verifica; marca temporale non verificata',not_configured:'Archivio CA/CRL PEC non configurato',not_validated:'Catena o revoca non validate',not_checked:'Catena non verificata',too_large:'Ricevuta troppo grande per la verifica',unavailable:'Verifica non disponibile'} as Record<string,string>)[trustResults[r.id]]||'Verifica non disponibile')}</p>}{historicalResults[r.id]&&<p className="tiny-text">{tr(({timestamp_chain_crl_valid:'Prova temporale esterna e catena/CRL valide al tempo attestato',timestamp_missing:'Prova temporale esterna non disponibile',not_configured:'Verifica storica non configurata',not_validated:'Prova temporale o catena storica non validate',not_checked:'Verifica storica non eseguita',unavailable:'Verifica non disponibile'} as Record<string,string>)[historicalResults[r.id].historical]||'Verifica non disponibile')} {historicalResults[r.id].evidence_time||''}</p>}
            {canDownload&&<div className="action-group"><button type="button" className="btn btn-secondary" disabled={checkingSignature!==null} onClick={()=>void checkSignature(r.id)}>{tr(checkingSignature===r.id?'Verifica in corso...':'Verifica integrità firma')}</button><button type="button" className="btn btn-secondary" onClick={()=>doDownload(`/messages/${item.id}/receipts/${r.id}/eml`,`${r.id}.eml`)}><Download size={16}/>{tr('Scarica EML')}</button></div>}
          </UiPanel>)}
        </div>}
      </div>}
      {item.is_pec_transport && <div className="original-pec-hint"><MailCheck size={17}/>
        <span>{tr('Visualizzazione del messaggio contenuto in postacert.eml.')} {tr('Busta PEC conservata in formato EML originale.')}</span></div>}
      {item.body_html ? <div className="message-view-toggle" aria-label={tr('Modalità visualizzazione del messaggio')}>
        <button type="button" className="btn btn-secondary btn-sm" aria-pressed={messageView==='html'} onClick={()=>setMessageView('html')}>{tr('Vista HTML')}</button>
        <button type="button" className="btn btn-secondary btn-sm" aria-pressed={messageView==='text'} onClick={()=>setMessageView('text')}>{tr('Solo testo')}</button>
        <small className="tiny-text">{tr('Visualizzazione protetta, contenuti remoti bloccati.')}</small>
      </div> : null}
      <div className="ui-section-stack">
      {item.antivirus_state && !['disabled','clean'].includes(item.antivirus_state) ?
        <div className="ui-section-stack">
        <div className="note-warning">
          <p role="status">{tr('Contenuto bloccato dalla scansione antivirus')} · {tr(antivirusStates[item.antivirus_state] || 'Scansione non disponibile')}</p>
          {currentUser.role==='admin'&&!preview&&<div className="action-group"><button type="button" className="btn btn-secondary btn-sm" onClick={async e=>{
            const button=e.currentTarget
            button.disabled=true
            try {
              setQuarantineText(null)
              await post('/messages/'+encodeURIComponent(item.id)+'/antivirus/rescan')
              setItem(await get<Message>('/messages/'+encodeURIComponent(item.id)))
            } catch(error) { notify(String(error)) }
            finally { button.disabled=false }
          }}>{tr('Ripeti scansione antivirus')}</button>
          {item.antivirus_state==='detected'&&<button type="button" className="btn btn-danger btn-sm" aria-expanded={quarantineText?.id===id} onClick={async e=>{
            if(quarantineText?.id===id){setQuarantineText(null);return}
            const button=e.currentTarget
            button.disabled=true
            try {
              const {text}=await post<{text:string}>(`/messages/${encodeURIComponent(id)}/antivirus/text-preview`)
              setQuarantineText({id,text})
            } catch(error) { notify(String(error)) }
            finally { button.disabled=false }
          }}>{tr(quarantineText?.id===id?'Nascondi anteprima':'Mostra comunque')}</button>}
          </div>}
          </div>
          {currentUser.role==='admin'&&!preview&&item.antivirus_state==='detected'&&quarantineText?.id===id&&
            <div className="message-text-view" role="document" aria-label={tr('Anteprima in solo testo')}>
              {quarantineText.text || tr('Nessun testo disponibile')}
            </div>}
        </div> :
      item.body_html && messageView === 'html' ?
        <MailHtmlView html={item.body_html} title={tr('Corpo HTML della PEC')}/> :
        <div className="message-text-view" role="document" aria-label={tr('Corpo del messaggio originale')}>
          {item.body_text || tr('Il messaggio non contiene testo visualizzabile. Scarica l’EML originale per esaminarlo.')}
        </div>}
      {!!item.attachments?.length && canDownload && <div className="attachments"><h3>{tr("Allegati (")}{item.attachments.length})</h3><button onClick={() => doDownload(`/messages/${item.id}/attachments.zip`,`${item.id}-allegati.zip`)}><Download size={17}/> {tr("Scarica tutti (ZIP)")}</button>{item.attachments.map(a => <button key={a.index} onClick={() => doDownload(`/messages/${item.id}/attachments/${a.index}`, a.filename)}><FileText size={18} /><span>{a.filename}</span><Download size={17} /></button>)}</div>}

      {attachedLabels.length > 0 && <div className="message-labels" aria-label={tr('Etichette applicate')}>{attachedLabels.map(label=><LabelBadge key={label.id} label={label}/>)}</div>}
      {labelsOpen&&labelOptions.length > 0 && canWrite && <div className="drawer-management" id="message-label-editor"><h3>{tr("Gestisci etichette")}</h3><button className="btn btn-secondary btn-sm" onClick={()=>setLabelsOpen(false)}>{tr("Chiudi")}</button><div className="action-group">{labelOptions.map(l=><LabelBadge key={l.id} label={l} selected={attachedLabels.some(a=>a.id===l.id)} onClick={()=>void setLabel(l.id,!attachedLabels.some(a=>a.id===l.id))}/>)}</div></div>}
      {operatorWorkflow&&manageOpen&&item.direction === 'inbound' && !item.is_receipt && <div className="drawer-management" id="message-manage-editor">        {manageOpen && canWrite && <form className="stack-form" onSubmit={e=>{e.preventDefault(); if(!manageNote.trim()) return; if(!window.confirm(tr('Confermi che la PEC è stata gestita?')))return;void mutate(`/messages/${id}/state`,{state:'managed',confirmed:true,note:manageNote.trim()});setManageNote('');setManageOpen(false)}}>
          <FormField label={tr('Nota operatore obbligatoria')}><textarea required maxLength={2000} rows={3} value={manageNote} onChange={e=>setManageNote(e.target.value)} /></FormField>
          <div className="action-group"><button className="btn btn-primary" type="submit" disabled={!manageNote.trim()}>{tr('Conferma gestione')}</button><button className="btn btn-secondary" type="button" onClick={()=>setManageOpen(false)}>{tr('Annulla')}</button></div>
        </form>}
      </div>}
      {currentUser.installation_mode!=='private' && assignmentsOpen && !item.is_receipt && box?.permissions.manage && (item.direction==='inbound'||box.mode==='controlled') &&
        <div className="ui-section-stack"><button className="btn btn-secondary btn-sm" onClick={()=>setAssignmentsOpen(false)}>{tr("Chiudi")}</button><MessageAssignments messageId={item.id} mailboxId={box.id} notify={notify} onSaved={()=>{void load();refresh()}}/></div>}
      {!preview&&(currentUser.installation_mode==='enterprise'&&item.direction==='inbound'&&!item.is_receipt||currentUser.role==='admin'&&box)&&<div className="ui-section-stack">
      {!preview&&currentUser.role==='admin'&&box&&<UiDisclosure title={tr('Conservazione PEC sul provider')}><ProviderRetentionPanel key={item.id} mailboxId={box.id} messageId={item.id} notify={notify}/></UiDisclosure>}
      {currentUser.installation_mode==='enterprise'&&item.direction==='inbound'&&!item.is_receipt&&<InternalDiscussion key={item.id} messageId={item.id} onRead={refresh}/>}
      </div>}
      </div>
      <div className="drawer-management"><div className="action-group">
        {!preview&&(currentUser.role==='admin'||boxes.some(b=>b.id===item.mailbox_id&&(b.mode==='shared'?b.permissions.read||b.permissions.manage:currentUser.role!=='readonly'&&b.permissions.manage)))&&<button className="btn btn-secondary" type="button" onClick={()=>openAudit({message_id:item.id})}>{tr('Audit PEC')}</button>}
        <button className="btn btn-secondary" type="button" onClick={()=>{setHistoryOpen(v=>!v);if(!historyOpen)void loadHistory()}}>{tr('Storico azioni')} {historyOpen?'−':'+'}</button>
        <button className="btn btn-secondary" type="button" onClick={()=>{setConversationOpen(v=>!v);if(!conversationOpen)void loadConversation()}}><Search size={16}/>{tr('Cerca nella conversazione')}</button>
        <button className="btn btn-secondary" type="button" onClick={()=>doDownload(`/audit/export.csv?message_id=${encodeURIComponent(item.id)}`,`xtrapec-audit-${item.id}.csv`)}><Download size={16}/>{tr('Esporta audit PEC')}</button>
      </div>
        {historyOpen&&<MessageHistory history={history}/>}
        {conversationOpen&&<MessageConversation conversation={conversation} openRelated={m=>openRelated(m.id)}/>}
      </div>
    </>}
  </section></div>
}

function Compose({ boxes, initialBox, onClose, notify, onSent, seed, privateMode=false }: { boxes: Mailbox[]; initialBox: string; privateMode?:boolean;
  onClose: () => void; notify: (v: string) => void; onSent: (replyId?:string|null) => void; seed?: ComposeSeed | null }) {
  const tr = useI18n()

  const sendable = boxes.filter(b => b.active&&(seed?.reply_message_id?b.id===seed.mailbox_id&&b.permissions.reply:b.permissions.send))
  const [mailbox, setMailbox] = useState(seed?.mailbox_id && sendable.some(b => b.id === seed.mailbox_id)
    ? seed.mailbox_id : sendable.some(b => b.id === initialBox) ? initialBox : sendable[0]?.id || '')
  const [to, setTo] = useState(seed?.to || '')
  const [cc, setCc] = useState(seed?.cc || '')
  const [bcc, setBcc] = useState(seed?.bcc || '')
  const [shareGroup,setShareGroup]=useState(privateMode?'':seed?.shared_group_id||'')
  const [shareGroups,setShareGroups]=useState<{id:string;name:string}[]>([])
  useEffect(()=>{let live=true;if(!privateMode&&seed?.reply_message_id)void get<{id:string;name:string}[]>(`/drafts/share-groups/${seed.reply_message_id}`).then(v=>{if(live)setShareGroups(v)}).catch(()=>{});return()=>{live=false}},[seed?.reply_message_id,privateMode])
  const [signature,setSignature]=useState(seed?.signature_id||'')
  const [signatures,setSignatures]=useState<Signature[]>([])
  const [signatureReady,setSignatureReady]=useState(false)
  const [forcedSignature,setForcedSignature]=useState('')
  useEffect(()=>{let live=true;setSignatureReady(false);setSignatures([]);setForcedSignature('');if(mailbox)void Promise.all([get<Signature[]>(`/composition/signatures/available/${mailbox}`),get<{forced_id:string|null;default_id:string|null}>(`/composition/signature-selection/${mailbox}`)]).then(([rows,policy])=>{if(live){setSignatures(rows);setForcedSignature(policy.forced_id||'');setSignature(old=>policy.forced_id||old||(!seed?.draft_id?policy.default_id||'':''));setSignatureReady(true)}}).catch(e=>{if(live){setSignatureReady(false);notify(e.message)}});return()=>{live=false}},[mailbox,seed?.draft_id,notify])
  const [subject, setSubject] = useState(seed?.subject || '')
  const [body, setBody] = useState(seed?.body || '')
  const [bodyHtml,setBodyHtml]=useState<string|null>(seed?.body_html??null)
  const [files, setFiles] = useState<File[]>([])
  const [busy, setBusy] = useState(false)
  const [leaseLost,setLeaseLost]=useState(false)
  const selected=sendable.find(b=>b.id===mailbox)
  const limited=!!seed?.reply_message_id&&!!selected?.permissions.reply_only
  const allowBcc=selected?.permissions.bcc!==false
  useEffect(()=>{if(!allowBcc)setBcc('')},[allowBcc])
  useEffect(()=>{if(limited&&seed?.reply_sender)setTo(seed.reply_sender)},[limited,seed?.reply_sender])
  useEffect(()=>{if(!seed?.reply_message_id||!seed.reply_token)return;let active=true;const path=`/messages/${seed.reply_message_id}/reply-lease`,token=seed.reply_token;const timer=window.setInterval(()=>{void put(path,{token}).catch(()=>{if(active)setLeaseLost(true)})},30000);return()=>{active=false;window.clearInterval(timer)}},[seed?.reply_message_id,seed?.reply_token])
  const close=()=>{if(!busy&&!finalizing.current)void finishClose()}
  const drawerRef=useDialogFocus<HTMLElement>(true,close,busy)
  const emails = (text: string) => text.split(/[,;\s]+/).map(s => s.trim()).filter(Boolean)
  const draftPayload = () => ({ mailbox_id: mailbox, to: emails(to), cc: emails(cc),
    bcc: allowBcc?emails(bcc):[], subject, body,body_html:bodyHtml,forward_message_id:seed?.forward_message_id||null,in_reply_to: seed?.in_reply_to || null, reply_message_id:seed?.reply_message_id||null, reply_mode:seed?.reply_mode||null, reply_token:seed?.reply_token||null,signature_id:signature||null,shared_group_id:privateMode?null:shareGroup||null })
  const [forwardOriginal,setForwardOriginal]=useState(false)
  const readAttachments = async () => {
    const selected=[...files]
    if(forwardOriginal&&seed?.forward_message_id){
      // Authenticated download rechecks message-level ACL and download rights.
      const response=await fetch(`/api/v1/messages/${encodeURIComponent(seed.forward_message_id)}/eml`,{credentials:'same-origin'})
      if(!response.ok)throw new Error(tr('Impossibile acquisire il messaggio originale'))
      const length=Number(response.headers.get('Content-Length')||0)
      if(length>20_000_000)throw new Error(tr('Messaggio originale superiore al limite allegati'))
      const blob=await response.blob()
      selected.push(new File([blob],'originale.eml',{type:'application/octet-stream'}))
    }
    if (selected.length > 5 || selected.some(f => f.size > 20_000_000) ||
        selected.reduce((n, f) => n + f.size, 0) > 100_000_000)
      throw new Error('Massimo 5 allegati, 20 MB ciascuno, 100 MB complessivi')
    return Promise.all(selected.map(async file => {
      const encoded = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(String(reader.result).split(',', 2)[1] || '')
        reader.onerror = () => reject(new Error('Impossibile leggere allegato'))
        reader.readAsDataURL(file)
      })
      return { filename: file.name, content_type: file.type || 'application/octet-stream', content_base64: encoded }
    }))
  }
  const draftId=useRef(seed?.draft_id||'')
  const clientId=useRef('')
  const saveQueue=useRef<Promise<string>>(Promise.resolve(seed?.draft_id||''))
  const finalizing=useRef(false)
  const [autoStatus,setAutoStatus]=useState('')
  const savedPayload=useRef<string|null>(null)
  const uploadedFiles=useRef(new Set<string>())
  const [userEdited,setUserEdited]=useState(false)
  const editableKey=JSON.stringify([to,cc,bcc,subject,body,bodyHtml])
  const initialEditable=useRef(editableKey)
  const hasDraftContent=userEdited && editableKey!==initialEditable.current && !!(to.trim()||cc.trim()||bcc.trim()||subject.trim()||body.trim()||bodyHtml?.replace(/<[^>]*>|&nbsp;/gi,'').trim())
  const payloadKey=JSON.stringify(draftPayload())
  const queueSave=(payload:ReturnType<typeof draftPayload>)=>{
    const task=saveQueue.current.catch(()=>draftId.current).then(async()=>{
      if(!clientId.current){const bytes=crypto.getRandomValues(new Uint8Array(16));bytes[6]=(bytes[6]&15)|64;bytes[8]=(bytes[8]&63)|128;const h=Array.from(bytes,x=>x.toString(16).padStart(2,'0')).join('');clientId.current=`${h.slice(0,8)}-${h.slice(8,12)}-${h.slice(12,16)}-${h.slice(16,20)}-${h.slice(20)}`}
      if(!draftId.current){const result=await post<{id:string}>('/drafts',{...payload,client_draft_id:clientId.current});draftId.current=result.id}
      await put(`/drafts/${draftId.current}`,payload)
      savedPayload.current=JSON.stringify(payload)
      return draftId.current
    })
    saveQueue.current=task
    return task
  }
  useEffect(()=>{
    if(savedPayload.current===null){savedPayload.current=payloadKey;return}
    if(finalizing.current||busy||leaseLost||!selected||!signatureReady||seed?.shared_group_id||shareGroup||(!draftId.current&&!hasDraftContent)||savedPayload.current===payloadKey)return
    const timer=window.setTimeout(()=>{if(finalizing.current)return;setAutoStatus('Salvataggio bozza…');void queueSave(JSON.parse(payloadKey)).then(()=>setAutoStatus('Bozza salvata automaticamente')).catch(()=>setAutoStatus('Autosalvataggio non riuscito'))},900)
    return()=>window.clearTimeout(timer)
  },[payloadKey,busy,leaseLost,selected,signatureReady,seed?.shared_group_id,shareGroup,hasDraftContent])
  const attach=async(id:string)=>{
    for(const item of await readAttachments()){
      const bytes=new TextEncoder().encode(item.filename+'\n'+item.content_type+'\n'+item.content_base64)
      const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('')
      if(uploadedFiles.current.has(digest))continue
      await api(`/drafts/${id}/attachments`,{method:'POST',body:JSON.stringify({...item,client_digest:digest}),headers:seed?.reply_token?{'X-XtraPEC-Reply-Lease':seed.reply_token}:{}})
      uploadedFiles.current.add(digest)
    }
  }
  const finalize=async(send:boolean,closing=false)=>{
    if(finalizing.current)return
    finalizing.current=true;setBusy(true)
    try{
      const hasContent=hasDraftContent||files.length>0||forwardOriginal
      if(!send&&!hasContent&&!draftId.current){if(closing)onClose();else notify(tr('Nessuna modifica da salvare'));return}
      if(leaseLost||!selected||!signatureReady||(signature&&!signatures.some(row=>row.id===signature)))throw new Error(tr('Bozza non disponibile'))
      const payload=draftPayload()
      // Autosave never publishes a personal draft to a group. Explicit save may.
      if(closing&&!seed?.shared_group_id)payload.shared_group_id=null
      const id=await queueSave(payload)
      await attach(id)
      let replyId:string|null=null
      if(send){const result=await post<{reply_message_id?:string|null; smtp_refused_count?:number; delivery_status?:string}>(`/drafts/${id}/send`,{reply_token:seed?.reply_token||null});replyId=result.reply_message_id||null;notify((result.smtp_refused_count??0)>0||result.delivery_status==='partial'?'Invio SMTP parziale: uno o più destinatari rifiutati. Verificare gli esiti prima di ritentare.':'PEC inviata al server SMTP. Attendere le ricevute di accettazione e consegna.')}
      else notify('Bozza salvata, allegati compresi')
      onClose();onSent(replyId)
    }catch(e){notify(e instanceof Error?e.message:'Salvataggio fallito');if(closing&&window.confirm(tr('Impossibile salvare le ultime modifiche. Chiudere comunque?')))onClose()}
    finally{finalizing.current=false;setBusy(false)}
  }
  const finishClose=()=>finalize(false,true)
  const saveDraft=()=>finalize(false)
  const submit=(event:FormEvent)=>{event.preventDefault();void finalize(true)}
  return <div className="drawer-backdrop" onClick={close}><section ref={drawerRef} tabIndex={-1} className="drawer ui-drawer-wide" onClick={e => e.stopPropagation()} role="dialog" aria-modal="true" aria-label={tr("Componi PEC")}><div className="drawer-top"><div><h2>{tr(seed?.draft_id ? 'Modifica bozza' : seed?.in_reply_to ? 'Rispondi / Inoltra' : 'Nuova PEC')}</h2></div><button type="button" className="icon-button" disabled={busy} onClick={close} aria-label={tr("Chiudi")}><X size={21}/></button></div>
    {sendable.length === 0 ? <Empty title={tr("Nessuna casella abilitata all'invio")} hint={tr("Chiedi il permesso di invio all'amministratore.")}/> :
    <form className="stack-form" onSubmit={submit}><FormField label={tr("Da quale casella")}><select disabled={!!seed?.reply_message_id} value={mailbox} onChange={e => {setSignature('');setMailbox(e.target.value)}}>{sendable.map(b => <option key={b.id} value={b.id}>{b.name} — {b.email_address}</option>)}</select></FormField>
      {seed?.reply_legacy_unverified&&<p className="ui-help-text" role="status">{tr('PEC storica senza hash di integrità: verifica il destinatario prima di inviare.')}</p>}
      <RecipientChips value={to} onChange={v=>{setUserEdited(true);setTo(v)}} label={tr('A')} locked={limited}/>
      <div className="two-col"><RecipientChips value={cc} onChange={v=>{setUserEdited(true);setCc(v)}} label={tr('CC')}/>{allowBcc&&<RecipientChips value={bcc} onChange={v=>{setUserEdited(true);setBcc(v)}} label={tr('CCN')}/>}</div>
      <FormField label={tr("Oggetto")}><input value={subject} onChange={e => {setUserEdited(true);setSubject(e.target.value)}} required maxLength={998}/></FormField>
      <BodyComposer mailbox={mailbox} body={body} html={bodyHtml} signature={signature} disabled={busy} onBody={setBody} onHtml={setBodyHtml} onEdit={()=>setUserEdited(true)} notify={notify}/>
      {!privateMode&&seed?.reply_message_id&&(shareGroups.length>0||shareGroup)&&<FormField label={tr('Visibilità bozza')}><select disabled={seed.can_change_share===false} value={shareGroup} onChange={e=>setShareGroup(e.target.value)}><option value="">{tr('Bozza privata')}</option>{shareGroup&&!shareGroups.some(g=>g.id===shareGroup)&&<option value={shareGroup}>{tr('Gruppo non disponibile')}</option>}{shareGroups.map(g=><option key={g.id} value={g.id}>{g.name}</option>)}</select></FormField>}
      <FormField label={tr('Firma')}><select disabled={!!forcedSignature||!signatureReady} value={signature} onChange={e=>setSignature(e.target.value)}><option value="">{tr('Nessuna firma')}</option>{signature&&!signatures.some(row=>row.id===signature)&&<option value={signature}>{tr('Firma non disponibile')}</option>}{signatures.map(row=><option key={row.id} value={row.id}>{row.name}</option>)}</select></FormField>
      <FormField label={tr("Allegati (20 MB ciascuno, 100 MB totali)")}><input type="file" multiple onChange={e => setFiles(Array.from(e.target.files || []))}/></FormField>
      {seed?.forward_message_id&&<label className="ui-checkline"><input type="checkbox" checked={forwardOriginal} onChange={e=>setForwardOriginal(e.target.checked)}/>{tr('Includi EML originale con tutti gli allegati')}</label>}
      {files.length > 0 && <p className="tiny-text">{files.map(f=>f.name).join(', ')}</p>}
      {!!seed?.attachments?.length && <p className="tiny-text">{seed.attachments.length} {tr("allegati già salvati nella bozza verranno inclusi nell'invio.")}</p>}
      {autoStatus&&<p className="tiny-text" role="status">{tr(autoStatus)}</p>}{leaseLost&&<p role="alert" className="error-text">{tr("Blocco risposta non più valido")}</p>}<div className="form-actions"><Button variant="secondary" disabled={busy} onClick={close}>{tr("Chiudi")}</Button><Button variant="secondary" onClick={()=>void saveDraft()} disabled={busy||leaseLost||(!draftId.current&&!hasDraftContent&&!files.length&&!forwardOriginal)||!signatureReady||!!signature&&!signatures.some(row=>row.id===signature)} icon={<FileText size={16}/>}>{tr("Salva bozza")}</Button><Button type="submit" disabled={busy||leaseLost||!signatureReady||!!signature&&!signatures.some(row=>row.id===signature)} icon={<Send size={17}/>}>{tr(busy ? 'Operazione in corso...' : 'Invia PEC')}</Button></div>
    </form>}
  </section></div>
}

function MailboxesPage({ boxes, summary, user, onChanged, notify, openInbox }: { boxes: Mailbox[]; summary:MailboxSummary;user: User;onChanged: () => void; notify: (v: string) => void; openInbox:(id:string)=>void }) {
  const tr = useI18n()
  type Quota={mailbox_id:string;supported:boolean;quota:{percent:number;used_kib:number;limit_kib:number}|null;warning:boolean;checked_at:string|null;status?:string;error_type?:string|null}
  const [quotas,setQuotas]=useState<Record<string,Quota>>({})
  useEffect(()=>{let live=true;void get<Quota[]>('/mailboxes/quota/visible').then(rows=>{
    if(live)setQuotas(Object.fromEntries(rows.map(q=>[q.mailbox_id,q])))
  }).catch(()=>{});return()=>{live=false}},[boxes])

  const [adding, setAdding] = useState(false)
  const [selected, setSelected] = useState('')
  const [testing, setTesting] = useState(false)
  const [editShareCredentials,setEditShareCredentials]=useState(false)
  const [mode, setMode] = useState<'shared' | 'controlled'>('shared')
  const [activeBusy,setActiveBusy]=useState(false)
  const [confirmDisable,setConfirmDisable]=useState<string|null>(null)
  const [activeOverride,setActiveOverride]=useState<{id:string;active:boolean}|null>(null)
  const [interval, setInterval] = useState(120)
  const [editFields,setEditFields] = useState({name:'',description:'',imap_host:'',imap_port:993,imap_security:'ssl',imap_username:'',imap_folder:'INBOX',
    smtp_host:'',smtp_port:465,smtp_security:'ssl',smtp_username:'',imap_password:'',smtp_password:''})
  const [signatureBox,setSignatureBox]=useState('')
  const box = boxes.find(b => b.id === selected)
  const admin = user.role === 'admin'
  const active=box?(activeOverride?.id===box.id?activeOverride.active:box.active):false
  useEffect(()=>{if(activeOverride&&boxes.some(b=>b.id===activeOverride.id&&b.active===activeOverride.active))setActiveOverride(null)},[boxes,activeOverride])
  const closeDisable=()=>{if(!activeBusy)setConfirmDisable(null)}
  const disableRef=useDialogFocus<HTMLElement>(!!confirmDisable,closeDisable,activeBusy)
  const toggleActive=async(id:string,value:boolean)=>{
    if(!admin||activeBusy||box?.id!==id)return
    setActiveBusy(true)
    try{await patch(`/mailboxes/${id}`,{active:value});setActiveOverride({id,active:value});setConfirmDisable(null);notify(tr(value?'Casella PEC abilitata':'Casella PEC disabilitata'));onChanged()}
    catch(e){notify(e instanceof Error?tr(e.message):tr('Aggiornamento non riuscito'))}
    finally{setActiveBusy(false)}
  }
  useEffect(() => { if (box) { setMode(box.mode);setEditShareCredentials(false); setInterval(box.poll_seconds)
      setEditFields({name:box.name,description:box.description||'',imap_host:box.imap_host,imap_port:box.imap_port,imap_security:box.imap_security,
        imap_username:box.imap_username,imap_folder:box.imap_folder,smtp_host:box.smtp_host,smtp_port:box.smtp_port,
        smtp_security:box.smtp_security,smtp_username:box.smtp_username,imap_password:'',smtp_password:''})
  } }, [box?.id])
  const change = async () => {
    if (!box) return
    try { const {imap_password,smtp_password,...plain}=editFields
      await patch(`/mailboxes/${box.id}`, { ...plain,mode,poll_seconds:interval,smtp_same_credentials:editShareCredentials,
        ...(imap_password?{imap_password}:{}),...(smtp_password?{smtp_password}:{}) })
      notify('Configurazione aggiornata');setEditShareCredentials(false);onChanged();setEditFields(v=>({...v,imap_password:'',smtp_password:''})) }
    catch (e) { notify(e instanceof Error ? e.message : 'Aggiornamento non riuscito') }
  }
  const triggerSync = async (id: string) => {
    try { await post(`/mailboxes/${id}/sync`); notify('Sincronizzazione richiesta al worker') }
    catch (e) { notify(e instanceof Error ? e.message : 'Richiesta non riuscita') }
  }
  const test = async () => {
    if (!box) return; setTesting(true)
    try { const result = await post<{ imap: boolean; smtp: boolean; errors: Record<string, string> }>(`/mailboxes/${box.id}/test`)
      notify(`IMAP: ${result.imap ? 'OK' : 'Errore'} · SMTP: ${result.smtp ? 'OK' : 'Errore'}`)
    } catch (e) { notify(e instanceof Error ? e.message : 'Test non riuscito') }
    finally { setTesting(false) }
  }
  return <div className="page-stack"><div className="page-heading split-heading"><div><UiPageTitle page="mailboxes"/><p>{tr("Configurazione, sincronizzazione e autorizzazioni per casella.")}</p></div>{admin && <Button icon={<Plus size={18} />} onClick={() => setAdding(v => !v)}>{tr(adding ? 'Chiudi' : 'Aggiungi casella')}</Button>}</div>
    {adding && admin && <NewMailbox privateMode={user.installation_mode==='private'} onCreated={() => { setAdding(false); onChanged() }} notify={notify} />}
    <div className="mailboxes-grid">{boxes.map(b => <div className={`mailbox-card clickable-mailbox ${!b.active ? 'mailbox-disabled' : ''} ${selected === b.id ? 'selected-card' : ''}`} key={b.id} role="button" tabIndex={0}
      aria-label={`${tr('Apri posta in arrivo')} ${b.name}`} onClick={event=>{if(b.active&&!(event.target as HTMLElement).closest('button'))openInbox(b.id)}}
      onKeyDown={event=>{if((event.key==='Enter'||event.key===' ')&&event.target===event.currentTarget&&b.active){event.preventDefault();openInbox(b.id)}}}><div className="mailbox-card-top"><span className="mailbox-card-icon"><Mail size={24} /></span><div className="mailbox-top-metadata"><span className={`sync-indicator ${!b.active||summary.items.find(x=>x.mailbox_id===b.id)?.error ? 'warning' : ''}`}>{tr(!b.active?'Disabilitata':summary.items.some(x=>x.mailbox_id===b.id&&x.offline)?'Offline':summary.items.find(x=>x.mailbox_id===b.id)?.error?'Errore sync':'Attiva')}</span></div></div><h3>{b.name}</h3>
      {b.description&&<p className="mailbox-description">{b.description}</p>}<span className="muted-line">{b.email_address}</span><div className="mailbox-tags">{admin&&b.dashboard_visible===false&&<span className="tag">{tr('Nascosta nelle viste operative')}</span>}<span className="tag">{tr(b.mode === 'shared' ? 'Accesso totale' : 'Accesso controllato')}</span><span className="tag">{tr("Ogni ")}{b.poll_seconds}{tr("s")}</span></div><div className="mailbox-sync"><Clock3 size={15} /> {b.last_sync_at ? fmt(b.last_sync_at) : 'Mai sincronizzata'}</div>{summary.items.find(x=>x.mailbox_id===b.id)?.last_error&&<small className="error-text">{summary.items.find(x=>x.mailbox_id===b.id)?.last_error}</small>}
      {b.active&&summary.items.some(x=>x.mailbox_id===b.id)&&<div className="ui-mailbox-counts">{([['Da gestire',summary.items.find(x=>x.mailbox_id===b.id)?.unmanaged],...(b.permissions.manage&&b.mode==='controlled'&&user.installation_mode!=='private'?[['Da assegnare',summary.items.find(x=>x.mailbox_id===b.id)?.unassigned]]:[]),['Gestite',summary.items.find(x=>x.mailbox_id===b.id)?.managed]] as [string,number|null|undefined][]).map(([label,n])=><div className="ui-health-metric" key={label}><span>{tr(label)}</span><strong>{n==null?'—':n.toLocaleString()}</strong></div>)}</div>}
      {quotas[b.id]&&!quotas[b.id].quota&&<p className="ui-help-text" role="status">{tr(quotas[b.id].status==='pending'?'Quota: in attesa del worker':quotas[b.id].status==='checking'?'Quota: verifica in corso':quotas[b.id].status==='error'?'Quota: verifica non riuscita':quotas[b.id].checked_at?'Quota non disponibile via IMAP':'Quota non ancora controllata')}</p>}
      {quotas[b.id]?.quota&&quotas[b.id].supported&&<div className="ui-quota-wrap" aria-label={`${tr('Quota IMAP')} ${b.name}`}>
        <div className="ui-quota-head"><span>{tr('Quota IMAP')}</span><strong>{quotas[b.id].quota!.percent.toFixed(1)}%</strong></div>
        <progress className={`ui-quota-meter ${quotas[b.id].warning?'warning':''}`} max={100} value={Math.min(100,Math.max(0,quotas[b.id].quota!.percent))} />
        <small className="ui-help-text">{Math.round(quotas[b.id].quota!.used_kib/1024)} / {Math.round(quotas[b.id].quota!.limit_kib/1024)} {tr('MiB')}</small>
      </div>}
      <div className="mailbox-card-actions"><Button variant="secondary" icon={<Inbox size={16}/>} disabled={!b.active} onClick={()=>openInbox(b.id)}>{tr('Apri posta')}</Button><Button variant="secondary" icon={<RefreshCcw size={16} />} disabled={!b.active||!b.permissions.manage} onClick={() => triggerSync(b.id)}>{tr("Sincronizza")}</Button>{b.permissions.manage&&<button type="button" className="btn btn-secondary btn-sm" onClick={()=>setSignatureBox(b.id)}>{tr('Firme')}</button>}{admin && <button className="text-action" onClick={() => setSelected(b.id === selected ? '' : b.id)}>{tr("Impostazioni ")}<ChevronRight size={16} /></button>}</div></div>)}</div>
    {signatureBox&&<UiInfoDialog title={tr('Firme di casella')} onClose={()=>setSignatureBox('')}><MandatorySignatures boxes={boxes.filter(b=>b.id===signatureBox&&b.permissions.manage)} notify={notify} privateMode={user.installation_mode==='private'} signatureVersion={0}/></UiInfoDialog>}
    {boxes.length === 0 && <div className="surface-panel"><Empty title={tr("Nessuna casella PEC")} hint={tr("Inizia aggiungendo le credenziali IMAP e SMTP dalla schermata amministrativa.")} icon={<AtSign size={24} />} /></div>}
    {box && admin && <div className="surface-panel config-panel ui-section-stack"><div className="panel-head"><div><h2>{tr("Gestione · ")}{box.name}</h2><p>{tr("Modifica modalità, intervallo e autorizzazioni.")}</p></div><UiActionBar><Button variant="secondary" onClick={test} disabled={testing||activeBusy} icon={<ShieldCheck size={16} />}>{tr(testing ? 'Verifica...' : 'Test connessioni')}</Button><Button variant={active?'danger':'primary'} disabled={activeBusy||testing} onClick={()=>active?setConfirmDisable(box.id):void toggleActive(box.id,true)}>{tr(active?'Disabilita casella PEC':'Abilita casella PEC')}</Button></UiActionBar></div>
      <div className="config-grid"><FormField label={tr('Nome casella')}><input maxLength={120} value={editFields.name} onChange={e=>setEditFields(v=>({...v,name:e.target.value}))}/></FormField>
      <FormField label={tr('Descrizione')}><textarea rows={2} maxLength={2000} value={editFields.description} onChange={e=>setEditFields(v=>({...v,description:e.target.value}))}/></FormField>
      {user.installation_mode!=='private'&&<FormField label={tr("Modalità")}><select value={mode} onChange={e => setMode(e.target.value as 'shared' | 'controlled')}><option value="shared">{tr("Accesso totale")}</option><option value="controlled">{tr("Accesso controllato")}</option></select></FormField>}<FormField label={tr("Intervallo IMAP (secondi)")}><input type="number" min={60} max={86400} value={interval} onChange={e => setInterval(Number(e.target.value))} /></FormField></div>
      <h3 className="config-section-title">{tr('Parametri di connessione')}</h3>
      <div className="config-grid">{(['imap_host','imap_username','imap_folder','smtp_host',...(!editShareCredentials?['smtp_username' as const]:[])] as const).map(k=><FormField key={k} label={tr({imap_host:'Server IMAP',imap_username:'Utente IMAP',imap_folder:'Cartella IMAP',smtp_host:'Server SMTP',smtp_username:'Utente SMTP'}[k])}>
        <input value={editFields[k]} readOnly={k==='imap_folder'&&box.initial_sync_status!=='pending'}
          onChange={e=>setEditFields(v=>({...v,[k]:e.target.value}))}/></FormField>)}
      {(['imap_port','smtp_port'] as const).map(k=><FormField key={k} label={tr(k==='imap_port'?'Porta IMAP':'Porta SMTP')}><input type="number" min={1} max={65535} value={editFields[k]}
        onChange={e=>setEditFields(v=>({...v,[k]:Number(e.target.value)}))}/></FormField>)}
      {(['imap_security','smtp_security'] as const).map(k=><FormField key={k} label={tr(k==='imap_security'?'Sicurezza IMAP':'Sicurezza SMTP')}><select value={editFields[k]} onChange={e=>setEditFields(v=>({...v,[k]:e.target.value}))}>
        <option value="ssl">{tr("SSL/TLS")}</option><option value="starttls">{tr("STARTTLS")}</option></select></FormField>)}
      <label className="ui-checkline"><input type="checkbox" checked={editShareCredentials} onChange={e=>setEditShareCredentials(e.target.checked)} />{tr('Riutilizza username e password IMAP per SMTP')}</label>
      {(['imap_password','smtp_password'] as const).filter(k=>k!=='smtp_password'||!editShareCredentials).map(k=><FormField key={k} label={tr(k==='imap_password'?'Nuova password IMAP':'Nuova password SMTP')}><input type="password" autoComplete="new-password" value={editFields[k]} placeholder={tr('Lascia vuoto per non modificare')}
        onChange={e=>setEditFields(v=>({...v,[k]:e.target.value}))}/></FormField>)}</div>
      <div className="initial-sync-summary"><strong><Archive size={16} /> {tr("Regola prima sincronizzazione (non modificabile dopo la creazione)")}</strong><p>{box.initial_sync_policy === 'all' ? 'Tutti i messaggi storici vengono marcati come gestiti.' : box.initial_sync_policy === 'until_date' ? `Messaggi storici ricevuti entro il ${box.initial_sync_cutoff_date || '—'} (incluso) vengono marcati come gestiti.` : 'I messaggi storici non vengono marcati come gestiti automaticamente.'}</p><small>{tr("Stato: ")}{box.initial_sync_status === 'pending' ? 'in attesa' : box.initial_sync_status === 'in_progress' ? 'in corso' : 'completata'} · {box.initial_sync_imported_count} {tr("importati · ")}{box.initial_sync_managed_count} {tr("marcati gestiti automaticamente. Le nuove PEC rimangono da gestire.")}</small></div>
      <div className="form-actions"><Button icon={<Check size={17} />} onClick={change}>{tr("Salva impostazioni")}</Button></div>
      <div className="ui-section-stack">
        <PrivateMailboxPreferences box={box} user={user} boxes={boxes} notify={notify} onSaved={onChanged}/>{user.installation_mode!=='private'&&<MailboxPermissions mailboxId={box.id} notify={notify} />}
        <MailboxFolderPanel mailboxId={box.id} primaryFolder={box.imap_folder} notify={notify}/>
        <MailboxArchivePanel mailboxId={box.id} notify={notify}/>
        <ProviderRetentionPanel key={box.id} mailboxId={box.id} notify={notify}/>
      </div>
      </div>}
    {box&&confirmDisable===box.id&&<div className="action-modal-backdrop" role="presentation" onMouseDown={e=>{if(e.target===e.currentTarget)closeDisable()}}><section ref={disableRef} tabIndex={-1} className="action-modal surface-panel ui-section-stack" role="dialog" aria-modal="true" aria-label={tr('Disabilita casella PEC')}><div className="panel-head"><h2>{tr('Disabilita casella PEC')}</h2><button type="button" className="icon-button" disabled={activeBusy} onClick={closeDisable} aria-label={tr('Chiudi')}><X size={20}/></button></div><strong>{box.name}</strong><p>{tr('Disabilitando questa casella, verrà nascosta agli utenti e la sincronizzazione sarà sospesa. Messaggi, allegati e autorizzazioni saranno conservati.')}</p><UiActionBar><Button variant="secondary" disabled={activeBusy} onClick={closeDisable}>{tr('Annulla')}</Button><Button variant="danger" disabled={activeBusy} onClick={()=>void toggleActive(box.id,false)}>{tr('Disabilita casella PEC')}</Button></UiActionBar></section></div>}
  </div>
}

const PEC_PROVIDERS = {
  aruba: {imap_host:'imaps.pec.aruba.it',imap_port:'993',smtp_host:'smtps.pec.aruba.it',smtp_port:'465'},
  legalmail: {imap_host:'mbox.cert.legalmail.it',imap_port:'993',smtp_host:'sendm.cert.legalmail.it',smtp_port:'465'},
  register: {imap_host:'imap.pec-email.com',imap_port:'993',smtp_host:'smtp.pec-email.com',smtp_port:'465'},
  postecert: {imap_host:'mail.postecert.it',imap_port:'993',smtp_host:'mail.postecert.it',smtp_port:'465'},
  postecertifica: {imap_host:'mail.postecertifica.it',imap_port:'993',smtp_host:'mail.postecertifica.it',smtp_port:'465'}
} as const

function NewMailbox({ onCreated, notify,privateMode=false }: { privateMode?:boolean; onCreated: () => void; notify: (v: string) => void }) {
  const tr = useI18n()

  const [values, setValues] = useState({ name: '', description: '', email_address: '', mode: 'shared',
    imap_host: '', imap_port: '993', imap_security: 'ssl', imap_username: '', imap_password: '', imap_folder: 'INBOX',
    smtp_host: '', smtp_port: '465', smtp_security: 'ssl', smtp_username: '', smtp_password: '', poll_seconds: '120',
    initial_sync_policy: 'none', initial_sync_cutoff_date: '' })
  const [busy, setBusy] = useState(false)
  const [provider, setProvider] = useState('manual')
  const [shareCredentials,setShareCredentials] = useState(false)
  const [folderMappings,setFolderMappings]=useState<FolderMap[]>([])
  const [discoveryProof,setDiscoveryProof]=useState('')
  const [discoveryRevision,setDiscoveryRevision]=useState(0)
  const invalidateDiscovery=()=>{setDiscoveryProof('');setFolderMappings([])}
  const field = (key: keyof typeof values) => ({ value: values[key], onChange: (e: { target: { value: string } }) => {
    if(['imap_host','imap_port','imap_security','imap_username','imap_password','imap_folder'].includes(key)){invalidateDiscovery();setDiscoveryRevision(n=>n+1)}
    setValues(v => ({ ...v, [key]: e.target.value })) } })
  const submit = async (event: FormEvent) => {
    event.preventDefault(); if(!discoveryProof){notify(tr('Rileva e conferma nuovamente le cartelle IMAP'));return} setBusy(true)
    try { await post('/mailboxes', { ...values, discovery_proof:discoveryProof, folder_mappings:folderMappings, smtp_same_credentials:shareCredentials, initial_sync_cutoff_date: values.initial_sync_policy === 'until_date' ? values.initial_sync_cutoff_date : null, imap_port: +values.imap_port, smtp_port: +values.smtp_port, poll_seconds: +values.poll_seconds }); notify('Casella configurata'); onCreated() }
    catch (e) { notify(e instanceof Error ? e.message : 'Creazione casella fallita') }
    finally { setBusy(false) }
  }
  return <form className="surface-panel stack-form add-mailbox" onSubmit={submit}><div className="panel-head"><div><h2>{tr("Nuova casella PEC")}</h2><p>{tr("Le password vengono cifrate prima di essere archiviate nel database.")}</p></div></div>
    <div className="config-grid"><FormField label={tr('Provider PEC')}><select value={provider} onChange={e=>{
      setProvider(e.target.value)
      const preset=PEC_PROVIDERS[e.target.value as keyof typeof PEC_PROVIDERS]
      if(preset){invalidateDiscovery();setDiscoveryRevision(n=>n+1)}
      if(preset)setValues(v=>({...v,...preset,imap_security:'ssl',smtp_security:'ssl'}))
    }}><option value="manual">{tr('Configurazione manuale')}</option><option value="aruba">{tr('Aruba PEC')}</option><option value="legalmail">{tr('Legalmail / InfoCert')}</option><option value="register">{tr('Register.it PEC')}</option><option value="postecert">{tr('PosteCert')}</option><option value="postecertifica">{tr('PosteCertifica')}</option></select></FormField></div>
    <div className="config-grid"><FormField label={tr("Nome visualizzato")}><input required {...field('name')} placeholder={tr(privateMode?"Casella PEC personale":"PEC Aziendale")} /></FormField><FormField label={tr("Indirizzo PEC")}><input required type="email" {...field('email_address')} placeholder={tr(privateMode?"nome@pec.it":"azienda@pec.it")} /></FormField>{!privateMode&&<FormField label={tr("Modalità")}><select {...field('mode')}><option value="shared">{tr("Accesso totale")}</option><option value="controlled">{tr("Accesso controllato")}</option></select></FormField>}</div>
    <h3 className="fieldset-heading">{tr("Posta in entrata · IMAP")}</h3><div className="config-grid"><FormField label={tr("Host IMAP")}><input required {...field('imap_host')} placeholder={tr("imap.pec-provider.it")} /></FormField><FormField label={tr("Porta")}><input required type="number" {...field('imap_port')} /></FormField><FormField label={tr("Sicurezza")}><select {...field('imap_security')}><option value="ssl">{tr("SSL/TLS")}</option><option value="starttls">{tr("STARTTLS")}</option></select></FormField><FormField label={tr("Username IMAP")}><input required autoComplete="off" {...field('imap_username')} /></FormField><FormField label={tr("Password IMAP")}><input required type="password" autoComplete="new-password" {...field('imap_password')} /></FormField><FormField label={tr("Cartella")}><input required {...field('imap_folder')} /></FormField></div>
    <UiPanel title={tr('Cartelle IMAP e classificazione')}
      description={tr('Scegli le cartelle da sincronizzare prima di creare la casella.')}>
    <ImapFolderDiscovery buttonLabel={tr('Rileva cartelle della PEC')} key={discoveryRevision} requireProof onInvalidate={invalidateDiscovery} endpoint="/mailboxes/imap/discover-confirmable" credentials={{imap_host:values.imap_host,imap_port:Number(values.imap_port),imap_security:values.imap_security,imap_username:values.imap_username,imap_password:values.imap_password}}
      initialPrimary={values.imap_folder} onSelection={(primary,maps,proof)=>{setDiscoveryProof(proof||'');setValues(v=>({...v,imap_folder:primary}));setFolderMappings(maps);notify(tr('Mappatura cartelle pronta'))}} notify={notify}/>
    {!discoveryProof&&<p className="ui-help-text">{tr('Rileva e conferma nuovamente le cartelle IMAP')}</p>}
    {folderMappings.length>0&&<p className="ui-help-text">{folderMappings.length} {tr('cartelle pronte per la sincronizzazione')}</p>}
    </UiPanel>
    <h3 className="fieldset-heading">{tr("Posta in uscita · SMTP")}</h3>    <label className="ui-checkline"><input type="checkbox" checked={shareCredentials} onChange={e=>setShareCredentials(e.target.checked)}/>{tr('Usa le stesse credenziali IMAP anche per SMTP')}</label>
<div className="config-grid"><FormField label={tr("Host SMTP")}><input required {...field('smtp_host')} placeholder={tr("smtp.pec-provider.it")} /></FormField><FormField label={tr("Porta")}><input required type="number" {...field('smtp_port')} /></FormField><FormField label={tr("Sicurezza")}><select {...field('smtp_security')}><option value="ssl">{tr("SSL/TLS")}</option><option value="starttls">{tr("STARTTLS")}</option></select></FormField>{!shareCredentials&&<><FormField label={tr("Username SMTP")}><input required autoComplete="off" {...field('smtp_username')} /></FormField><FormField label={tr("Password SMTP")}><input required type="password" autoComplete="new-password" {...field('smtp_password')} /></FormField></>}<FormField label={tr("Poll IMAP (sec)")}><input required min={60} type="number" {...field('poll_seconds')} /></FormField></div>
    <section className="initial-sync-config" aria-label={tr("Prima sincronizzazione")}><div className="initial-sync-heading"><Archive size={21} /><div><h3>{tr("Prima sincronizzazione · messaggi già presenti")}</h3><p>{tr("Scegli come classificare le PEC storiche prima che il worker importi la casella.")}</p></div></div>
      <div className="initial-sync-options">
        <label className={`initial-sync-choice ${values.initial_sync_policy === 'all' ? 'active-choice' : ''}`}><input type="radio" name="first-import" checked={values.initial_sync_policy === 'all'} onChange={() => setValues(v => ({ ...v, initial_sync_policy: 'all' }))} /><span><strong>{tr("Tutti come gestiti")}</strong><small>{tr("Solo i messaggi presenti prima dell'avvio dell'importazione.")}</small></span></label>
        <label className={`initial-sync-choice ${values.initial_sync_policy === 'until_date' ? 'active-choice' : ''}`}><input type="radio" name="first-import" checked={values.initial_sync_policy === 'until_date'} onChange={() => setValues(v => ({ ...v, initial_sync_policy: 'until_date' }))} /><span><strong>{tr("Gestiti fino a una data")}</strong><small>{tr("Include l'intera data selezionata, secondo l'ora italiana.")}</small></span></label>
        <label className={`initial-sync-choice ${values.initial_sync_policy === 'none' ? 'active-choice' : ''}`}><input type="radio" name="first-import" checked={values.initial_sync_policy === 'none'} onChange={() => setValues(v => ({ ...v, initial_sync_policy: 'none' }))} /><span><strong>{tr("Nessuno come gestito")}</strong><small>{tr("Tutti i messaggi importati partiranno da «Da gestire».")}</small></span></label>
      </div>
      {values.initial_sync_policy === 'until_date' && <div className="initial-sync-date"><FormField label={tr("Data limite (inclusa)")}><input required type="date" {...field('initial_sync_cutoff_date')} /></FormField></div>}
      <div className="note-warning"><ShieldCheck size={18} /> {tr("La scelta viene registrata nell'audit e non potrà essere modificata dopo la creazione della casella. Viene usata la data di ricezione IMAP, non la data scritta dal mittente. La classificazione non cambia i messaggi sul server PEC: riguarda solo XtraPEC.")}</div>
    </section>
    <div className="form-actions"><Button disabled={busy||!discoveryProof} icon={<Plus size={17} />} type="submit">{tr(busy ? 'Salvataggio...' : 'Aggiungi casella')}</Button></div></form>
}

function SettingsPage({ user, onUser, notify }: { user: User; onUser: (u: User) => void; notify: (v: string) => void }) {
  const tr = useI18n()

  const [locale, setLocale] = useState(user.locale)
  const [theme, setTheme] = useState(user.theme)
  const save = async () => { try { onUser(await patch<User>('/auth/preferences', { locale, theme })); notify('Preferenze salvate') } catch (e) { notify(e instanceof Error ? e.message : 'Errore salvataggio preferenze') } }
  return <div className="page-stack"><div className="page-heading"><UiPageTitle page="settings"/></div>
    <div className="ui-section-stack"><UiDisclosure title={tr("Il tuo profilo")}><div className="panel-head"><div><p>{user.email}</p></div><div className="profile-avatar">{initials(user.first_name || user.username)}</div></div><div className="stack-form"><FormField label={tr("Lingua interfaccia")}><select value={locale} onChange={e => setLocale(e.target.value as 'it' | 'en')}><option value="it">{tr("Italiano")}</option><option value="en">{tr("English")}</option></select></FormField><FormField label={tr("Aspetto")}><select value={theme} onChange={e => setTheme(e.target.value as User['theme'])}><option value="system">{tr("Sistema")}</option><option value="light">{tr("Chiaro")}</option><option value="dark">{tr("Scuro")}</option></select></FormField><div className="form-actions"><Button onClick={save} icon={<Check size={17} />}>{tr("Salva preferenze")}</Button></div></div></UiDisclosure>
    <UiDisclosure title={tr("Notifiche")}><NotificationPreferences user={user} onUser={onUser} notify={notify} /><BrowserPushPreferences notify={notify}/></UiDisclosure>
    </div>
  </div>
}

export function App() {
  const [user, setUser] = useState<User | null>(null)
  const [preview,setPreview]=useState<ImpersonationPreview|null>(null)
  const stopPreview=reloadSessionContext
  const [themeSettings,setThemeSettings]=useThemeSettings(user?.theme,user?.password_change_required?undefined:user?.id)
  const [cardMotif,cardMotifReady,setCardMotif]=useCardMotif(user?.password_change_required?undefined:user?.id,themeSettings.force_theme)
  const [brandRevision,setBrandRevision]=useState<string|null>(null)
  useEffect(()=>{
    let cancelled=false
    setBrandRevision(null)
    if(user?.id&&!user.mfa_setup_required&&!user.password_change_required&&user.installation_mode!=='pending')void get<{revision:string|null}>('/branding').then(r=>{if(!cancelled)setBrandRevision(r.revision)}).catch(()=>{})
    return()=>{cancelled=true}
  },[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode])
  const [initializing, setInitializing] = useState(true)
  const [page, setPage] = useState<Page>('dashboard')
  const [auditContext,setAuditContext]=useState<AuditContext|undefined>(undefined)
  const [auditKey,setAuditKey]=useState(0)
  const [allBoxes, setBoxes] = useState<Mailbox[]>([])
  const boxes=useMemo(()=>allBoxes.filter(b=>b.active),[allBoxes])
  const workspaceBoxes=useMemo(()=>boxes.filter(b=>b.dashboard_visible!==false),[boxes])
  const [bulkEnabled,setBulkEnabled]=useState(false)
  const [personalSignatures,setPersonalSignatures]=useState(false)
  useEffect(()=>{let live=true;setPersonalSignatures(false);if(user?.id&&!user.mfa_setup_required&&!user.password_change_required&&user.installation_mode!=='pending')void get<{allow_personal_signatures:boolean}>('/composition/signatures/policy').then(v=>{if(live)setPersonalSignatures(v.allow_personal_signatures)}).catch(()=>{});return()=>{live=false}},[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode])
  const [messages, setMessages] = useState<Message[]>([])
  const [manageReply,setManageReply]=useState<string|null>(null)
  const [draftCount,setDraftCount]=useState(0)
  const [dashboardMessages, setDashboardMessages] = useState<Message[]>([])
  const [mailboxSummary,setMailboxSummary] = useState<MailboxSummary>({items:[],total_unmanaged:0,error_count:0,offline_count:0})
  const [dashboardSummary,setDashboardSummary]=useState<MailboxSummary>({items:[],total_unmanaged:0,error_count:0,offline_count:0})
  const [dashboardTotals,setDashboardTotals] = useState({incoming:0,managed:0})
  const [statusOpen,setStatusOpen] = useState(false)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [selectedBox, setSelectedBox] = useState('')
  const [search, setSearch] = useState('')
  const [state, setState] = useState('')
  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')
  const [extraFilters,setExtraFilters] = useState<MessageExtraFilters>({...EMPTY_MESSAGE_FILTERS})
  const [showReceipts, setShowReceipts] = useState(false)
  const [offset, setOffset] = useState(0)
  const [messagePageSize,setMessagePageSize] = useState(20)
  const [currentMessage, setCurrentMessage] = useState('')
  const previousBoxIds=useRef<string[]|null>(null)
  const [drawerInitialSection,setDrawerInitialSection]=useState<'history'|'conversation'|'assignments'|null>(null)
  const [compose, setCompose] = useState(false)
  const [composeSeed, setComposeSeed] = useState<ComposeSeed | null>(null)
  const [draftRefreshKey, setDraftRefreshKey] = useState(0)
  const [mobileNav, setMobileNav] = useState(false)
  const [toast, setToast] = useState('')
  const notify = useCallback((message: string) => setToast(message), [])
  useEffect(() => { if (!toast) return; const timer = window.setTimeout(() => setToast(''), 10000); return () => window.clearTimeout(timer) }, [toast])
  const [guestLocale, setGuestLocale] = useState<Locale>(() => (localStorage.getItem('xtrapec-locale') ?? localStorage.getItem('megapec-locale')) === 'en' ? 'en' : 'it')
  const locale: Locale = user?.locale || guestLocale
  const tr = (value: string) => translateText(locale, value)
  const translate = (key: Parameters<typeof t>[1]) => t(locale, key)
  useEffect(() => { void get<{ user: User;preview?:ImpersonationPreview }>('/auth/me').then(r => {setPreview(r.preview||null);setUser(r.preview&&!r.preview.active?null:r.user)}).catch(() => {}).finally(() => setInitializing(false)) }, [])
  useEffect(()=>{const changed=()=>window.location.reload();const storageChanged=(e:StorageEvent)=>{if(e.key===SESSION_CONTEXT_REVISION)changed()};window.addEventListener('xtrapec-preview-changed',changed);window.addEventListener('storage',storageChanged);return()=>{window.removeEventListener('xtrapec-preview-changed',changed);window.removeEventListener('storage',storageChanged)}},[])
  useEffect(()=>{if(!user&&!preview)return;const invalid=()=>window.location.reload();window.addEventListener('xtrapec-session-invalid',invalid);return()=>window.removeEventListener('xtrapec-session-invalid',invalid)},[user?.id,preview?.context])
  useEffect(() => { if (user?.locale) { localStorage.setItem('xtrapec-locale', user.locale); setGuestLocale(user.locale) } }, [user?.locale])
  useEffect(() => { document.documentElement.lang = user?.locale || guestLocale }, [user?.locale, guestLocale])
  const loadBoxes = useCallback(async () => {
    try { setBoxes(await get<Mailbox[]>('/mailboxes')) }
    catch (e) { notify(e instanceof Error ? e.message : 'Impossibile caricare le caselle') }
  }, [notify])
  const loadDashboard = useCallback(async () => {
    try { const [data,managed,summary,allSummary] = await Promise.all([
      get<Paginated<Message>>('/messages?limit=10&direction=inbound&dashboard=true'),
      get<Paginated<Message>>('/messages?limit=1&direction=inbound&state=managed&dashboard=true'),
      get<MailboxSummary>('/mailboxes/summary?dashboard=true'),get<MailboxSummary>('/mailboxes/summary')]);
      setDashboardMessages(data.items);setDashboardTotals({incoming:data.total,managed:managed.total});setDashboardSummary(summary);setMailboxSummary(allSummary)
    }
    catch (e) { notify(e instanceof Error ? e.message : 'Impossibile caricare la panoramica') }
  }, [notify])
  const loadMessages = useCallback(async () => {
    if (page !== 'inbox' && page !== 'outbox') return
    setLoading(true)
    try { const data = await get<Paginated<Message>>(`/messages${qs({ mailbox_id: selectedBox, direction: page === 'inbox' ? 'inbound' : 'outbound', state: page === 'inbox' ? state : '', delivery_status: page === 'outbox' ? state : '',
      include_receipts: page === 'inbox' && showReceipts ? 'true' : '', from_date: fromDate, to_date: toDate,
      q: search, search_mode: extraFilters.search_mode, label_id: extraFilters.label_id, label_state: extraFilters.label_state,
      sender: extraFilters.sender, recipient: extraFilters.recipient, subject: extraFilters.subject,
      source: page==='outbox'?extraFilters.source:'', offset, limit: messagePageSize })}`); setMessages(data.items); setTotal(data.total) }
    catch (e) { notify(e instanceof Error ? e.message : 'Impossibile caricare i messaggi') }
    finally { setLoading(false) }
  }, [page, selectedBox, state, search, fromDate, toDate, extraFilters, showReceipts, offset, messagePageSize, notify])
  useEffect(() => { if (user&&!user.mfa_setup_required&&!user.password_change_required&&user.installation_mode!=='pending') { void loadBoxes(); void loadDashboard() } }, [user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode, loadBoxes, loadDashboard])
  useEffect(()=>{if(!user||user.mfa_setup_required||user.password_change_required||user.installation_mode==='pending')return;let alive=true;const poll=()=>{if(!document.hidden)void Promise.all([get<MailboxSummary>('/mailboxes/summary'),get<Mailbox[]>('/mailboxes'),get<MailboxSummary>('/mailboxes/summary?dashboard=true')]).then(([data,mailboxes,dash])=>{if(alive){setMailboxSummary(data);setDashboardSummary(dash);if(!document.querySelector('[role="dialog"][aria-modal="true"]'))setBoxes(old=>JSON.stringify(old)===JSON.stringify(mailboxes)?old:mailboxes)}}).catch(()=>{})};const timer=window.setInterval(poll,30000);document.addEventListener('visibilitychange',poll);return()=>{alive=false;window.clearInterval(timer);document.removeEventListener('visibilitychange',poll)}},[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode])
  useEffect(() => { if (!user||user.mfa_setup_required||user.password_change_required||user.installation_mode==='pending') return; const timer = setTimeout(() => { void loadMessages() }, 220); return () => clearTimeout(timer) }, [user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode,loadMessages])
  const loadDraftCount=useCallback(()=>{void get<Paginated<DraftRecord>>('/drafts?paginated=true&limit=1').then(v=>setDraftCount(v.total)).catch(()=>setDraftCount(0))},[])
  useEffect(()=>{if(!user||user.mfa_setup_required||user.password_change_required||user.installation_mode==='pending'){setDraftCount(0);return}loadDraftCount();const timer=window.setInterval(()=>{if(!document.hidden)loadDraftCount()},30000);return()=>window.clearInterval(timer)},[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode,loadDraftCount,draftRefreshKey])
  const refresh = useCallback(() => { void loadMessages(); void loadDashboard(); void loadBoxes() }, [loadMessages, loadDashboard, loadBoxes])
  useEffect(()=>{const ids=workspaceBoxes.map(b=>b.id),visible=new Set(ids),previous=previousBoxIds.current,changed=previous!==null&&(previous.length!==ids.length||previous.some(id=>!visible.has(id)));previousBoxIds.current=ids;if(!changed)return;setMessages(v=>v.filter(m=>visible.has(m.mailbox_id)));setDashboardMessages(v=>v.filter(m=>visible.has(m.mailbox_id)));setCurrentMessage('');if(selectedBox&&!visible.has(selectedBox))setSelectedBox('');void loadMessages();void loadDashboard()},[workspaceBoxes,selectedBox,loadMessages,loadDashboard])
  const composeOpening=useRef(false)
  const openCompose=async(seed:ComposeSeed|null)=>{
    if(preview){notify('Impersonificazione in sola consultazione');return}
    if(composeOpening.current||compose)return
    composeOpening.current=true
    try{
      if(seed?.reply_message_id){
        const replySeed=seed
        const lease=await post<{token:string|null;sender:string;reference:string;ttl:number;integrity_verified?:boolean}>(`/messages/${replySeed.reply_message_id}/reply-lease`)
        const restricted=boxes.find(b=>b.id===replySeed.mailbox_id)?.permissions.reply_only
        seed={...replySeed,reply_token:lease.token||undefined,reply_sender:lease.sender,reply_legacy_unverified:lease.integrity_verified===false,in_reply_to:lease.reference,to:restricted||!replySeed.draft_id?lease.sender:replySeed.to,cc:replySeed.draft_id?replySeed.cc:(replySeed.cc||'').split(',').map(x=>x.trim()).filter(x=>x&&x.toLowerCase()!==lease.sender.toLowerCase()).join(', ')}
      }
      setCurrentMessage('');setComposeSeed(seed);setCompose(true);refresh()
    }catch(e){notify(e instanceof Error?e.message:String(e))}finally{composeOpening.current=false}
  }
  const closeCompose=()=>{
    const seed=composeSeed;setCompose(false);setComposeSeed(null)
    if(seed?.reply_message_id&&seed.reply_token)void post(`/messages/${seed.reply_message_id}/reply-lease/release`,{token:seed.reply_token}).catch(()=>{}).finally(refresh)
    else refresh()
  }
  useEffect(()=>{if(!user||user.mfa_setup_required||user.password_change_required||user.installation_mode==='pending'||!['inbox','outbox'].includes(page))return;const timer=window.setInterval(()=>{if(!document.hidden)void loadMessages()},5000);return()=>window.clearInterval(timer)},[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode,page,loadMessages])
  useEffect(()=>{if(!user||preview||user.mfa_setup_required||user.password_change_required||user.installation_mode==='pending')return;let activity=Date.now();const touch=()=>{activity=Date.now()};const beat=()=>{if(!document.hidden&&Date.now()-activity<60000)void post('/auth/presence').catch(()=>{})};const events=['pointerdown','keydown','touchstart'];events.forEach(e=>window.addEventListener(e,touch,{passive:true}));beat();const timer=window.setInterval(beat,45000);return()=>{window.clearInterval(timer);events.forEach(e=>window.removeEventListener(e,touch))}},[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode,!!preview])
  const logout = async () => { try { await post('/auth/logout');if(preview){reloadSessionContext();return} setCompose(false);setComposeSeed(null);setManageReply(null);setCurrentMessage('');setDrawerInitialSection(null);setUser(null); setBoxes([]); setDashboardMessages([]); setMessages([]) } catch (e) { notify(e instanceof Error ? e.message : 'Logout fallito') } }
  const navigate = (p: Page, options?:{state?:string;mailboxId?:string}) => {
    setAuditContext(undefined);setSearchDestination(null);setPage(p); setMobileNav(false);setStatusOpen(false);setOffset(0);setSearch('');
    setState(options?.state??'');setFromDate('');setToDate('');
    setSelectedBox(options?.mailboxId||'');setExtraFilters({...EMPTY_MESSAGE_FILTERS});setShowReceipts(false)
  }
  const openAudit=(context:AuditContext)=>{navigate('audit');setCurrentMessage('');setAuditContext(context);setAuditKey(v=>v+1)}
  useEffect(()=>{setBulkEnabled(false);if(!user||user.mfa_setup_required||user.password_change_required||user.installation_mode==='pending'||user.installation_mode==='private')return;let live=true;const check=()=>{if(!document.hidden)void get<{enabled:boolean}>('/bulk-campaigns/availability').then(r=>{if(live)setBulkEnabled(r.enabled)}).catch(()=>{if(live)setBulkEnabled(false)})};check();const timer=window.setInterval(check,30000);window.addEventListener('xtrapec-bulk-changed',check);document.addEventListener('visibilitychange',check);return()=>{live=false;window.clearInterval(timer);window.removeEventListener('xtrapec-bulk-changed',check);document.removeEventListener('visibilitychange',check)}},[user?.id,user?.mfa_setup_required,user?.password_change_required,user?.installation_mode])
  useEffect(()=>{if(page==='bulk'&&!bulkEnabled)setPage('dashboard')},[page,bulkEnabled])
  const [searchDestination,setSearchDestination]=useState<SearchDestination|null>(null)
  const nav = useMemo(() => [
    { label: pageTitle(locale,'dashboard'), id: 'dashboard' as Page, icon: LayoutDashboard, area:'workspace' },
    { label: pageTitle(locale,'inbox'), id: 'inbox' as Page, icon: Inbox, area:'workspace' },
    { label: pageTitle(locale,'outbox'), id: 'outbox' as Page, icon: Send, area:'workspace' },
    { label: pageTitle(locale,'drafts'), id:'drafts' as Page, icon:FileText, area:'workspace' },
    { label: pageTitle(locale,'contacts'), id:'contacts' as Page, icon:BookOpen, area:'workspace' },
    { label: pageTitle(locale,'mailboxes'), id:'mailboxes' as Page, icon:AtSign, area:'workspace' },
    ...(bulkEnabled&&boxes.some(b=>b.permissions.bulk_send) ? [{label:pageTitle(locale,'bulk'), id:'bulk' as Page, icon:MailPlus, area:'workspace'}] : []),
    { label: pageTitle(locale,'audit'), id:'audit' as Page, icon:Activity, area:'workspace' },
    ...(user?.role==='admin' ? [
      {label:pageTitle(locale,'users'), id:'users' as Page, icon:UsersRound, area:'management'},
      {label:pageTitle(locale,'admin'), id:'admin' as Page, icon:Settings2, area:'management'},
    ] : []),
    ...(boxes.some(b=>b.permissions.manage) ? [{label:pageTitle(locale,'workflow'), id:'workflow' as Page, icon:Tags, area:'management'}] : []),
    ...(user?.role==='admin'&&user.installation_mode!=='private' ? [{label:pageTitle(locale,'integrations'), id:'integrations' as Page, icon:KeyRound, area:'management'}] : []),
    ...(!preview?[{label:pageTitle(locale,'customization'),id:'customization' as Page,icon:Palette,area:'account'}]:[]),
    {label:pageTitle(locale,'security'),id:'security' as Page,icon:ShieldCheck,area:'account'},
    {label:pageTitle(locale,'settings'),id:'settings' as Page,icon:Settings2,area:'account'},
  ].filter(n=>!preview||n.area!=='account'), [locale,user?.role,user?.installation_mode,boxes,bulkEnabled,personalSignatures,preview])

  useEffect(()=>{
    if(!searchDestination||searchDestination.page!==page)return
    // Retry boundedly while the selected page fetches its configuration.
    const target=searchDestination
    let tries=0
    const attempt=()=>{tries++;if(revealSearchTarget(target,locale)){setSearchDestination(old=>old===target?null:old)}else if(tries>=20){
      if(target.section)revealSearchTarget({...target,label:target.section},locale)
      notify('Impostazione non visibile: seleziona prima la casella, il profilo o la modalità pertinente.')
      setSearchDestination(old=>old===target?null:old)
    }}
    const timer=window.setInterval(attempt,100)
    attempt()
    return()=>window.clearInterval(timer)
  },[searchDestination,page,locale,notify])

  if (initializing) return <div className="boot-screen"><Brand /><span>{tr("Caricamento workspace...")}</span></div>
  if(preview&&!preview.active)return <LocaleProvider locale={locale}><div className="security-setup-screen"><Brand/><ImpersonationBanner preview={preview} onStop={stopPreview}/><Button variant="secondary" onClick={logout}>{tr('Esci')}</Button>{toast&&<ErrorBanner message={toast} onClose={()=>setToast('')}/>}</div></LocaleProvider>
  if (user?.mfa_setup_required) return <LocaleProvider locale={locale}><div className="security-setup-screen"><div className="security-setup-head"><Brand/><Button variant="secondary" onClick={logout}>{tr('Esci')}</Button></div>
    <SecurityFactors user={user} onUser={setUser} notify={notify} firstSetup /><AppFooter/>
    {toast && <ErrorBanner message={toast} onClose={()=>setToast('')}/>}</div></LocaleProvider>
  if(user?.password_change_required)return <LocaleProvider locale={locale}><div className="security-setup-screen"><div className="security-setup-head"><Brand/><Button variant="secondary" onClick={logout}>{tr('Esci')}</Button></div><ForcedPasswordChange onDone={reloadSessionContext}/><AppFooter/>{toast&&<ErrorBanner message={toast} onClose={()=>setToast('')}/>}</div></LocaleProvider>
  if(user?.installation_mode==='pending')return <LocaleProvider locale={locale}><div className="security-setup-screen"><Brand/><InstallationOnboarding onDone={reloadSessionContext} onLogout={logout} notify={notify}/><AppFooter/>{toast&&<ErrorBanner message={toast} onClose={()=>setToast('')}/>}</div></LocaleProvider>
  if (!user) return <LocaleProvider locale={locale}><Login onLogged={u => setUser(u)} notify={notify} onLocale={value=>{setGuestLocale(value);localStorage.setItem('xtrapec-locale',value)}}/>{toast && <ErrorBanner message={toast} onClose={() => setToast('')} />}</LocaleProvider>
  return <LocaleProvider locale={locale}><div className="app-shell">{!preview&&<BrowserPushReminder key={user.id} notify={notify}/>}
    <aside id="app-sidebar" className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}><div className="sidebar-header"><Brand customRevision={brandRevision} /><button className="icon-button mobile-only" onClick={() => setMobileNav(false)} aria-label={tr("Chiudi menu")}><X size={20} /></button></div>
      <SidebarSearch privateMode={user.installation_mode==='private'} pages={nav} admin={user.role==='admin'} personalSignatures={personalSignatures} onSelect={target=>{navigate(target.page);setSearchDestination(target)}}/>
      <div className="sidebar-group"><span className="sidebar-label">{tr("WORKSPACE")}</span>{nav.filter(n=>n.area==='workspace').map(n => <button key={n.id} onClick={() => navigate(n.id)} className={`nav-item ${page === n.id ? 'active' : ''}`}><n.icon size={19} /><span>{n.label}</span>{n.id==='drafts'&&draftCount>0&&<span className="nav-unmanaged-badge" aria-label={tr('Bozze')}>{draftCount}</span>}{n.id==='mailboxes'&&dashboardSummary.total_unmanaged>0&&<span className="nav-unmanaged-badge" aria-label={tr('PEC da gestire')}>{dashboardSummary.total_unmanaged}</span>}{page === n.id && <span className="nav-active-dot" />}</button>)}</div>
      {['management','account'].map(area=>nav.some(n=>n.area===area)&&<div className="sidebar-group" key={area}><span className="sidebar-label">{(area==='management'?translate('management'):tr('Account')).toUpperCase()}</span>{nav.filter(n=>n.area===area).map(n => <button key={n.id} onClick={() => navigate(n.id)} className={`nav-item ${page === n.id ? 'active' : ''}`}><n.icon size={19} /><span>{n.label}</span></button>)}</div>)}
      <div className="sidebar-bottom"><div className="sidebar-user"><div className="avatar">{initials(user.first_name || user.username)}</div><div><strong>{user.first_name ? `${user.first_name} ${user.last_name}` : user.username}</strong><small>{tr(user.role === 'admin' ? 'Amministratore' : 'Utente')}</small></div><button className="icon-button" onClick={logout} title={translate('logout')} aria-label={translate('logout')}><LogOut size={18} /></button></div></div>
    </aside>
    {mobileNav && <div className="mobile-overlay" onClick={() => setMobileNav(false)} />}
    <main className="main-area"><div className={preview?"ui-context-header":"ui-context-header-passive"}>{preview&&<ImpersonationBanner preview={preview} onStop={stopPreview}/>}<header className="topbar"><div className="topbar-left"><button className="icon-button mobile-only" onClick={() => setMobileNav(true)} aria-label={tr("Apri menu")} aria-expanded={mobileNav} aria-controls="app-sidebar"><Menu size={22} /></button><div className="breadcrumb">{tr("XtraPEC ")}<ChevronRight size={14} /> <strong>{pageTitle(locale,page)}</strong></div></div><div className="topbar-right"><div className="mailbox-health-widget"><button className="topbar-env" onClick={()=>setStatusOpen(v=>!v)} aria-expanded={statusOpen} aria-label={tr('Stato caselle PEC')}><span className={mailboxSummary.items.length>0&&mailboxSummary.offline_count===mailboxSummary.items.length?'status-error':mailboxSummary.offline_count>0||mailboxSummary.error_count>0?'status-warning':mailboxSummary.items.some(x=>!x.online)?'status-warning':mailboxSummary.items.length?'':'status-warning'}/><span className="ui-health-count">{mailboxSummary.items.length}<span className="ui-desktop-only ui-health-word"> {tr(mailboxSummary.items.length===1?'casella':'caselle')}</span></span></button>
      {statusOpen&&<div className="mailbox-health-menu"><h3>{tr('Stato connessioni')}</h3>{boxes.filter(b=>b.permissions.read).map(b=><button key={b.id} className="mailbox-health-row" onClick={()=>navigate('mailboxes')}><span className="ui-health-dot" data-status={!b.active||mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.offline?'error':mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.error||!mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.online?'warning':'ok'} aria-hidden="true"/><strong>{b.name}</strong><small>{tr(!b.active?'Disattiva':mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.offline?'Offline':mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.error?'Errore sync':mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.online?'Connessa':'Non verificato')}</small>{mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.last_error&&<span className="health-error-detail">{mailboxSummary.items.find(x=>x.mailbox_id===b.id)?.last_error}</span>}</button>)}{boxes.length===0&&<p>{tr('Nessuna casella configurata')}</p>}{user.role==='admin'&&!preview&&<CompactHealth/>}</div>}</div><NotificationBell preview={!!preview} openMessage={id=>{setDrawerInitialSection(null);setCurrentMessage(id)}} navigateBoxes={()=>navigate('mailboxes')} navigateAdmin={()=>navigate('admin')}/><button className="top-avatar" disabled={!!preview} aria-label={translate('settings')} onClick={() => navigate('settings')}>{initials(user.first_name || user.username)}</button></div></header></div>
      <div className="content">
        {page === 'dashboard' && <Dashboard privateMode={user.installation_mode==='private'} boxes={boxes.filter(b=>b.dashboard_visible!==false)} messages={dashboardMessages} summary={dashboardSummary} totals={dashboardTotals} navigate={navigate} openMessage={id=>{setDrawerInitialSection(null);setCurrentMessage(id)}} />}
        {(page === 'inbox' || page === 'outbox') && <MessageList openAudit={openAudit} previewMode={!!preview} direction={page === 'inbox' ? 'inbound' : 'outbound'} boxes={workspaceBoxes} messages={messages} total={total} busy={loading} selectedBox={selectedBox} setSelectedBox={setSelectedBox} search={search} setSearch={setSearch} state={state} setState={setState} showReceipts={showReceipts} setShowReceipts={setShowReceipts}
          fromDate={fromDate} setFromDate={setFromDate} toDate={toDate} setToDate={setToDate}
          extraFilters={extraFilters} setExtraFilters={setExtraFilters} currentUser={user} offset={offset} setOffset={setOffset} pageSize={messagePageSize} setPageSize={setMessagePageSize} open={(m,section) => {setDrawerInitialSection(section||null);setCurrentMessage(m.id)}} refresh={refresh} compose={()=>void openCompose(null)} startCompose={seed=>void openCompose(seed)} notify={notify} />}
        {page === 'bulk' && bulkEnabled && boxes.some(b=>b.permissions.bulk_send) && <BulkCampaignsPage boxes={boxes} notify={notify}/>}
        {page === 'drafts' && <DraftsPage key={draftRefreshKey} boxes={boxes} notify={notify} edit={(d:DraftRecord) => {void openCompose({draft_id:d.id,mailbox_id:d.mailbox_id,to:d.to.join(', '),cc:d.cc.join(', '),bcc:d.bcc.join(', '),subject:d.subject,body:d.body,body_html:d.body_html??null,forward_message_id:d.forward_message_id||undefined,in_reply_to:d.in_reply_to||undefined,reply_message_id:d.reply_message_id||undefined,reply_mode:d.reply_mode||undefined,signature_id:d.signature_id||undefined,shared_group_id:d.shared_group_id||undefined,can_change_share:d.can_delete,attachments:d.attachments})}}/>}
        {page === 'contacts' && <ContactsPage privateMode={user.installation_mode==='private'} notify={notify} admin={user.role==='admin'} openMessage={id=>{setDrawerInitialSection(null);setCurrentMessage(id)}}/>}
        {page === 'workflow' && boxes.some(b=>b.permissions.manage) && <WorkflowPage preview={!!preview} privateMode={user.installation_mode==='private'} boxes={boxes} notify={notify}/>}
        {page === 'integrations' && user.role === 'admin'&&user.installation_mode!=='private' && <IntegrationsPage boxes={boxes} notify={notify}/>}
        {page === 'mailboxes' && <MailboxesPage boxes={allBoxes} summary={mailboxSummary} user={user} onChanged={()=>{void loadBoxes();void loadDashboard()}} notify={notify} openInbox={id=>{if(workspaceBoxes.some(b=>b.id===id))navigate('inbox',{mailboxId:id});else notify(tr('Casella nascosta: riattiva la visibilità nelle preferenze della casella.'))}} />}
        {page === 'users' && user.role === 'admin' && <UsersAdminPage openAudit={openAudit} notify={notify} self={user} boxes={allBoxes} onChanged={()=>void loadBoxes()}/>}
        {page === 'admin' && user.role==='admin' && <div className="page-stack ui-section-stack"><div className="page-heading"><UiPageTitle page="admin"/><p>{tr('Configurazioni globali della piattaforma.')}</p></div><OperationsAdmin notify={notify}/><UiDisclosure title={tr('Backup e ripristino')}><BackupAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Registro log e syslog')}><LogPolicyAdmin notify={notify}/></UiDisclosure>{user.installation_mode!=='private'&&<UiDisclosure title={tr('Configurazione LDAP')}><IdentityAdmin users={[]} mailboxes={[]} notify={notify} mode="ldap"/></UiDisclosure>}<UiDisclosure title={tr('Permessi composizione')}><CompositionAdmin boxes={boxes} notify={notify} onSaved={refresh} privateMode={user.installation_mode==='private'}/></UiDisclosure><UiDisclosure title={tr('SMTP e notifiche')}><SystemMailAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Notifiche Web Push')}><BrowserPushAdmin notify={notify}/></UiDisclosure>{user.installation_mode!=='private'&&<UiDisclosure title={tr('Invii massivi')}><BulkCampaignSettings notify={notify}/></UiDisclosure>}<UiDisclosure title={tr('Indirizzo IP client')}><ClientIPAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Gateway push Android')}><AndroidGatewayAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Antispam')}><PlatformExtrasAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Durata delle sessioni')}><SessionPolicyAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Policy password')}><PasswordPolicyAdmin notify={notify}/></UiDisclosure><UiDisclosure title={tr('Policy autenticazione forte')}><StrongAuthAdmin privateMode={user.installation_mode==='private'} notify={notify}/></UiDisclosure><UiDisclosure title={tr('Quote e spazio caselle PEC')}><MailboxQuotaDashboard notify={notify}/></UiDisclosure></div>}
        {page === 'audit' && <AuditWorkspace key={auditKey} context={auditContext} boxes={boxes} notify={notify} isAdmin={user.role==='admin'} />}
        {!preview&&page === 'customization' && <div className="ui-section-stack"><BrandCustomization motif={cardMotif} motifReady={cardMotifReady} onMotifChanged={setCardMotif} admin={user.role==='admin'} theme={themeSettings} onThemeChanged={setThemeSettings} revision={brandRevision} onChanged={setBrandRevision} notify={notify}/>{user.role==='admin'&&<UiDisclosure title={tr('Tema e logo globali')}><BrandCustomization admin global theme={themeSettings} onThemeChanged={setThemeSettings} revision={brandRevision} onChanged={setBrandRevision} notify={notify}/></UiDisclosure>}<PersonalSignatures userId={user.id} notify={notify}/><SignatureDefaults boxes={boxes} notify={notify}/></div>}
        {!preview&&page === 'security' && <SecurityPage user={user} onUser={setUser} notify={notify} />}
        {!preview&&page === 'settings' && <SettingsPage user={user} onUser={setUser} notify={notify} />}
        <AppFooter authenticated admin={user.role==='admin'}/>
      </div>
    </main>
    {currentMessage && <MessageDrawer openAudit={openAudit} preview={preview} onStopPreview={stopPreview} key={`${currentMessage}:${drawerInitialSection||""}`} id={currentMessage} initialSection={drawerInitialSection} openRelated={id=>{setDrawerInitialSection(null);setCurrentMessage(id)}} boxes={boxes} onClose={() => setCurrentMessage('')} notify={notify} refresh={refresh} currentUser={user} onCompose={seed=>void openCompose(seed)} />}
    {usesOperatorWorkflow(user.installation_mode)&&manageReply&&<UiInfoDialog compact positive title={tr('Conferma gestione PEC')} description={tr('Risposta accettata dal server SMTP. Vuoi marcare la PEC originale come gestita?')} onClose={()=>setManageReply(null)} confirmLabel={tr('Segna gestita')} onConfirm={()=>{const id=manageReply;setManageReply(null);void post(`/messages/${id}/manage-after-reply`).then(refresh).catch(e=>notify(e.message))}}/>}
    {compose && <Compose privateMode={user.installation_mode==='private'} boxes={boxes} initialBox={selectedBox} seed={composeSeed} onClose={closeCompose} notify={notify} onSent={replyId => {refresh();setDraftRefreshKey(n=>n+1);loadDraftCount();if(replyId&&usesOperatorWorkflow(user.installation_mode))void get<Message>(`/messages/${replyId}`).then(m=>{if(m.workflow_state==='unmanaged'&&boxes.find(b=>b.id===m.mailbox_id)?.permissions.workflow)setManageReply(replyId)}).catch(()=>{})}} />}
    {toast && <ErrorBanner message={toast} onClose={() => setToast('')} />}
  </div></LocaleProvider>
}
