import { useEffect, useMemo, useState } from 'react'
import { post } from './api'
import { senderEmail } from './display'

export function useContactLookup(raw: (string | null | undefined)[]) {
  const key = useMemo(() => [...new Set(raw.map(senderEmail).filter(Boolean))].sort().join(','), [raw.join('\u0000')])
  const [names, setNames] = useState<Record<string,string>>({})
  const [revision,setRevision]=useState(0)
  const [resolved,setResolved]=useState('')
  const requestKey=key+'|'+revision
  useEffect(()=>{const refresh=()=>setRevision(v=>v+1);window.addEventListener('xtrapec-contacts-changed',refresh);return()=>window.removeEventListener('xtrapec-contacts-changed',refresh)},[])
  useEffect(() => {
    setResolved('')
    if (!key) { setNames({}); return }
    let alive = true
    const emails=key.split(',')
    const load=async()=>{
      const result:Record<string,string>={}
      for(let i=0;i<emails.length&&alive;i+=250){
        Object.assign(result,await post<Record<string,string>>('/contacts/resolve',{emails:emails.slice(i,i+250)}))
      }
      return result
    }
    setNames({})
    load().then(map => {if(alive){setNames(map);setResolved(requestKey)}})
      .catch(() => {if(alive)setNames({})})
    return () => {alive=false}
  }, [key,revision])
  return {names,ready:resolved===requestKey&&!!key}
}

export function useContactNames(raw:(string|null|undefined)[]){return useContactLookup(raw).names}
