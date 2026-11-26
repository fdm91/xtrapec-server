import type { ImpersonationPreview } from './types'
const BASE = '/api/v1'
let previewContext = ''
export const SESSION_CONTEXT_REVISION = 'xtrapec-session-context-revision'
export function reloadSessionContext(){
  try{localStorage.setItem(SESSION_CONTEXT_REVISION,`${Date.now()}-${Math.random()}`)}catch{/* server context remains authoritative */}
  window.location.reload()
}
// Memory only. A new page obtains the actual context from /auth/me.
// Old pages cannot use their stale identity to mutate or read as administrator.
function previewHeaders(): Record<string,string> { return previewContext ? {'X-XtraPEC-Preview':previewContext} : {} }
function previewError(status:number,message:string){
  if(status===409&&['Contesto di impersonificazione cambiato','Impersonificazione scaduta o non disponibile'].includes(message))window.dispatchEvent(new Event('xtrapec-preview-changed'))
}


function csrfToken(): string {
  return decodeURIComponent((document.cookie.split('; ').find(x => x.startsWith('mp_csrf=')) || '').split('=')[1] || '')
}

export class ApiError extends Error { constructor(message: string, readonly status: number) { super(message) } }

export async function api<T>(route: string, init: RequestInit = {}): Promise<T> {
  const unsafe = init.method && !['GET', 'HEAD'].includes(init.method.toUpperCase())
  const result = await fetch(`${BASE}${route}`, {
    ...init,
    credentials: 'same-origin',
    headers: {
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      ...(unsafe ? { 'X-CSRF-Token': csrfToken() } : {}),
      ...(route==='/auth/me'?{}:previewHeaders()),
      ...init.headers
    }
  })
  if (!result.ok) {
    let detail: unknown = null
    try { detail = (await result.json()).detail } catch { /* non-json error */ }
    const message = typeof detail === 'string' ? detail : (detail && typeof detail === 'object' && 'error' in detail ? String(detail.error) : `HTTP ${result.status}`)
    if(result.status===401&&['Accesso richiesto','Sessione scaduta','Utente non disponibile','Effettuare di nuovo il login con i fattori richiesti'].includes(message))window.dispatchEvent(new Event('xtrapec-session-invalid'))
    previewError(result.status,message)
    throw new ApiError(message, result.status)
  }
  const data=await result.json()
  if(route==='/auth/me')previewContext=(data as {preview?:ImpersonationPreview}).preview?.context||''
  if(route==='/auth/logout'||route==='/auth/login'&&data.user)previewContext=''
  return data as T
}

export const get = <T,>(path: string) => api<T>(path)
export const post = <T,>(path: string, data: unknown = {}) => api<T>(path, { method: 'POST', body: JSON.stringify(data) })
export const patch = <T,>(path: string, data: unknown) => api<T>(path, { method: 'PATCH', body: JSON.stringify(data) })
export const put = <T,>(path: string, data: unknown) => api<T>(path, { method: 'PUT', body: JSON.stringify(data) })

export async function download(path: string, suggestedFilename: string) {
  const resp = await fetch(`${BASE}${path}`, { credentials: 'same-origin',headers:previewHeaders() })
  if (!resp.ok) {let reason=`HTTP ${resp.status}`;try{const err=await resp.json();if(typeof err.detail==='string')reason=err.detail}catch{/* no JSON */}previewError(resp.status,reason);throw new ApiError(reason,resp.status)}
  const url = URL.createObjectURL(await resp.blob())
  const a = document.createElement('a')
  a.href = url; a.download = suggestedFilename; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 30000)
}

// POST download keeps large selections out of URLs and includes CSRF protection.
// The server validates every selected message before producing a single archive.
export async function downloadPost(path:string, data:unknown, suggestedFilename:string) {
  const resp=await fetch(`${BASE}${path}`, {method:'POST',credentials:'same-origin',
    headers:{'Content-Type':'application/json','X-CSRF-Token':csrfToken(),...previewHeaders()},body:JSON.stringify(data)})
  if(!resp.ok){
    let reason=`HTTP ${resp.status}`
    try{const error=await resp.json();if(typeof error.detail==='string')reason=error.detail}catch{/* no JSON body */}
    previewError(resp.status,reason)
    throw new ApiError(reason,resp.status)
  }
  const blob=await resp.blob(),url=URL.createObjectURL(blob)
  const a=document.createElement('a');a.href=url;a.download=suggestedFilename
  document.body.appendChild(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}
