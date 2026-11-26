import { UiHelp } from './UiPrimitives'
import { useI18n } from '../lib/i18n'
import type { Message } from '../lib/types'

/** Server-provided metadata for already-visible messages; no additional per-row requests. */
export function AssignmentSummary({item}:{item:Message}) {
  const tr=useI18n()
  if(item.is_receipt||!item.assigned_users||!item.assigned_groups)return null
  const assigned=item.assigned_users.length>0||item.assigned_groups.length>0
  const rejection=!assigned&&item.direction==='inbound'&&item.workflow_state==='unmanaged'?item.assignment_rejection:undefined
  if(rejection){
    const text=tr('{user} ha rifiutato con il seguente motivo:').replace('{user}',rejection.actor||tr('Utente non disponibile'))+'\n'+rejection.reason
    return <div className="ui-assignment-summary"><span className="ui-inline-status" onClick={e=>e.stopPropagation()} onKeyDown={e=>e.stopPropagation()}><UiHelp title={tr('Assegnazione rifiutata')} description={text} badge={{label:tr('Rifiutata'),className:'tag tag-error'}}/></span></div>
  }
  const lines=[...item.assigned_users.map(x=>`${tr('Utente')}: ${x.name}`),...item.assigned_groups.map(x=>`${tr('Gruppo')}: ${x.name}`)]
  return <div className="ui-assignment-summary"><span className="ui-inline-status"><span className={`tag ${assigned?'tag-managed':''}`}>{tr(assigned?'Assegnata':item.direction==='outbound'&&item.created_by_id?'Visibilità dell’autore':'Non assegnata')}</span>{assigned&&<span onClick={e=>e.stopPropagation()} onKeyDown={e=>e.stopPropagation()}><UiHelp title={tr('Assegnatari PEC')} description={lines.join('\n')}/></span>}</span>
  </div>
}
