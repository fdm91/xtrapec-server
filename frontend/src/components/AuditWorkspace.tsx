import { UiPageTitle } from './UiPrimitives'
import { Fragment, useCallback, useEffect, useMemo, useState } from 'react'
import { ChevronDown, ChevronUp, Download, RotateCcw, Search } from 'lucide-react'
import { download, api } from '../lib/api'
import { useI18n, useLocale } from '../lib/i18n'
import type { Audit, Mailbox, Paginated } from '../lib/types'
import { Pagination } from './Pagination'
import { PrincipalSearch } from './PrincipalSearch'
import { UiActionBar, UiField, UiPanel, UiDisclosure, UiFilterDialog } from './UiPrimitives'

export type AuditContext={user_id?:string;message_id?:string;label?:string}
type AuditFilters={action:string;user_id:string;message_id:string;start:string;end:string;sender:string;recipient:string;subject:string}
const empty:AuditFilters={action:'',user_id:'',message_id:'',start:'',end:'',sender:'',recipient:'',subject:''}
const eventNames:Record<string,string>={
  "message.replied":"Risposta",
  "message.forwarded":"Inoltro",
  "message.reply_started":"Avvio risposta SMTP",
  "message.reply_submitted":"Risposta accettata dal server SMTP",
  "message.reply_partial":"Risposta SMTP parzialmente accettata",
  "message.reply_unconfirmed":"Esito risposta SMTP incerto",
  "message.reply_all_started":"Avvio risposta a tutti SMTP",
  "message.reply_all_submitted":"Risposta a tutti accettata dal server SMTP",
  "message.reply_all_partial":"Risposta a tutti SMTP parzialmente accettata",
  "message.reply_all_unconfirmed":"Esito risposta a tutti SMTP incerto",
  "message.reply_all_failed":"Risposta a tutti SMTP rifiutata",
  "message.reply_failed":"Risposta SMTP rifiutata",
  "message.forward_failed":"Inoltro SMTP rifiutato",
  "message.smtp_failed":"Invio SMTP rifiutato",
  "message.comment_added":"Commento interno aggiunto",
  "message.sender_feedback":"Regola mittente aggiornata",
  "message.forward_started":"Avvio inoltro SMTP",
  "message.forward_submitted":"Inoltro accettato dal server SMTP",
  "message.forward_partial":"Inoltro SMTP parzialmente accettato",
  "message.forward_unconfirmed":"Esito inoltro SMTP incerto",
  "signature.binding_updated":"Firma obbligatoria aggiornata",
  "signature.default_updated":"Firma predefinita aggiornata",
  "branding.personal_theme_updated":"Modifica tema personale",
  "message.assignment_rejected":"Assegnazione rifiutata",
  "ldap.test_succeeded":"Test LDAP riuscito",
  "ldap.test_failed":"Test LDAP non riuscito",
  "rule.run_preview_completed":"Anteprima regola completata",
  "rule.run_preview_cancelled":"Anteprima regola annullata",
  "rule.run_preview_failed":"Anteprima regola fallita",
  "rule.run_preview_expired":"Anteprima regola scaduta",
  "rule.run_report_downloaded":"Report esecuzione regola scaricato",
  "rule.run_previewed":"Anteprima regola richiesta",
  "rule.run_confirmed":"Esecuzione regola confermata",
  "rule.run_completed":"Esecuzione regola completata",
  "rule.run_cancelled":"Esecuzione regola annullata",
  "rule.run_failed":"Esecuzione regola non riuscita",
  "rule.run_expired":"Esecuzione regola scaduta",
  "message.assignments_changed":"Modifica assegnazioni PEC",
  "message.reply_locked":"Blocco risposta PEC",
  "message.reply_unlocked":"Sblocco risposta PEC",
  "mailbox.permissions_changed":"Modifica permessi casella",
  "signature.created":"Creazione firma",
  "signature.updated":"Modifica firma",
  "signature.deleted":"Eliminazione firma",
  "user.password_changed":"Modifica password",
  "identity.retired":"Eliminazione utente o gruppo",
  "mailbox.initial_sync_completed":"Prima sincronizzazione completata",
  "auth.additional_factor_required":"Richiesta fattore aggiuntivo",
  "auth.ldap_cache_used":"Accesso tramite cache LDAP",
  "auth.login_failed":"Accesso non riuscito",
  "auth.passkey_registered":"Autenticazione · passkey registrazione",
  "auth.passkey_removed":"Autenticazione · passkey rimozione",
  "auth.password_policy_changed":"Modifica policy password",
  "auth.policy_global_changed":"Modifica policy globale MFA",
  "auth.policy_group_changed":"Autenticazione · policy gruppo modifica",
  "auth.policy_user_changed":"Autenticazione · policy utente modifica",
  "auth.second_factor_required":"Richiesta secondo fattore",
  "auth.totp_disabled":"Autenticazione · totp disattivazione",
  "auth.totp_enabled":"Autenticazione · totp attivazione",
  "backup.download":"Backup · download",
  "backup.expired":"Scadenza backup",
  "backup.imported":"Backup · importazione",
  "backup.plan_changed":"Modifica piano backup",
  "backup.plan_created":"Creazione piano backup",
  "backup.remote_created":"Creazione destinazione backup",
  "backup.requested":"Backup · richiesta",
  "backup.restore_prepared":"Preparazione ripristino",
  "backup.restore_requested":"Richiesta ripristino",
  "backup.test_requested":"Backup · test richiesta",
  "branding.logo_reset":"Ripristino logo",
  "branding.logo_updated":"Personalizzazione · logo modifica",
  "branding.theme_updated":"Modifica tema globale",
  "bulk.cancelled":"Annullamento campagna",
  "bulk.reconciled":"Riconciliazione campagna",
  "bulk.report_exported":"Invii massivi · report esportazione",
  "bulk.schedule_started":"Avvio campagna pianificata",
  "composition.bcc_policy":"Modifica policy CCN",
  "contact.created":"Contatto · creazione",
  "contact.deleted":"Contatto · eliminazione",
  "contact.shared_created":"Creazione contatto condiviso",
  "contact.shared_deleted":"Eliminazione contatto condiviso",
  "contact.shared_settings":"Configurazione rubrica condivisa",
  "contact.shared_updated":"Modifica contatto condiviso",
  "contact.updated":"Contatto · modifica",
  "draft.attachment_added":"Aggiunta allegato bozza",
  "draft.attachment_deleted":"Eliminazione allegato bozza",
  "draft.created":"Bozza · creazione",
  "draft.deleted":"Bozza · eliminazione",
  "draft.sent":"Bozza · invio",
  "draft.updated":"Bozza · modifica",
  "group.created":"Gruppo · creazione",
  "group.mailbox_permissions_changed":"Gruppo · casella permessi modifica",
  "group.mailbox_permissions_removed":"Gruppo · casella permessi rimozione",
  "group.member_added":"Aggiunta membro gruppo",
  "group.member_removed":"Rimozione membro gruppo",
  "group.updated":"Gruppo · modifica",
  "installation.mailbox_bound":"Associazione casella personale",
  "installation.mode_selected":"Scelta modalità installazione",
  "integration.download_attachment":"Download allegato tramite API",
  "integration.download_eml":"Integrazione · download eml",
  "integration.manage_requested":"Richiesta gestione tramite API",
  "integration.send_requested":"Richiesta invio tramite API",
  "integration.token_created":"Integrazione · token creazione",
  "integration.token_revoked":"Integrazione · token revoca",
  "label.color_changed":"Modifica colore etichetta",
  "label.created":"Etichetta · creazione",
  "label.deleted":"Etichetta · eliminazione",
  "ldap.settings_changed":"LDAP · impostazioni modifica",
  "ldap.sync_failed":"LDAP · sincronizzazione errore",
  "ldap.synced":"Sincronizzazione LDAP completata",
  "mailbox.connection_test":"Test connessione casella",
  "mailbox.external_archive_configured":"Configurazione archivio esterno",
  "mailbox.external_archive_folder_added":"Aggiunta cartella archivio esterno",
  "mailbox.external_archive_updated":"Modifica archivio esterno",
  "mailbox.folder_added":"Aggiunta cartella IMAP",
  "mailbox.folder_enabled":"Attivazione cartella IMAP",
  "mailbox.folder_initial_completed":"Prima importazione cartella completata",
  "mailbox.folder_labels_reconciled":"Riconciliazione etichette cartella",
  "mailbox.folder_revalidated":"Verifica cartella IMAP",
  "mailbox.folder_snapshot":"Snapshot cartella IMAP",
  "mailbox.initial_sync_snapshot":"Casella PEC · iniziale sincronizzazione snapshot",
  "mailbox.permissions_removed":"Casella PEC · permessi rimozione",
  "mailbox.quota_refresh_requested":"Richiesta aggiornamento quota",
  "mailbox.sync_requested":"Casella PEC · sincronizzazione richiesta",
  "mailbox.uidvalidity_changed":"Casella PEC · uidvalidity modifica",
  "message.claimed":"Presa in carico PEC",
  "message.download_attachment":"Download allegato PEC",
  "message.download_attachments_zip":"Download ZIP allegati",
  "message.download_eml":"PEC · download eml",
  "message.download_eml_zip":"PEC · download eml zip",
  "message.download_receipt":"Download ricevuta PEC",
  "message.folder_duplicate_linked":"Associazione PEC duplicata nella cartella",
  "message.folder_ingested":"Importazione PEC da cartella",
  "message.ingested":"Importazione PEC",
  "message.initial_auto_managed":"Gestione automatica PEC storica",
  "message.label_added":"Aggiunta etichetta PEC",
  "message.label_removed":"Rimozione etichetta PEC",
  "message.pst_imported":"PEC · pst importazione",
  "message.reply_force_unlocked":"Sblocco amministrativo risposta",
  "message.reputation_classified":"Classificazione reputazione mittente",
  "message.rule_applied":"Applicazione regola PEC",
  "message.send_started":"Avvio invio PEC",
  "message.smtp_submitted":"PEC accettata dal server SMTP",
  "message.smtp_unconfirmed":"Esito invio SMTP incerto",
  "message.state_changed":"Modifica stato PEC",
  "notification.read_all":"Lettura di tutte le notifiche",
  "pec.receipt_integrity_checked":"Verifica integrità ricevuta",
  "pec.receipt_observed":"Acquisizione ricevuta",
  "pec.receipt_reconciled":"Riconciliazione ricevuta",
  "platform_extras.settings_changed":"Modifica impostazioni piattaforma",
  "push.prompt_dismissed":"Avviso attivazione push ignorato",
  "push.settings_changed":"Push · impostazioni modifica",
  "push.subscribed":"Attivazione notifiche browser",
  "push.unsubscribed":"Disattivazione notifiche browser",
  "role.deleted":"Eliminazione ruolo",
  "rule.created":"Regola · creazione",
  "rule.deleted":"Regola · eliminazione",
  "rule.updated":"Regola · modifica",
  "security.client_ip_settings":"Configurazione indirizzo IP client",
  "signature.policy":"Modifica policy firme",
  "system_mail.settings_changed":"Email di sistema · impostazioni modifica",
  "system_mail.test_failed":"Email di sistema · test errore",
  "system_mail.test_sent":"Email di sistema · test invio",
  "user.email_preferences":"Modifica preferenze email",
  "user.ldap_cache_revoked":"Utente · ldap cache revoca",
  "user.mailbox_email_preferences":"Modifica notifiche per casella",
  "user.mailbox_view_preferences":"Modifica visibilità caselle",
  "user.notification_preferences":"Modifica preferenze notifiche",
  "user.push_preference":"Modifica preferenze push",

  'auth.recovery_requested':'Richiesta recupero account','auth.password_recovered':'Password recuperata','auth.mfa_recovered':'MFA recuperata','auth.admin_password_reset':'Reset password amministrativo','auth.admin_mfa_reset':'Reset MFA amministrativo','auth.admin_action_verified':'Verifica amministrativa riuscita','auth.admin_action_failed':'Verifica amministrativa fallita',
  'audit.log_policy_changed':'Modifica policy log','audit.retention_expired':'Scadenza log audit','notification.dismiss':'Rimozione notifica','notification.dismiss_all':'Rimozione notifiche',
  'auth.impersonation_started':'Impersonificazione avviata','auth.impersonation_stopped':'Impersonificazione terminata','auth.impersonation_failed':'Verifica impersonificazione fallita',
  'auth.login':'Accesso','auth.logout':'Disconnessione','auth.session_revoked':'Revoca sessione','auth.sessions_revoked':'Revoca altre sessioni','auth.session_policy_changed':'Modifica policy sessioni','message.read':'Lettura PEC',
  'message.download':'Download PEC','attachment.download':'Download allegato',
  'message.workflow_changed':'Cambio stato','message.assigned':'Assegnazione',
  'mailbox.created':'Creazione casella','mailbox.updated':'Modifica casella',
  'user.created':'Creazione utente','user.updated':'Modifica utente','user.preferences':'Modifica preferenze',
  'bulk.created':'Creazione campagna','bulk.started':'Avvio campagna',
  'bulk.paused':'Pausa campagna','bulk.settings_changed':'Impostazioni campagne',
}
const day=(value:string, end=false)=>value?new Date(`${value}T${end?'23:59:59':'00:00:00'}`).toISOString():''
const formatDate=(value:string,locale:'it'|'en')=>new Intl.DateTimeFormat(locale==='it'?'it-IT':'en-GB',{dateStyle:'short',timeStyle:'short'}).format(new Date(value))

export function auditEventLabel(action:string,tr:(s:string)=>string){return eventNames[action]?tr(eventNames[action]):tr('Evento registrato')+' · '+action.replace(/[._]/g,' ')}

export function AuditWorkspace({boxes,isAdmin,notify,context}:{boxes:Mailbox[];isAdmin:boolean;notify:(msg:string)=>void;context?:AuditContext}){
  const initial={...empty,user_id:isAdmin?context?.user_id||'':'',message_id:context?.message_id||''}
  const tr=useI18n(),locale=useLocale()
  const [draft,setDraft]=useState<AuditFilters>(initial)
  const [applied,setApplied]=useState<AuditFilters>(initial)
  const [selectedBoxes,setSelectedBoxes]=useState<string[]>([])
  const [appliedBoxes,setAppliedBoxes]=useState<string[]>([])
  const [operatorName,setOperatorName]=useState(context?.label||context?.user_id||'')
  const [items,setItems]=useState<Audit[]>([])
  const [total,setTotal]=useState(0)
  const [offset,setOffset]=useState(0)
  const [limit,setLimit]=useState(20)
  const [selected,setSelected]=useState<string|null>(null)
  const [busy,setBusy]=useState(false)
  const [revision,setRevision]=useState(0)
  const update=(key:keyof AuditFilters,value:string)=>setDraft(current=>({...current,[key]:value}))
  const query=useMemo(()=>{
    const params=new URLSearchParams()
    for(const [key,value] of Object.entries({...applied,start:day(applied.start),end:day(applied.end,true)})){
      if(value)params.append(key,value)
    }
    appliedBoxes.forEach(id=>params.append('mailbox_ids',id))
    return params
  },[applied,appliedBoxes])
  const reload=useCallback(async(signal:AbortSignal)=>{
    setBusy(true)
    try{
      const args=new URLSearchParams(query)
      args.set('offset',String(offset));args.set('limit',String(limit))
      const data=await api<Paginated<Audit>>(`/audit?${args.toString()}`,{signal})
      if(!signal.aborted){setItems(data.items);setTotal(data.total)}
    }catch(e){if(!signal.aborted)notify(e instanceof Error?e.message:tr('Impossibile caricare il registro audit'))}
    finally{if(!signal.aborted)setBusy(false)}
  },[query,offset,limit,revision,notify,tr])
  useEffect(()=>{const controller=new AbortController();void reload(controller.signal);return()=>controller.abort()},[reload])
  const apply=()=>{setApplied({...draft});setAppliedBoxes([...selectedBoxes]);setOffset(0);setSelected(null)}
  const clear=()=>{setDraft({...empty});setApplied({...empty});setSelectedBoxes([]);setAppliedBoxes([]);setOperatorName('');setOffset(0);setSelected(null)}
  const focusContext=(key:'user_id'|'message_id',value:string,label?:string)=>{
    const filters={...applied,[key]:value}
    setDraft(filters);setApplied(filters);setSelectedBoxes([...appliedBoxes]);setOffset(0);setSelected(null)
    if(key==='user_id')setOperatorName(label||value)
  }
  const exportFiltered=async()=>{
    try{await download(`/audit/export.csv?${query.toString()}`,'xtrapec-audit-filtrato.csv')}
    catch(e){notify(e instanceof Error?e.message:tr('Esportazione audit non riuscita'))}
  }
  const count=Object.values(applied).filter(Boolean).length+(appliedBoxes.length?1:0)
  return <div className="page-stack ui-section-stack">
    <div className="page-heading">
      <UiPageTitle page="audit"/><p>{tr('Consulta, filtra ed esporta le operazioni registrate.')}</p></div>
    <UiPanel title={tr('Ricerca eventi')} description={tr('Imposta i filtri e premi Cerca. I risultati non cambiano mentre compili i campi.')}>
      {(applied.user_id||applied.message_id)&&<div className="ui-help-text">{applied.user_id&&<p>{tr('Operatore')}: {operatorName||applied.user_id}</p>}{applied.message_id&&<p>{tr('ID messaggio')}: {applied.message_id}</p>}</div>}
      <UiFilterDialog title={`${tr('Filtri')} · ${count}`} className="ui-filter-group">
      <div className="ui-audit-filter-grid">
        <UiField title={tr('Dalla data')}><input type="date" value={draft.start} max={draft.end||undefined} onChange={e=>update('start',e.target.value)}/></UiField>
        <UiField title={tr('Alla data')}><input type="date" value={draft.end} min={draft.start||undefined} onChange={e=>update('end',e.target.value)}/></UiField>
        <UiField title={tr('Tipo evento')}><input value={draft.action} placeholder={tr('Es. message.read')} onChange={e=>update('action',e.target.value)}/></UiField>
      </div>
      <UiDisclosure title={tr('Filtri avanzati')}>
        <div className="ui-audit-filter-grid">
          <UiField title={tr('Mittente')}><input value={draft.sender} onChange={e=>update('sender',e.target.value)}/></UiField>
          <UiField title={tr('Destinatario')}><input value={draft.recipient} onChange={e=>update('recipient',e.target.value)}/></UiField>
          <UiField title={tr('Oggetto')}><input value={draft.subject} onChange={e=>update('subject',e.target.value)}/></UiField>
          <UiField title={tr('ID messaggio')}><input value={draft.message_id} onChange={e=>update('message_id',e.target.value)}/></UiField>
          {isAdmin&&<div className="ui-field"><span>{tr('Operatore')}</span>
            <PrincipalSearch kind="user" onSelect={p=>{update('user_id',p.id);setOperatorName(p.name)}}/>
            {draft.user_id&&<button type="button" className="btn btn-quiet btn-sm" onClick={()=>{update('user_id','');setOperatorName('')}}>{tr('Rimuovi')}: {operatorName}</button>}
          </div>}
        </div>
        <div className="ui-field"><span>{tr('Caselle da includere')}</span>
          <p className="ui-help-text">{tr('Nessuna casella selezionata significa tutte le caselle autorizzate.')}</p>
          <div className="ui-audit-mailboxes">{boxes.map(box=><label className="ui-checkline" key={box.id}>
            <input type="checkbox" checked={selectedBoxes.includes(box.id)} onChange={e=>setSelectedBoxes(current=>e.target.checked?[...current,box.id]:current.filter(id=>id!==box.id))}/>{box.name}
          </label>)}</div>
        </div>
      </UiDisclosure>
      <UiActionBar>
        <button className="btn btn-secondary" type="button" onClick={clear}><RotateCcw size={16}/>{tr('Azzera filtri')}</button>
        <button className="btn btn-primary" type="button" onClick={apply}><Search size={16}/>{tr('Cerca')}</button>
      </UiActionBar>
      </UiFilterDialog>
    </UiPanel>
    <UiPanel title={tr('Eventi registrati')} description={`${total} ${tr('eventi trovati')}${count?' · '+count+' '+tr('filtri attivi'):''}`}
      actions={<><button className="btn btn-secondary" onClick={()=>setRevision(v=>v+1)} disabled={busy}>{tr('Aggiorna')}</button>
        <button className="btn btn-secondary" onClick={()=>void exportFiltered()}><Download size={16}/>{tr('Esporta CSV')}</button></>}>
      <div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row">
        <th role="columnheader" scope="col">{tr('Data e ora')}</th><th role="columnheader" scope="col">{tr('Evento')}</th><th role="columnheader" scope="col">{tr('Operatore')}</th><th role="columnheader" scope="col">{tr('Casella')}</th><th role="columnheader" scope="col">{tr('Dettaglio')}</th>
      </tr></thead><tbody role="rowgroup">{items.map(item=><Fragment key={item.id}><tr role="row">
        <td className="date-cell" role="cell" data-mobile-cell="primary" data-label={tr('Data e ora')}>{formatDate(item.at,locale)}</td>
        <td role="cell" data-mobile-cell="field" data-label={tr('Evento')}><strong>{auditEventLabel(item.action,tr)}</strong><small className="ui-help-text ui-event-code">{item.action}</small></td>
        <td role="cell" data-mobile-cell="field" data-label={tr('Operatore')}>{item.actor_email||(item.actor_user_id?tr('Email storica non disponibile'):tr('Sistema'))}{typeof item.details?.impersonated_username==='string'&&<small className="ui-help-text ui-event-code">{tr('Utente impersonato')}: {item.details.impersonated_username}</small>}{typeof item.details?.target_username==='string'&&item.action==='auth.impersonation_started'&&<small className="ui-help-text ui-event-code">{tr('Utente impersonato')}: {item.details.target_username}</small>}</td>
        <td role="cell" data-mobile-cell="field" data-label={tr('Casella')}>{boxes.find(box=>box.id===item.mailbox_id)?.name||'—'}</td>
        <td role="cell" data-mobile-cell="action" data-label={tr('Dettaglio')}><button className="btn btn-secondary btn-sm" type="button" aria-expanded={selected===item.id}
          onClick={()=>setSelected(v=>v===item.id?null:item.id)}>{tr('Dettagli')}{selected===item.id?<ChevronUp size={15}/>:<ChevronDown size={15}/>}</button></td>
      </tr>{selected===item.id&&<tr role="row"><td colSpan={5} role="cell" data-mobile-cell="detail"><div className="ui-audit-details">
          <dl><div><dt>{tr('ID evento')}</dt><dd className="monospaced">{item.id}</dd></div>
            <div><dt>{tr('Indirizzo IP')}</dt><dd>{item.ip||'—'}</dd></div>
            <div><dt>{tr('ID messaggio')}</dt><dd className="monospaced">{item.message_id||'—'}</dd></div>
            <div><dt>{tr('ID casella')}</dt><dd className="monospaced">{item.mailbox_id||'—'}</dd></div></dl>
          <UiActionBar>{isAdmin&&item.actor_user_id&&<button className="btn btn-secondary btn-sm" onClick={()=>focusContext('user_id',item.actor_user_id!,item.actor_email||item.actor_username||undefined)}>{tr('Audit utente')}</button>}
          {item.message_id&&<button className="btn btn-secondary btn-sm" onClick={()=>focusContext('message_id',item.message_id!)}>{tr('Audit PEC')}</button>}</UiActionBar>
          <strong>{tr('Dati evento')}</strong>
          <dl className="ui-audit-attributes">{Object.entries(item.details||{}).map(([key,value])=><div key={key}>
            <dt>{key}</dt><dd>{typeof value==='string'?value:JSON.stringify(value)}</dd></div>)}</dl>
        </div></td></tr>}</Fragment>)}</tbody></table></div>
      {items.length===0&&<p className="ui-help-text">{busy?tr('Caricamento...'):tr('Nessun evento per i filtri selezionati.')}</p>}
      <Pagination total={total} offset={offset} pageSize={limit} onChange={setOffset} onPageSizeChange={setLimit}/>
    </UiPanel>
  </div>
}
