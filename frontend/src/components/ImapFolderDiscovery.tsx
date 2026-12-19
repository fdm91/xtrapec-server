import { useState } from 'react'
import { get, post } from '../lib/api'
import { useI18n } from '../lib/i18n'

export type FolderMap = {remote_name:string;kind:'sent'|'inbound';create_label:boolean}
export type FolderItem = {remote_name:string;display_name:string;suggested_role:'sent'|'inbound'|'skip'|'primary';flags:string[];excluded_role?:'drafts'|'junk'|'trash'|'ambiguous'}
type Role = 'primary'|'sent'|'inbound'|'skip'
export type FolderChoice = FolderItem & {role:Role;create_label:boolean}

export function ImapFolderDiscovery({endpoint,credentials,initialPrimary='INBOX',alreadyMapped=[],archive=false,buttonLabel,onSelection,notify,requireProof=false,onInvalidate}:
  {endpoint:string;credentials?:{imap_host:string;imap_port:number;imap_security:string;imap_username:string;imap_password:string};
   initialPrimary?:string;alreadyMapped?:string[];archive?:boolean;buttonLabel?:string;
   requireProof?:boolean;onInvalidate?:()=>void;onSelection:(primary:string,folders:FolderMap[],proof?:string)=>void;notify:(message:string)=>void}){
  const tr=useI18n()
  const [items,setItems]=useState<FolderChoice[]>([])
  const [proof,setProof]=useState('')
  const [busy,setBusy]=useState(false)
  const mapped=new Set(alreadyMapped.map(v=>v.toLowerCase()))
  const scan=async()=>{
    setBusy(true)
    setItems([])
    setProof('')
    onInvalidate?.()
    try{
      const verified=requireProof?await post<{folders:FolderItem[];discovery_proof:string}>(endpoint,credentials):null
      const data=verified?verified.folders:credentials?await post<FolderItem[]>(endpoint,credentials):await get<FolderItem[]>(endpoint)
      setProof(verified?.discovery_proof||'')
      const rows=data.map(item=>({...item,
        role:(archive&&item.suggested_role==='primary'?'inbound':item.suggested_role) as Role,
        create_label:true}))
      setItems(rows)
      notify(tr('Cartelle IMAP rilevate'))
    }catch(e){notify(e instanceof Error?e.message:tr('Rilevamento cartelle non riuscito'))}
    finally{setBusy(false)}
  }
  const change=(idx:number,kind:Role)=>{onInvalidate?.();setItems(prev=>{
    const next=prev.map(v=>({...v}))
    if(kind==='primary'&&!archive)next.forEach(v=>{if(v.role==='primary')v.role='skip'})
    next[idx].role=kind
    return next
  })}
  const apply=()=>{
    const primary=items.find(v=>v.role==='primary')?.remote_name||initialPrimary
    const folders=items.filter(v=>(v.role==='inbound'||v.role==='sent') && !mapped.has(v.remote_name.toLowerCase()))
      .map(v=>({remote_name:v.remote_name,kind:v.role as 'sent'|'inbound',create_label:v.create_label}))
    onSelection(primary,folders,proof)
  }
  return <div className="ui-section-stack" role="group" aria-label={tr('Mappatura cartelle IMAP')}>
    <div className="ui-action-row">
      <button className="btn btn-secondary" disabled={busy} type="button" onClick={()=>void scan()}>{busy?tr('Rilevamento...'):buttonLabel||tr('Rileva cartelle IMAP')}</button>
      {items.length>0&&<span className="ui-help-text">{items.length} {tr('cartelle disponibili')}</span>}
    </div>
    {items.length>0&&<>
      <div className="ui-table-wrap"><table className="ui-responsive-table" role="table"><thead role="rowgroup"><tr role="row">
        <th role="columnheader" scope="col">{tr('Cartella sul provider')}</th><th role="columnheader" scope="col">{tr('Visualizza in XtraPEC')}</th><th role="columnheader" scope="col">{tr('Etichetta automatica')}</th>
      </tr></thead><tbody role="rowgroup">{items.map((item,i)=><tr key={item.remote_name} role="row">
        <td role="cell" data-mobile-cell="primary" data-label={tr('Cartella sul provider')}>{item.display_name}{mapped.has(item.remote_name.toLowerCase())&&<small className="ui-help-text"> · {tr('Già configurata')}</small>}</td>
        <td role="cell" data-mobile-cell="field" data-label={tr('Visualizza in XtraPEC')}><select aria-label={`${tr('Mappatura')} ${item.display_name}`} value={item.role} disabled={mapped.has(item.remote_name.toLowerCase())||(requireProof&&item.remote_name.toLowerCase()==='inbox')}
          onChange={e=>change(i,e.target.value as Role)}>
          {!archive&&(!requireProof||item.remote_name.toLowerCase()==='inbox')&&<option value="primary">{tr('Posta in arrivo principale')}</option>}
          <option value="inbound">{tr('Posta in arrivo')}</option>
          <option value="sent">{tr('Posta inviata')}</option>
          <option value="skip">{tr(item.excluded_role==='drafts'?'Escludi bozze del provider (non sono bozze locali)':item.excluded_role==='junk'?'Escludi posta indesiderata':item.excluded_role==='trash'?'Escludi cestino':item.excluded_role==='ambiguous'?'Escludi cartella ambigua':'Non sincronizzare')}</option>
        </select></td>
        <td role="cell" data-mobile-cell="field" data-label={tr('Etichetta automatica')}><label className="ui-checkline"><input type="checkbox" disabled={item.role==='primary'||item.role==='skip'||mapped.has(item.remote_name.toLowerCase())}
          checked={item.create_label} onChange={e=>{onInvalidate?.();setItems(prev=>prev.map((v,n)=>n===i?{...v,create_label:e.target.checked}:v))}}/>
          {tr('Crea etichetta')}</label></td>
      </tr>)}</tbody></table></div>
      <div className="ui-action-row"><button className="btn btn-primary" type="button" disabled={busy||(requireProof&&!proof)||(!archive&&!items.some(v=>v.role==='primary'))} onClick={apply}>
        {tr('Applica mappatura cartelle')}</button></div>
    </>}
  </div>
}
