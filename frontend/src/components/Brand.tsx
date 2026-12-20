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
  const [release,setRelease]=useState<{version:string;updates:{state:string;latest_version:string|null}}|null>(null)
  useEffect(()=>{
    if(!authenticated||!admin){setRelease(null);return}
    let live=true
    const load=()=>{if(document.visibilityState==='hidden')return;get<NonNullable<typeof release>>('/release').then(r=>{if(live)setRelease(r)}).catch(()=>{if(live)setRelease(null)})}
    load();const timer=window.setInterval(load,60000);document.addEventListener('visibilitychange',load)
    return()=>{live=false;window.clearInterval(timer);document.removeEventListener('visibilitychange',load)}
  },[authenticated,admin])
  return <footer className="app-footer">
    <span>{tr('© 2026 xtraPEC')}</span>
    {authenticated?<button className="footer-version" type="button" onClick={()=>setVersionOpen(true)}>{tr('Versione 1.2.0')}</button>:<span>{tr('Versione 1.2.0')}</span>}
    {authenticated&&admin&&release?.updates.state==='available'&&release.updates.latest_version&&
      <button className="footer-version" data-update-available type="button" onClick={()=>setVersionOpen(true)}>
        {tr('Aggiornamento disponibile')} · {release.version} → {release.updates.latest_version}
      </button>}
    <a className="footer-attribution" href="https://github.com/fdm91" target="_blank" rel="noopener noreferrer">{tr('Developed by FDM91')}</a>
    <img className="footer-brand" src="/xtrapec-icon.png" alt="XtraPEC"/>
    {PROJECT_DONATION_URL&&<a className="footer-donation" href={PROJECT_DONATION_URL} target="_blank" rel="noopener noreferrer">{tr('Donate me')}</a>}
    {authenticated&&versionOpen&&<VersionDialog admin={admin} onClose={()=>setVersionOpen(false)}/>}
  </footer>
}
