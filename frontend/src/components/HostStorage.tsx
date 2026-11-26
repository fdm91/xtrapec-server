import {useI18n,useLocale} from '../lib/i18n'
export type HostStorageHealth={state:'ready'|'stale'|'disabled'|'unavailable';checked_at:string|null;database_mode:'integrated'|'external';unavailable_roles:string[];filesystems:{roles:string[];total_bytes:number;used_bytes:number;available_bytes:number;used_percent:number;severity:'normal'|'warning'|'critical'}[]}
const roleNames:Record<string,string>={host:'Disco host',docker:'Docker',mail:'Archivio EML',backup:'Backup',postgres:'PostgreSQL locale'}
const severityNames={normal:'Regolare',warning:'Attenzione',critical:'Critico'}
const severityStates={normal:'online',warning:'degraded',critical:'offline'}
export function storageRole(role:string){return roleNames[role]||role}
export function HostStorage({data,failed}:{data:HostStorageHealth;failed:boolean}){
 const tr=useI18n(),locale=useLocale()
 const bytes=(n:number)=>`${(n/1073741824).toLocaleString(locale==='it'?'it-IT':'en-GB',{maximumFractionDigits:2})} GiB`
 const stale=failed||data.state==='stale'
 return <div className="ui-section-stack"><h3>{tr('Spazio disco host')}</h3>
   {data.state==='disabled'?<p>{tr('Monitoraggio disco host non configurato')}</p>:<>
   <p className="ui-health-meta" role="status">{tr('Ultima verifica')}: {data.checked_at?new Date(data.checked_at).toLocaleString(locale==='it'?'it-IT':'en-GB'):'—'}</p>
   {stale&&<p className="ui-health-status" data-state="stale" role="alert">{tr('Dati non recenti')}</p>}
   {data.state==='unavailable'&&<p role="alert">{tr('Misure disco host non disponibili')}</p>}
   <div className="ui-health-grid">{data.filesystems.map(fs=><div className="ui-health-metric" key={fs.roles.join(',')}>
      <h3>{fs.roles.map(r=>tr(storageRole(r))).join(' · ')}</h3>
      <strong>{fs.used_percent.toLocaleString(locale==='it'?'it-IT':'en-GB',{maximumFractionDigits:2})}%</strong>
      <progress className="ui-quota-meter" data-severity={fs.severity} max={100} value={fs.used_percent} aria-label={tr('Occupazione disco')}/>
      <span className="ui-health-status" data-state={stale?'stale':severityStates[fs.severity]}>{tr(stale?'Dati non recenti':severityNames[fs.severity])}</span>
      <span>{tr('Spazio totale')}: {bytes(fs.total_bytes)}</span><span>{tr('Spazio utilizzato')}: {bytes(fs.used_bytes)}</span><span>{tr('Spazio disponibile')}: {bytes(fs.available_bytes)}</span>
   </div>)}</div>
   {data.unavailable_roles.length>0&&<p role="status">{tr('Misure non disponibili')}: {data.unavailable_roles.map(r=>tr(storageRole(r))).join(', ')}</p>}
   </>}
   {data.database_mode==='external'&&<p>{tr('Database esterno: lo spazio del server remoto non è misurato da questo host.')}</p>}
 </div>
}
