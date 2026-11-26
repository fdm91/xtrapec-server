import {useEffect,useState} from 'react'
import {get} from '../lib/api'
import {useI18n} from '../lib/i18n'
import type {HostStorageHealth} from './HostStorage'
type Health={host_storage:HostStorageHealth;worker:{state:string}|null;backups:{last_good:{finished_at:string}|null;last:{status:string}|null;pending:number}|null}
export function CompactHealth(){
 const tr=useI18n(),[value,setValue]=useState<Health|null>(null)
 useEffect(()=>{let active=true;void get<Health>('/operations/health').then(v=>{if(active)setValue(v)}).catch(()=>{});return()=>{active=false}},[])
 const disk=value?.host_storage?.filesystems?.find(f=>f.roles.includes('host')),diskReady=!!disk&&value?.host_storage.state==='ready',worker=value?.worker?.state,backups=value?.backups
 const row=(name:string,text:string,state:string)=><div className="ui-health-row"><span className="ui-inline-status"><span className="ui-health-dot" data-status={state} aria-hidden="true"/>{tr(name)}</span><strong>{text}</strong></div>
 return <div className="ui-health-section"><h3>{tr('Monitoraggio')}</h3>{row('Spazio disco host',diskReady?`${disk!.used_percent}% · ${tr(disk!.severity==='critical'?'Critico':disk!.severity==='warning'?'Attenzione':'Regolare')}`:tr('Non verificato'),diskReady?disk!.severity==='critical'?'error':disk!.severity==='warning'?'warning':'ok':'warning')}{row('Worker',tr(({online:'Online',offline:'Offline',degraded:'Degradato',stale:'Dati non recenti'} as Record<string,string>)[worker||'']||'Non verificato'),worker==='online'?'ok':worker==='offline'?'error':'warning')}{backups&&row('Backup',tr(backups.last?.status==='failed'?'Errore':backups.pending?'In attesa':backups.last_good?'Completato':'Non verificato'),backups.last?.status==='failed'?'error':backups.pending||!backups.last_good?'warning':'ok')}</div>
}
