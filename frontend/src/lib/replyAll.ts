import type { Message } from './types'
import { tokenizeEmails } from './recipients'

/** PEC transport headers are not the human message recipients. Never propagate Bcc. */
export function replyAllCc(item:Message, mailboxEmail:string, sender:string):string {
  const excluded=new Set([mailboxEmail,sender].map(x=>x.trim().toLowerCase()))
  const result:string[]=[]
  const original=item.is_pec_transport ? [...(item.original_recipients||[]),...(item.original_cc||[])] : [...item.recipients,...item.cc]
  for(const raw of original)for(const address of tokenizeEmails(raw)){
    if(!/^[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+$/.test(address))continue
    const key=address.toLowerCase()
    if(!excluded.has(key)){excluded.add(key);result.push(address)}
  }
  return result.join(', ')
}
