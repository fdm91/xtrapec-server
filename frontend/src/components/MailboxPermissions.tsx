import { UiInfoDialog } from './UiPrimitives'
import { UiSearchInput,UiFilterDialog } from './UiPrimitives'
import { useCallback, useEffect, useState } from 'react'
import { api, get, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { Pagination } from './Pagination'
import { PrincipalSearch, type SearchPrincipal } from './PrincipalSearch'
import { RightsEditor, type Rights } from './RightsEditor'
import type { Paginated } from '../lib/types'

type UserGrant = Rights & {user_id:string;username:string;email:string;display_name:string;active:boolean}
type GroupGrant = Rights & {group_id:string;name:string;source:string;active:boolean}

/** The only UI for both existing and newly granted mailbox principals. */
export function MailboxPermissions({mailboxId,notify}:{mailboxId:string;notify:(message:string)=>void}) {
  const tr=useI18n()
  const [adminNotice,setAdminNotice]=useState(false)
  const [users,setUsers]=useState<UserGrant[]>([])
  const [groups,setGroups]=useState<GroupGrant[]>([])
  const [usersCount,setUsersCount]=useState(0)
  const [groupsCount,setGroupsCount]=useState(0)
  const [userOffset,setUserOffset]=useState(0)
  const [groupOffset,setGroupOffset]=useState(0)
  const [search,setSearch]=useState('')
  const [pickedUser,setPickedUser]=useState<SearchPrincipal|null>(null)
  const [pickedGroup,setPickedGroup]=useState<SearchPrincipal|null>(null)
  const [refreshId,setRefreshId]=useState(0)
  const load = useCallback(async()=>{
    try{
      const [u,g]=await Promise.all([
        get<Paginated<UserGrant>>(`/mailboxes/${mailboxId}/grants?paginated=true&limit=20&offset=${userOffset}&q=${encodeURIComponent(search)}`),
        get<Paginated<GroupGrant>>(`/mailboxes/${mailboxId}/group-grants?paginated=true&limit=20&offset=${groupOffset}&q=${encodeURIComponent(search)}`)])
      setUsers(u.items);setUsersCount(u.total);setGroups(g.items);setGroupsCount(g.total)
    }catch(e){notify(e instanceof Error?e.message:tr('Errore caricamento permessi'))}
  },[mailboxId,userOffset,groupOffset,search,refreshId])
  useEffect(()=>{void load()},[load])
  const reload=()=>setRefreshId(x=>x+1)
  const saveUser=async(userId:string,rights:Rights)=>{
    try{await put(`/mailboxes/${mailboxId}/grants`,{user_id:userId,...rights});notify(tr('Permessi salvati'));setPickedUser(null);reload()}
    catch(e){notify(String(e))}
  }
  const saveGroup=async(groupId:string,rights:Rights)=>{
    try{await put(`/access-groups/${groupId}/mailboxes`,rights);notify(tr('Permessi salvati'));setPickedGroup(null);reload()}
    catch(e){notify(String(e))}
  }
  const revoke=async(kind:'user'|'group',id:string)=>{
    if(!window.confirm(tr('Confermi la revoca dei permessi?')))return
    try{await api(kind==='user'?`/mailboxes/${mailboxId}/grants/${id}`:`/access-groups/${id}/mailboxes/${mailboxId}`,{method:'DELETE'});reload()}
    catch(e){notify(String(e))}
  }
  const empty:Rights={mailbox_id:mailboxId,can_read:false,can_send:false,can_manage:false,can_bulk_send:false}
  return <section className="permissions-section ui-section ui-section-stack" aria-label={tr('Permessi casella')}>
    <div className="ui-section-heading"><div><h3>{tr('Utenti e gruppi autorizzati')}</h3><p className="tiny-text">{tr('Qui vedi le autorizzazioni esistenti. Usa la ricerca per aggiungere nuovi utenti o gruppi.')}</p></div></div>
    <UiFilterDialog title={`${tr('Filtri')} · ${search?1:0}`}><label className="field"><span>{tr('Filtra autorizzazioni esistenti')}</span><UiSearchInput value={search} onChange={e=>{setSearch(e.target.value);setUserOffset(0);setGroupOffset(0)}} placeholder={tr('Nome, username o gruppo')}/></label></UiFilterDialog>
    <div className="ui-form-grid">
      <div className="principal-existing"><h3>{tr('Utenti autorizzati')} ({usersCount})</h3>
        {users.map(u=><div className="principal-grant" key={u.user_id}>
          <div className="principal-grant-header"><div><strong>{u.display_name||u.username}</strong><small> · {u.email}</small></div>
            <button className="btn btn-danger btn-sm" onClick={()=>void revoke('user',u.user_id)}>{tr('Revoca')}</button></div>
          <RightsEditor key={`${u.user_id}:${refreshId}`} value={u} onSave={rights=>saveUser(u.user_id,rights)}/>
        </div>)}
        {users.length===0&&<p className="tiny-text">{tr('Nessun utente autorizzato')}</p>}
        <Pagination total={usersCount} offset={userOffset} pageSize={20} onChange={setUserOffset}/>
      </div>
      <div className="principal-existing"><h3>{tr('Gruppi autorizzati')} ({groupsCount})</h3>
        {groups.map(g=><div className="principal-grant" key={g.group_id}>
          <div className="principal-grant-header"><div><strong>{g.name}</strong><small> · {g.source}</small></div>
            <button className="btn btn-danger btn-sm" onClick={()=>void revoke('group',g.group_id)}>{tr('Revoca')}</button></div>
          <RightsEditor key={`${g.group_id}:${refreshId}`} value={g} onSave={rights=>saveGroup(g.group_id,rights)}/>
        </div>)}
        {groups.length===0&&<p className="tiny-text">{tr('Nessun gruppo autorizzato')}</p>}
        <Pagination total={groupsCount} offset={groupOffset} pageSize={20} onChange={setGroupOffset}/>
      </div>
    </div>
    <div className="ui-form-grid">
      <div className="ui-section"><h3>{tr('Aggiungi utente')}</h3><PrincipalSearch kind="user" excludeIds={users.map(u=>u.user_id)} onSelect={p=>{if(p.role==='admin'){setPickedUser(null);setAdminNotice(true)}else setPickedUser(p)}}/>
        {pickedUser&&<div className="principal-grant"><strong>{pickedUser.name} · {pickedUser.secondary}</strong><RightsEditor value={empty} onSave={rights=>saveUser(pickedUser.id,rights)}/></div>}
      </div>
      <div className="ui-section"><h3>{tr('Aggiungi gruppo')}</h3><PrincipalSearch kind="group" excludeIds={groups.map(g=>g.group_id)} onSelect={setPickedGroup}/>
        {pickedGroup&&<div className="principal-grant"><strong>{pickedGroup.name}</strong><RightsEditor value={empty} onSave={rights=>saveGroup(pickedGroup.id,rights)}/></div>}
      </div>
    </div>
    {adminNotice&&<UiInfoDialog title={tr('Utente amministratore')} description={tr('L’utente è amministratore e dispone già di piena visibilità delle caselle PEC.')} onClose={()=>setAdminNotice(false)}/>}
  </section>
}
