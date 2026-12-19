import type { AuditContext } from './AuditWorkspace'
import {AdminStepUp,verifiedMutation,type AdminAction} from './AdminStepUp'
import {AdminRecoveryDialog} from './AccountRecovery'
import { ImpersonationDialog } from './Impersonation'
import { UiSearchInput } from './UiPrimitives'
import { UiPageTitle } from './UiPrimitives'
import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { MfaPolicyDialog } from './StrongAuthAdmin'
import { Plus, X, ShieldCheck, KeyRound } from 'lucide-react'
import { get, patch, post } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { IdentityProfile, Mailbox, Paginated, User } from '../lib/types'
import { RetirementDialog } from './RetirementDialog'
import { GroupsAdmin } from './GroupsAdmin'
import { Pagination } from './Pagination'
import { UiActionBar, UiActionMenu, UiField, UiPanel, UiFilterDialog, useDialogFocus } from './UiPrimitives'
import { UserPermissionsModal } from './UserPermissionsModal'
import { IdentityProfileFields, emptyProfile } from './IdentityProfileFields'
import { MailboxRolesAdmin } from './MailboxRolesAdmin'

type EditUser={username:string;email:string;first_name:string;last_name:string;role:User['role'];active:boolean;profile:IdentityProfile}
type AuthPolicy={effective_policy:string;global_policy:string;user_policy:string;admin_floor:boolean;groups:{name:string;policy:string}[]}
const newUser=()=>({first_name:'',last_name:'',username:'',email:'',password:'',private_mailbox_id:'',profile:emptyProfile()})

export function UsersAdminPage({notify,self,boxes,onChanged,openAudit}:{openAudit?:(context:AuditContext)=>void;onChanged?:()=>void;notify:(message:string)=>void;self:User;boxes:Mailbox[]}){
  const privateMode=self.installation_mode==='private'
  const [recovery,setRecovery]=useState<{user:User;kind:'password'|'mfa';proof:string}|null>(null)
  const [retiring,setRetiring]=useState<{user:User;proof:string}|null>(null)
  const [pendingAction,setPendingAction]=useState<{user:User;action:AdminAction}|null>(null)
  const [impersonating,setImpersonating]=useState<User|null>(null)
  const tr=useI18n()
  const [users,setUsers]=useState<User[]>([])
  const [total,setTotal]=useState(0)
  const [offset,setOffset]=useState(0)
  const [limit,setLimit]=useState(20)
  const [query,setQuery]=useState('')
  const [includeInactive,setIncludeInactive]=useState(false)
  const [roleFilter,setRoleFilter]=useState(''),[boxFilter,setBoxFilter]=useState(''),[permissionFilter,setPermissionFilter]=useState(''),[mfaFilter,setMfaFilter]=useState(''),[mfaTarget,setMfaTarget]=useState<User|null>(null)
  const [adding,setAdding]=useState(false)
  const [form,setForm]=useState(newUser)
  const [editUser,setEditUser]=useState<User|null>(null)
  const [editForm,setEditForm]=useState<EditUser|null>(null)
  const [policy,setPolicy]=useState<AuthPolicy|null>(null)
  const [permissionsUser,setPermissionsUser]=useState<User|null>(null)
  const [busy,setBusy]=useState(false)
  const load=useCallback(async()=>{
    try{const data=await get<Paginated<User>>(`/users?paginated=true&offset=${offset}&limit=${limit}&q=${encodeURIComponent(query)}&include_inactive=${includeInactive}${roleFilter?`&role_filter=${roleFilter}`:''}${boxFilter?`&mailbox_id=${boxFilter}`:''}${permissionFilter?`&permission=${permissionFilter}`:''}${mfaFilter?`&mfa_filter=${mfaFilter}`:''}`);setUsers(data.items);setTotal(data.total)}
    catch(e){notify(e instanceof Error?e.message:tr('Impossibile leggere gli utenti'))}
  },[offset,limit,query,includeInactive,roleFilter,boxFilter,permissionFilter,mfaFilter,notify,tr])
  useEffect(()=>{void load()},[load])
  useEffect(()=>{if(adding||editUser||permissionsUser||retiring||impersonating||recovery||pendingAction||mfaTarget||busy)return;const timer=window.setInterval(()=>{if(!document.hidden)void load()},30000);return()=>window.clearInterval(timer)},[load,adding,editUser,permissionsUser,retiring,impersonating,recovery,pendingAction,mfaTarget,busy])
  const create=async(e:FormEvent)=>{e.preventDefault();setBusy(true);try{
    await post('/users',{...form,private_mailbox_id:privateMode?form.private_mailbox_id:null});onChanged?.();setAdding(false);setForm(newUser());notify(tr('Utente creato'));await load()
  }catch(error){notify(error instanceof Error?error.message:tr('Errore creazione utente'))}finally{setBusy(false)}}
  const startEdit=(user:User)=>{
    setEditUser(user)
    setEditForm({username:user.username,email:user.email,first_name:user.first_name,last_name:user.last_name,role:user.role==='admin'?'admin':'operator',active:user.active,profile:{...emptyProfile(),...user.profile}})
    setPolicy(null)
    void get<AuthPolicy>(`/auth/policies/users/${user.id}/effective`).then(setPolicy)
      .catch(error=>notify(error instanceof Error?error.message:tr('Impossibile leggere la policy MFA')))
  }
  const closeEdit=()=>{setEditUser(null);setEditForm(null);setPolicy(null)}
  const editDialogRef=useDialogFocus<HTMLElement>(Boolean(editUser&&editForm),closeEdit,busy)
  const update=async(id:string,data:Partial<EditUser>)=>{setBusy(true);try{
    await patch(`/users/${id}`,data);notify(tr('Utente aggiornato'));closeEdit();await load()
  }catch(error){notify(error instanceof Error?error.message:tr('Modifica utente fallita'))}finally{setBusy(false)}}
  const toggle=async(user:User)=>{
    if(user.active){setPendingAction({user,action:'deactivate'});return}
    if(window.confirm(tr('Riattivare questo utente?')))await update(user.id,{active:true})
  }
  const afterVerify=async(proof:string)=>{
    if(!pendingAction)return;const {user,action}=pendingAction
    if(action==='retire'){setRetiring({user,proof});return}
    if(action==='reset-password'||action==='reset-mfa'){setRecovery({user,kind:action==='reset-password'?'password':'mfa',proof});return}
    if(!window.confirm(tr('Disattivare questo utente? Le sessioni attive non saranno più autorizzate.')))return
    await verifiedMutation(`/users/${user.id}`,'PATCH',{active:false},proof);notify(tr('Utente aggiornato'));await load()
  }
  const revokeCache=async(user:User)=>{if(!window.confirm(tr('Revocare la cache LDAP e le sessioni di questo utente?')))return;setBusy(true);try{await post(`/users/${user.id}/revoke-ldap-cache`);notify(tr('Cache LDAP revocata'));await load()}catch(e){notify(String(e))}finally{setBusy(false)}}
  const save=async(e:FormEvent)=>{e.preventDefault();if(!editUser||!editForm)return
    const payload:Partial<EditUser>=editUser.account_source==='ldap'?{role:editForm.role}:{...editForm}
    // Preserve legacy global read-only ceilings unless the admin explicitly changes role.
    if(editUser.role==='readonly'||editUser.role==='manager'){
      if(editForm.role==='operator'&&!window.confirm(tr('Convertire il ruolo globale precedente in Utente? Verifica prima i permessi delle singole caselle.'))){delete payload.role}
    }
    delete payload.active
    if(privateMode)delete payload.role
    await update(editUser.id,payload)
  }
  const policyLabel=(mode:string)=>tr(({
    optional:'Facoltativa',any:'TOTP o passkey richiesti',totp:'TOTP obbligatorio',
    passkey:'Passkey obbligatoria',both:'TOTP e passkey obbligatori'
  } as Record<string,string>)[mode]||'Policy non disponibile')
  return <div className="page-stack ui-section-stack">
    <div className="page-heading split-heading"><div><UiPageTitle page="users"/></div>
      <button type="button" className="btn btn-primary" onClick={()=>setAdding(v=>!v)}><Plus size={17}/>{tr('Nuovo utente')}</button></div>
    {adding&&<UiPanel title={tr('Crea utente locale')}>
      <form className="ui-fieldset" onSubmit={e=>void create(e)}>
        <div className="ui-grid-two">
          {(['first_name','last_name','username','email','password'] as const).map(key=><UiField key={key} title={tr({first_name:'Nome',last_name:'Cognome',username:'Username',email:'Email',password:'Password temporanea'}[key])}>
            <input required minLength={key==='password'?10:undefined} type={key==='password'?'password':key==='email'?'email':'text'} autoComplete={key==='password'?'new-password':'off'} value={form[key]} onChange={e=>setForm(v=>({...v,[key]:e.target.value}))}/>
          </UiField>)}
        {privateMode&&<UiField title={tr('Casella PEC personale')}><select required value={form.private_mailbox_id} onChange={e=>setForm(v=>({...v,private_mailbox_id:e.target.value}))}><option value="">{tr('Seleziona casella PEC')}</option>{boxes.filter(b=>b.active&&!b.private_owner_id).map(b=><option key={b.id} value={b.id}>{b.name} · {b.email_address}</option>)}</select></UiField>}</div><p className="ui-help-text">{tr('L’utente dovrà scegliere una nuova password al primo accesso.')}</p><IdentityProfileFields value={form.profile} onChange={profile=>setForm(v=>({...v,profile}))}/><UiActionBar><button type="button" className="btn btn-secondary" onClick={()=>setAdding(false)}>{tr('Annulla')}</button>
          <button type="submit" className="btn btn-primary" disabled={busy}>{tr('Crea utente')}</button></UiActionBar>
      </form>
    </UiPanel>}
    <UiPanel title={tr('Elenco utenti')} description={`${total} ${tr('utenti trovati')}`}><UiFilterDialog title={`${tr('Filtri')} · ${[query,roleFilter,boxFilter,permissionFilter,mfaFilter,includeInactive?1:0].filter(Boolean).length}`}>
      <label className="ui-checkline ui-checkline-plain"><input type="checkbox" checked={includeInactive} onChange={e=>{setIncludeInactive(e.target.checked);setOffset(0)}}/>{tr('Mostra utenti disattivati')}</label><div className="ui-grid-two"><UiField title={tr('Cerca utenti')}>
        <UiSearchInput value={query} onChange={e=>{setQuery(e.target.value);setOffset(0)}} placeholder={tr('Nome, username o email')}/>
      </UiField><UiField title={tr('Ruolo globale')}><select value={roleFilter} onChange={e=>{setRoleFilter(e.target.value);setOffset(0)}}><option value="">{tr('Tutti')}</option><option value="admin">{tr('Amministratori')}</option><option value="manager">{tr('Manager PEC')}</option><option value="operator">{tr('Utente')}</option><option value="readonly">{tr('Sola lettura')}</option></select></UiField><UiField title={tr('Casella PEC')}><select value={boxFilter} onChange={e=>{setBoxFilter(e.target.value);setOffset(0)}}><option value="">{tr('Tutte le caselle')}</option>{boxes.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select></UiField><UiField title={tr('Permesso PEC')}><select value={permissionFilter} onChange={e=>{setPermissionFilter(e.target.value);setOffset(0)}}><option value="">{tr('Tutti')}</option>{[['read','Lettura'],['send','Invio'],['manage','Gestione'],['download','Download'],['workflow','Gestione stato'],['reply','Risposta'],['claim','Presa in carico'],['bulk','Invii massivi']].map(([v,l])=><option key={v} value={v}>{tr(l)}</option>)}</select></UiField><UiField title={tr('Autenticazione forte')}><select value={mfaFilter} onChange={e=>{setMfaFilter(e.target.value);setOffset(0)}}><option value="">{tr('Tutti')}</option><option value="enabled">{tr('MFA attiva')}</option><option value="disabled">{tr('MFA non attiva')}</option></select></UiField></div></UiFilterDialog>
      <div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">{tr('Utente')}</th><th role="columnheader" scope="col">{tr('Email')}</th><th role="columnheader" scope="col">{tr('Tipo')}</th><th role="columnheader" scope="col">{tr('Stato')}</th><th role="columnheader" scope="col">{tr('Azioni')}</th></tr></thead>
        <tbody role="rowgroup">{users.map(user=><tr key={user.id} role="row">
          <td role="cell" data-mobile-cell="primary" data-label={tr('Utente')}><strong><span className="ui-presence-dot" data-presence={user.presence||'offline'} role="img" aria-label={tr(user.presence==='online'?'Online':user.presence==='idle'?'Inattivo':'Disconnesso')} title={tr(user.presence==='online'?'Online':user.presence==='idle'?'Inattivo':'Disconnesso')}/> {`${user.first_name} ${user.last_name}`.trim()||user.username}</strong><div className="ui-help-text">{user.username}{user.id===self.id?' · '+tr('Tu'):''}</div>{privateMode&&<div className="ui-help-text">{boxes.find(b=>b.private_owner_id===user.id)?.email_address||tr('Nessuna casella associata')}</div>}</td>
          <td role="cell" data-mobile-cell="field" data-label={tr('Email')}>{user.email}</td>
          <td role="cell" data-mobile-cell="field" data-label={tr('Tipo')}><span className="ui-readonly-pill">{user.is_owner?tr('Amministratore principale'):tr(user.account_source==='ldap'?'LDAP':'Locale')} · {tr(user.role==='admin'?'Amministratore':'Utente')}</span></td>
          <td role="cell" data-mobile-cell="compact" data-label={tr('Stato')}><span className="ui-user-state"><span className={`tag ${user.active?'tag-managed':'tag-error'}`}>{tr(user.active?'Attivo':'Disabilitato')}</span><span className="ui-inline-status">{user.role==='admin'&&<span title={tr('Amministratore')} aria-label={tr('Amministratore')}><ShieldCheck size={16}/></span>}{(user.totp_enabled||user.passkey_enabled)&&<span title={tr('MFA attiva')} aria-label={tr('MFA attiva')}><KeyRound size={16}/></span>}</span></span></td>
          <td role="cell" data-mobile-cell="action" data-label={tr('Azioni')}><UiActionMenu label={tr('Azioni')} items={[
            {label:tr('Modifica'),onClick:()=>startEdit(user)},
            ...(openAudit?[{label:tr('Audit utente'),onClick:()=>openAudit({user_id:user.id,label:user.username})}]:[]),
            ...(!privateMode?[{label:tr('Permessi'),onClick:()=>setPermissionsUser(user)}]:[]),
            ...(user.role!=='admin'?[{label:tr('Policy MFA'),onClick:()=>setMfaTarget(user)}]:[]),
            ...(!privateMode&&user.active&&user.role!=='admin'&&!user.is_owner&&user.id!==self.id?[{label:tr('Impersona utente'),disabled:busy,onClick:()=>setImpersonating(user)}]:[]),
            ...(user.active&&!user.is_owner&&user.id!==self.id&&(user.role!=='admin'||self.is_owner)?[...(user.account_source==='local'?[{label:tr('Reset password'),onClick:()=>setPendingAction({user,action:'reset-password'})}]:[]),...((user.totp_enabled||user.passkey_enabled)?[{label:tr('Reset MFA'),danger:true,onClick:()=>setPendingAction({user,action:'reset-mfa'})}]:[])]:[]),
            ...(!user.is_owner&&user.id!==self.id&&(user.role!=='admin'||self.is_owner)?[{label:tr(user.active?'Disattiva':'Riattiva'),danger:user.active,disabled:busy,onClick:()=>{void toggle(user)}},{label:tr('Elimina'),danger:true,disabled:busy,onClick:()=>setPendingAction({user,action:'retire'})}]:[]),
            ...(user.account_source==='ldap'?[{label:tr('Revoca cache LDAP'),disabled:busy,onClick:()=>void revokeCache(user)}]:[])
          ]}/></td>
        </tr>)}</tbody></table></div>
      <Pagination total={total} offset={offset} pageSize={limit} onChange={setOffset} onPageSizeChange={setLimit}/>
    </UiPanel>
    {mfaTarget&&<MfaPolicyDialog kind="users" id={mfaTarget.id} name={mfaTarget.email} initial={mfaTarget.strong_auth_policy??null} onClose={()=>setMfaTarget(null)} onSaved={()=>void load()} notify={notify}/>}
    {recovery&&<AdminRecoveryDialog target={recovery.user} kind={recovery.kind} proof={recovery.proof} onClose={()=>setRecovery(null)} onSaved={()=>void load()} notify={notify}/>}
    {impersonating&&<ImpersonationDialog target={impersonating} onClose={()=>setImpersonating(null)}/>}
    {pendingAction&&<AdminStepUp key={pendingAction.user.id+pendingAction.action} action={pendingAction.action} targetId={pendingAction.user.id} name={pendingAction.user.username} onClose={()=>setPendingAction(null)} onVerified={afterVerify}/>}
    {retiring&&<RetirementDialog kind="user" id={retiring.user.id} name={retiring.user.username} proof={retiring.proof} notify={notify} onClose={()=>setRetiring(null)} onSaved={()=>void load()}/>}
    {!privateMode&&<><GroupsAdmin mailboxes={boxes} notify={notify}/><MailboxRolesAdmin notify={notify}/></>}
    {permissionsUser&&<UserPermissionsModal user={permissionsUser} boxes={boxes} onClose={()=>setPermissionsUser(null)} notify={notify}/>}
    {editUser&&editForm&&<div className="action-modal-backdrop" role="presentation" onMouseDown={e=>{if(!busy&&e.target===e.currentTarget)closeEdit()}}>
      <section ref={editDialogRef} tabIndex={-1} className="action-modal surface-panel" role="dialog" aria-modal="true" aria-label={tr('Modifica utente')}>
        <div className="ui-panel-heading"><h2>{tr('Modifica utente')}</h2><button type="button" className="btn btn-quiet btn-sm" disabled={busy} onClick={closeEdit} aria-label={tr('Chiudi')}><X size={16}/></button></div>
        <form className="ui-fieldset" onSubmit={e=>void save(e)}><div className="ui-grid-two">
          {(['first_name','last_name','username','email'] as const).map(key=><UiField key={key} title={tr({first_name:'Nome',last_name:'Cognome',username:'Username',email:'Email'}[key])}>
            <input required type={key==='email'?'email':'text'} disabled={editUser.account_source==='ldap'} value={editForm[key]} onChange={e=>setEditForm(v=>v?{...v,[key]:e.target.value}:v)}/>
          </UiField>)}
          {!privateMode&&<UiField title={tr('Ruolo globale')}><select disabled={editUser.is_owner} value={editForm.role} onChange={e=>setEditForm(v=>v?{...v,role:e.target.value as User['role']}:v)}>
            <option value="operator">{tr('Utente')}</option><option value="admin">{tr('Amministratore')}</option></select></UiField>}
          <UiField title={tr('Autenticazione forte')}>
            <span className="ui-readonly-pill">{editForm.role==='admin'?tr('TOTP o passkey obbligatori'):
              policy?policyLabel(policy.effective_policy):tr('Caricamento policy...')}</span>
          </UiField>
        </div>
        <IdentityProfileFields value={editForm.profile} disabled={editUser.account_source==='ldap'} onChange={profile=>setEditForm(v=>v?{...v,profile}:v)}/>
        {editUser.account_source==='ldap'&&<p className="ui-help-text">{tr('Le identità LDAP vengono aggiornate dalla directory; qui puoi modificare soltanto il ruolo.')}</p>}
        {policy&&editForm.role!=='admin'&&policy.effective_policy!=='optional'&&<p className="ui-help-text">{tr('Requisito definito dalle policy globali, di utente o di gruppo.')}</p>}
        <UiActionBar><button type="button" className="btn btn-secondary" disabled={busy} onClick={closeEdit}>{tr('Annulla')}</button>
          <button type="submit" className="btn btn-primary" disabled={busy}>{tr('Salva modifiche')}</button></UiActionBar></form>
      </section>
    </div>}
  </div>
}
