import { useCallback, useEffect, useState } from 'react'
import { get, patch, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { User } from '../lib/types'
import { UiActionBar, UiPanel, UiResponsiveDisclosure } from './UiPrimitives'

type EmailFlags={new_mail:boolean;assigned:boolean;sync_errors:boolean;quota_alerts:boolean}
type MailboxEmailFlags={mailbox_id:string;name:string;mode:string;can_manage:boolean;new_mail:boolean;assigned:boolean;push_enabled:boolean;in_app_enabled:boolean;sync_errors:boolean;quota_alerts:boolean;notify_new_mail:boolean;notify_assigned:boolean;notify_sync_errors:boolean;notify_quota_alerts:boolean}
type EmailSettings={global:EmailFlags;mailboxes:MailboxEmailFlags[];platform_enabled:boolean;platform_channels:EmailFlags}

export function NotificationPreferences({user,onUser,notify}:{user:User;onUser:(u:User)=>void;notify:(msg:string)=>void}){
  const tr=useI18n()
  const [inApp,setInApp]=useState({notify_new_mail:user.notify_new_mail!==false,notify_errors:user.notify_errors!==false})
  const [email,setEmail]=useState<EmailSettings|null>(null)
  const [pending,setPending]=useState(false)
  const [enabled,setEnabled]=useState(true)
  useEffect(()=>{void get<{push_enabled:boolean}>('/installation/preferences').then(v=>setEnabled(v.push_enabled)).catch(()=>{})},[])
  const load=useCallback(()=>get<EmailSettings>('/notifications/email-preferences').then(v=>setEmail({...v,mailboxes:v.mailboxes.map(r=>({...r,notify_new_mail:r.notify_new_mail&&r.push_enabled&&r.in_app_enabled,notify_assigned:r.notify_assigned&&r.push_enabled&&r.in_app_enabled,notify_sync_errors:r.notify_sync_errors&&r.push_enabled&&r.in_app_enabled,notify_quota_alerts:r.notify_quota_alerts&&r.push_enabled&&r.in_app_enabled}))}))
    .catch(e=>notify(e instanceof Error?e.message:tr('Impossibile caricare le preferenze email'))),[notify,tr])
  useEffect(()=>{void load()},[load])
  const saveInApp=async()=>{setPending(true);try{
    await put('/installation/preferences',{push_enabled:enabled})
    await patch('/notifications/preferences',inApp)
    onUser({...user,...inApp});await load()
    notify(tr('Notifiche aggiornate'))
  }catch(e){notify(e instanceof Error?e.message:tr('Salvataggio notifiche fallito'))}finally{setPending(false)}}
  const saveEmail=async()=>{if(!email)return;setPending(true);try{
    await put('/notifications/email-preferences',email.global)
    await load();notify(tr('Preferenze email salvate'))
  }catch(e){notify(e instanceof Error?e.message:tr('Salvataggio notifiche fallito'))}finally{setPending(false)}}
  const saveMailbox=async(row:MailboxEmailFlags)=>{setPending(true);try{
    await put(`/notifications/email-preferences/mailboxes/${row.mailbox_id}`,{new_mail:row.new_mail,assigned:row.assigned,push_enabled:true,in_app_enabled:true,notify_new_mail:row.notify_new_mail,notify_assigned:row.notify_assigned,notify_sync_errors:row.notify_sync_errors,notify_quota_alerts:row.notify_quota_alerts,sync_errors:row.sync_errors,quota_alerts:row.quota_alerts})
    await load();notify(tr('Preferenze casella salvate'))
  }catch(e){notify(e instanceof Error?e.message:tr('Salvataggio notifiche fallito'))}finally{setPending(false)}}
  const emailKeys = ([['new_mail','Email per nuove PEC'],['assigned','Email per assegnazioni'],
    ['sync_errors','Email per errori di sincronizzazione'],['quota_alerts','Email per quota oltre soglia']] as const)
  return <div className="ui-section-stack">
    <UiPanel embedded title={tr('Notifiche')}>
      <div className="ui-pref-checks">
        <label className="ui-checkline"><input type="checkbox" checked={enabled} onChange={e=>setEnabled(e.target.checked)}/>{tr('Ricevi notifiche nel portale e Web Push')}</label>
        <label className="ui-checkline"><input type="checkbox" disabled={!enabled} checked={inApp.notify_new_mail} onChange={e=>setInApp(v=>({...v,notify_new_mail:e.target.checked}))}/>{tr(user.installation_mode==='private'?'Nuove PEC':'Nuove PEC e assegnazioni')}</label>
        <label className="ui-checkline"><input type="checkbox" disabled={!enabled} checked={inApp.notify_errors} onChange={e=>setInApp(v=>({...v,notify_errors:e.target.checked}))}/>{tr('Errori sincronizzazione')}</label>
      </div><UiActionBar><button className="btn btn-primary" disabled={pending} onClick={()=>void saveInApp()}>{tr('Salva notifiche')}</button></UiActionBar>
    </UiPanel>
    <UiPanel embedded title={tr('Email')}>
      {!email?<p className="ui-help-text">{tr('Caricamento preferenze...')}</p>:<>
        {!email.platform_enabled&&<p className="ui-help-text" role="status">{tr('Invio email non attivo sulla piattaforma')}</p>}
        <div className="ui-pref-checks">
          {emailKeys.filter(([key])=>(user.installation_mode!=='private'||key!=='assigned')&&(!['sync_errors','quota_alerts'].includes(key)||user.role==='admin'||email.mailboxes.some(r=>r.can_manage))).map(([key,label])=><label className="ui-checkline" key={key}>
            <input type="checkbox" checked={email.global[key]} onChange={e=>setEmail(v=>v?{...v,global:{...v.global,[key]:e.target.checked}}:v)}/>{tr(label)}
            {!email.platform_channels[key]&&<small className="ui-help-text">{tr('Disabilitato globalmente')}</small>}
          </label>)}
        </div>
        <UiActionBar><button className="btn btn-primary" disabled={pending} onClick={()=>void saveEmail()}>{tr('Salva preferenze email')}</button></UiActionBar>
      </>}
    </UiPanel>
    <UiPanel embedded>
      {email&&<UiResponsiveDisclosure title={tr('Notifiche per casella PEC')}><h3 className="ui-section-heading ui-desktop-only">{tr('Notifiche per casella PEC')}</h3>
        {email.mailboxes.length===0?<p className="ui-help-text">{tr('Nessuna casella autorizzata')}</p>:
          <div className="ui-mailbox-pref-grid">
            {email.mailboxes.map(row=><section className="ui-permissions-box" key={row.mailbox_id}>
              <h4>{row.name}</h4>
              <div className="ui-notify-matrix" role="group" aria-label={row.name}>
                <span className="ui-help-text">{tr('Evento')}</span><strong>{tr('Email')}</strong><strong>{tr('Notifiche')}</strong>
                {([['new_mail','Nuove PEC'],['assigned','Assegnazioni'],['sync_errors','Errori di sincronizzazione'],['quota_alerts','Quota oltre soglia']] as const).filter(([key])=>user.installation_mode!=='private'||key!=='assigned').map(([key,label])=>{
                  const nkey=`notify_${key}` as const,mailAllowed=(key!=='sync_errors'&&key!=='quota_alerts')||row.can_manage||user.role==='admin',notificationAllowed=enabled&&(key==='new_mail'||key==='assigned'?inApp.notify_new_mail:inApp.notify_errors)
                  const change=(k:keyof MailboxEmailFlags,checked:boolean)=>setEmail(v=>v?{...v,mailboxes:v.mailboxes.map(r=>r.mailbox_id===row.mailbox_id?{...r,[k]:checked}:r)}:v)
                  return <div className="ui-notify-matrix-row" key={key}><span>{tr(label)}</span><label className="ui-checkline ui-checkline-plain"><input type="checkbox" aria-label={`${row.name} ${tr(label)} ${tr('Email')}`} disabled={pending||!mailAllowed||!email.global[key]} checked={mailAllowed&&email.global[key]&&row[key]} onChange={e=>change(key,e.target.checked)}/></label><label className="ui-checkline ui-checkline-plain"><input type="checkbox" aria-label={`${row.name} ${tr(label)} ${tr('Notifiche')}`} disabled={pending||!notificationAllowed} checked={notificationAllowed&&row[nkey]} onChange={e=>change(nkey,e.target.checked)}/></label></div>
                })}
              </div><div className="ui-action-bar"><button className="btn btn-secondary btn-sm" disabled={pending} onClick={()=>void saveMailbox(row)}>{tr('Salva casella')}</button></div>
            </section>)}
          </div>}</UiResponsiveDisclosure>
      }
    </UiPanel>
  </div>
}
