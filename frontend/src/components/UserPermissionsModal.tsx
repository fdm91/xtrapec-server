import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { get, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import type { Mailbox, User } from '../lib/types'
import { RightsEditor, type Rights } from './RightsEditor'
import { UiActionBar, useDialogFocus } from './UiPrimitives'

const emptyRights = (mailbox_id: string): Rights => ({mailbox_id,can_read:false,can_send:false,can_manage:false,can_bulk_send:false})

export function UserPermissionsModal({user,boxes,onClose,notify}:{user:User;boxes:Mailbox[];onClose:()=>void;notify:(msg:string)=>void}) {
  const tr = useI18n()
  const [initialBoxes]=useState(()=>boxes.slice())
  const [items,setItems] = useState<Record<string,Rights>>({})
  const [loading,setLoading] = useState(true)
  const dialogRef=useDialogFocus<HTMLElement>(true,onClose)
  useEffect(()=>{
    let mounted=true
    setLoading(true)
    void Promise.all(initialBoxes.map(async box=>[box.id,await get<Rights>(`/mailboxes/${box.id}/grants/${user.id}`)] as const))
      .then(rows=>{if(mounted)setItems(Object.fromEntries(rows))})
      .catch(e=>notify(e instanceof Error?e.message:tr('Impossibile leggere i permessi')))
      .finally(()=>{if(mounted)setLoading(false)})
    return()=>{mounted=false}
  },[initialBoxes,user.id,notify,tr])
  const save=async(box:Mailbox,rights:Rights)=>{
    try{
      const data=await put<Rights>(`/mailboxes/${box.id}/grants`,{user_id:user.id,...rights})
      setItems(old=>({...old,[box.id]:data}))
      notify(tr('Permessi salvati'))
    }catch(e){notify(e instanceof Error?e.message:tr('Salvataggio permessi fallito'))}
  }
  return <div className="action-modal-backdrop" role="presentation" onMouseDown={event=>{if(event.target===event.currentTarget)onClose()}}>
    <section ref={dialogRef} tabIndex={-1} className="action-modal surface-panel ui-permissions-modal" role="dialog" aria-modal="true" aria-label={tr('Permessi utente')}>
      <header className="ui-panel-heading"><div><h2>{tr('Permessi utente')}</h2><p className="ui-help-text">{`${user.first_name} ${user.last_name}`.trim()||user.username} · {user.username}</p></div>
        <button className="btn btn-quiet btn-sm" type="button" aria-label={tr('Chiudi')} onClick={onClose}><X size={18}/></button></header>
      <div className="ui-modal-scroll" aria-live="polite">
        {loading?<p>{tr('Caricamento permessi...')}</p>:initialBoxes.length===0?<p>{tr('Nessuna casella disponibile')}</p>:
          initialBoxes.map(box=><section className="ui-permissions-box" key={box.id}>
            <h3>{box.name}</h3>
            {user.role==='admin'?<p className="ui-help-text">{tr('Gli amministratori hanno accesso globale alle caselle PEC.')}</p>:<RightsEditor value={items[box.id]||emptyRights(box.id)} onSave={rights=>save(box,rights)}/>}
          </section>)}
      </div>
      <UiActionBar><button className="btn btn-secondary" type="button" onClick={onClose}>{tr('Chiudi')}</button></UiActionBar>
    </section>
  </div>
}
