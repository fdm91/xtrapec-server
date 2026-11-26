import { useEffect,useState } from 'react'
import { PROJECT_DONATION_URL } from '../lib/projectDonation'
import { useI18n } from '../lib/i18n'
import { get } from '../lib/api'
import { VersionDialog } from './VersionDialog'

export function Brand({ compact = false, customRevision }: { compact?: boolean; customRevision?: string | null }) {
  const [failedRevision,setFailedRevision]=useState<string|null>(null)
  if(customRevision && customRevision!==failedRevision && !compact) return <div className="brand brand-custom" aria-label="XtraPEC">
    <img src={`/api/v1/branding/logo?v=${encodeURIComponent(customRevision)}`} alt="XtraPEC" className="brand-custom-logo" onError={()=>setFailedRevision(customRevision)}/>
  </div>
  return <div className="brand" aria-label="XtraPEC">
    <img src="/xtrapec-icon.png" alt="" className="brand-mark" />
    {!compact && <><span className="brand-name">{'xtra'}<strong>{'pec'}</strong></span><img className="brand-wide" src="/xtrapec-wide.png" alt="XtraPEC" /></>}
  </div>
}

/** Attribution is never sourced from administrator branding settings. */
export function AppFooter({authenticated=false,admin=false}:{authenticated?:boolean;admin?:boolean}){
  const tr=useI18n(),[versionOpen,setVersionOpen]=useState(false)
  const [updateAvailable,setUpdateAvailable]=useState(false)
  useEffect(()=>{
    if(!authenticated||!admin){setUpdateAvailable(false);return}
    let live=true
    const load=()=>{if(document.visibilityState==='hidden')return;get<{updates:{state:string}}>('/release').then(r=>{if(live)setUpdateAvailable(r.updates.state==='available')}).catch(()=>{if(live)setUpdateAvailable(false)})}
    load();const timer=window.setInterval(load,60000);document.addEventListener('visibilitychange',load)
    return()=>{live=false;window.clearInterval(timer);document.removeEventListener('visibilitychange',load)}
  },[authenticated,admin])
  return <footer className="app-footer">
    <span>{tr('© 2026 XtraPEC')}</span>
    {authenticated?<button className="footer-version" type="button" onClick={()=>setVersionOpen(true)}>{tr('Versione 0.8.2')}</button>:<span>{tr('Versione 0.8.2')}</span>}
    {authenticated&&admin&&updateAvailable&&<button className="footer-version" type="button" onClick={()=>setVersionOpen(true)}>{tr('Aggiornamento disponibile')}</button>}
    <span>{tr('Developed by FDM91')}</span>
    <img className="footer-brand" src="/xtrapec-icon.png" alt="XtraPEC"/>
    {PROJECT_DONATION_URL&&<a className="footer-donation" href={PROJECT_DONATION_URL} target="_blank" rel="noopener noreferrer">{tr('Donate me')}</a>}
    {authenticated&&versionOpen&&<VersionDialog onClose={()=>setVersionOpen(false)}/>}
  </footer>
}
