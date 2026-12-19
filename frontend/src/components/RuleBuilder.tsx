import { Plus, Trash2, RotateCcw } from 'lucide-react'
import type { ReactNode } from 'react'
import { useI18n } from '../lib/i18n'

export type RuleCondition = { type:'condition'; field:'subject'|'sender'|'recipient'|'sender_domain'|'recipient_domain'|'sender_address'|'size_bytes'|'body'|'all'; operator:'contains'|'not_contains'|'equals'|'starts_with'|'ends_with'|'wildcard'|'word'|'gte'|'lte'|'gt'|'lt'; value:string; displayUnit?:SizeUnit }
export type SizeUnit='B'|'KB'|'MB'|'GB'
const units:Record<SizeUnit,number>={B:1,KB:1024,MB:1048576,GB:1073741824}
const unitFor=(node:RuleCondition):SizeUnit=>node.displayUnit||((Object.keys(units) as SizeUnit[]).reverse().find(u=>Number(node.value)>0&&Number(node.value)%units[u]===0)||'B')
const sizeAmount=(node:RuleCondition)=>node.value.trim()===''?'':String(Number(node.value)/units[unitFor(node)])
export type RuleNode = RuleCondition | { type:'and'|'or'; children:RuleNode[] } | {type:'not';child:RuleNode}
export const newCondition = ():RuleCondition => ({type:'condition',field:'subject',operator:'contains',value:''})
export const initialRule = ():RuleNode => newCondition()
/** UI units never change the wire contract: the API receives integer bytes. */
export function serializeRule(node:RuleNode):RuleNode {
  if(node.type==='condition'){const {displayUnit:_,...condition}=node;return condition}
  if(node.type==='not')return {...node,child:serializeRule(node.child)}
  return {...node,children:node.children.map(serializeRule)}
}

/** Immutable tree operations; a single remaining child collapses into a simple rule. */
export function updateRuleAt(node:RuleNode,path:number[],fn:(node:RuleNode)=>RuleNode):RuleNode {
  if(path.length===0)return fn(node)
  if(node.type==='condition')return node
  const [index,...remaining]=path
  if(node.type==='not')return index===0?{...node,child:updateRuleAt(node.child,remaining,fn)}:node
  return {...node,children:node.children.map((child,i)=>i===index?updateRuleAt(child,remaining,fn):child)}
}
export function removeRuleAt(node:RuleNode,path:number[]):RuleNode {
  if(path.length===0)return newCondition()
  if(node.type==='condition')return node
  const [index,...remaining]=path
  if(node.type==='not') {
    if(index!==0)return node
    return remaining.length===0 ? newCondition() : {...node,child:removeRuleAt(node.child,remaining)}
  }
  const children=remaining.length===0 ? node.children.filter((_,i)=>i!==index) :
    node.children.map((child,i)=>i===index?removeRuleAt(child,remaining):child)
  if(children.length===0)return newCondition()
  if(children.length===1)return children[0]
  return {...node,children}
}
const count=(node:RuleNode):number=>node.type==='condition'?1:node.type==='not'?1+count(node.child):1+node.children.reduce((s,n)=>s+count(n),0)

export function RuleBuilder({value,onChange}:{value:RuleNode;onChange:(v:RuleNode)=>void}) {
  const tr=useI18n()
  const edit=(path:number[],fn:(node:RuleNode)=>RuleNode)=>onChange(updateRuleAt(value,path,fn))
  const remove=(path:number[])=>onChange(removeRuleAt(value,path))
  const render=(node:RuleNode,path:number[],depth:number):ReactNode=>{
    if(node.type==='condition')return <div className="condition-row rule-condition" key={path.join('-')}>
      <select aria-label={tr('Campo')} value={node.field} onChange={e=>edit(path,old=>({...old,field:e.target.value,operator:e.target.value==='size_bytes'?'gte':node.field==='size_bytes'?'contains':node.operator,value:e.target.value==='size_bytes'||node.field==='size_bytes'?'':node.value,displayUnit:undefined} as RuleNode))}>
        {([['subject','Oggetto'],['sender','Mittente (campo completo)'],['sender_address','Indirizzo del mittente'],['sender_domain','Dominio mittente'],['recipient','Destinatari'],['size_bytes','Dimensione messaggio'],['recipient_domain','Dominio destinatario'],['body','Corpo'],['all','Ovunque']] as const).map(([v,label])=><option value={v} key={v}>{tr(label)}</option>)}
      </select>
      <select aria-label={tr('Confronto')} value={node.operator} onChange={e=>edit(path,old=>({...old,operator:e.target.value} as RuleNode))}>
        {(node.field==='size_bytes'?([['gt','Maggiore di'],['gte','Maggiore o uguale a'],['lt','Inferiore a'],['lte','Inferiore o uguale a'],['equals','È uguale a']] as const):([['contains','Contiene'],['not_contains','Non contiene'],['equals','È uguale a'],['starts_with','Inizia con'],['ends_with','Finisce con'],['wildcard','Pattern con caratteri jolly'],['word','Parola intera']] as const)).map(([v,label])=><option value={v} key={v}>{tr(label)}</option>)}
      </select>
      {node.field==='size_bytes'?<>
        <input aria-label={tr('Valore condizione')} type="number" required min={0} max={Math.floor(999999999999/units[unitFor(node)])} step={1} value={sizeAmount(node)} onChange={e=>{const unit=unitFor(node),raw=e.target.value;edit(path,old=>({...old,displayUnit:unit,value:raw===''?'':String(Number(raw)*units[unit])} as RuleNode))}}/>
        <select aria-label={tr('Unità di misura')} value={unitFor(node)} onChange={e=>{const unit=e.target.value as SizeUnit,raw=sizeAmount(node);edit(path,old=>({...old,displayUnit:unit,value:raw===''?'':String(Number(raw)*units[unit])} as RuleNode))}}>{(Object.keys(units) as SizeUnit[]).map(u=><option key={u} value={u}>{u}</option>)}</select>
        <small>{tr('1 KB = 1024 byte')}</small>
      </>:<input aria-label={tr('Valore condizione')} required value={node.value} onChange={e=>edit(path,old=>({...old,value:e.target.value} as RuleNode))} minLength={2} maxLength={250} placeholder={node.field==='sender_address'?'nome@example.org':node.field==='sender'?tr('Nome e indirizzo completi'):tr('Testo da confrontare')}/>}
      <button type="button" className="btn btn-secondary" title={tr('Negazione (NOT)')} onClick={()=>edit(path,n=>({type:'not',child:n}))}>{tr('NOT')}</button>
      <button type="button" className="icon-button" title={tr('Rimuovi condizione')} aria-label={tr('Rimuovi condizione')} onClick={()=>remove(path)}>{path.length===0?<RotateCcw size={17}/>:<Trash2 size={17}/>}</button>
    </div>
    if(node.type==='not')return <section className="rule-group rule-not" key={path.join('-')}>
      <div className="rule-group-heading"><strong>{tr('NOT')}</strong><button type="button" className="btn btn-secondary" onClick={()=>edit(path,n=>n.type==='not'?n.child:n)}>{tr('Rimuovi negazione')}</button>
      {path.length>0&&<button type="button" className="icon-button" onClick={()=>remove(path)} aria-label={tr('Rimuovi gruppo')}><Trash2 size={17}/></button>}</div>
      {render(node.child,[...path,0],depth+1)}</section>
    return <section className="rule-group rule-logic" key={path.join('-')}>
      <div className="rule-group-heading"><strong>{tr('Gruppo')}</strong><select aria-label={tr('Operatore logico')} value={node.type} onChange={e=>edit(path,n=>n.type==='and'||n.type==='or'?{...n,type:e.target.value as 'and'|'or'}:n)}>
        <option value="and">{tr('AND · tutte vere')}</option><option value="or">{tr('OR · almeno una vera')}</option>
      </select>{path.length>0&&<button type="button" className="icon-button" aria-label={tr('Rimuovi gruppo')} onClick={()=>remove(path)}><Trash2 size={17}/></button>}</div>
      <div className="rule-children">{node.children.map((child,i)=><div className="rule-child" key={i}>{i>0&&<span className="rule-connector">{tr(node.type==='and'?'AND':'OR')}</span>}{render(child,[...path,i],depth+1)}</div>)}</div>
      {depth<6&&count(value)<35&&<div className="rule-group-bottom">
        <button type="button" className="btn btn-secondary" onClick={()=>edit(path,n=>n.type==='and'||n.type==='or'?{...n,children:[...n.children,newCondition()]}:n)}><Plus size={15}/>{tr('Aggiungi condizione')}</button>
        <button type="button" className="btn btn-secondary" onClick={()=>edit(path,n=>n.type==='and'||n.type==='or'?{...n,children:[...n.children,{type:'and',children:[newCondition()]}]}:n)}><Plus size={15}/>{tr('Aggiungi sottogruppo')}</button>
        <button type="button" className="btn btn-secondary" onClick={()=>edit(path,n=>({type:'not',child:n}))}>{tr('Applica NOT')}</button>
      </div>}
    </section>
  }
  return <div className="rule-builder">
    <div className="rule-builder-title">{tr('Condizioni della regola')}</div>
    {render(value,[],0)}
    {count(value)<35 && <div className="rule-group-bottom">
      <button type="button" className="btn btn-secondary" onClick={()=>onChange({type:'and',children:[value,newCondition()]})}><Plus size={15}/>{tr('Aggiungi condizione AND')}</button>
      <button type="button" className="btn btn-secondary" onClick={()=>onChange({type:'or',children:[value,newCondition()]})}><Plus size={15}/>{tr('Aggiungi condizione OR')}</button>
    </div>}
    <small>{tr('Una sola condizione è sufficiente; puoi aggiungere gruppi e negazioni quando necessari.')}</small>
  </div>
}
const fieldLabels:Record<string,string>={subject:'l’oggetto',sender:'il mittente',recipient:'almeno un destinatario',sender_domain:'il dominio del mittente',sender_address:'l’indirizzo del mittente',size_bytes:'la dimensione del messaggio',recipient_domain:'almeno un dominio dei destinatari',body:'il corpo del messaggio',all:'almeno uno tra oggetto, mittente e corpo del messaggio'}
const operatorLabels:Record<string,string>={contains:'contiene',not_contains:'non contiene',equals:'è uguale a',starts_with:'inizia con',ends_with:'finisce con',wildcard:'corrisponde al pattern',word:'contiene la parola intera',gte:'è maggiore o uguale a',lte:'è inferiore o uguale a',gt:'è maggiore di',lt:'è inferiore a'}
export function ruleSummary(node:RuleNode,tr:(s:string)=>string=(s=>s)):string {
  const render=(n:RuleNode,nested=false):string=>{
    if(n.type==='condition'){
      let field=fieldLabels[n.field]||n.field,operator=operatorLabels[n.operator]||n.operator
      // For multi-value fields not_contains is universal, not existential.
      if(n.operator==='not_contains'){
        const negated:Record<string,string>={recipient:'nessun destinatario',recipient_domain:'nessun dominio dei destinatari',all:'nessuno tra oggetto, mittente e corpo del messaggio'}
        if(negated[n.field]){field=negated[n.field];operator='contiene'}
      }
      const value=n.field==='size_bytes'?(n.value?`${sizeAmount(n)} ${unitFor(n)}`:tr('valore da specificare')):`“${n.value||tr('valore da specificare')}”`
      return `${tr(field)} ${tr(operator)} ${value}`
    }
    if(n.type==='not'){
      if(n.child.type==='condition'&&n.child.operator==='contains'&&!['recipient','recipient_domain','all'].includes(n.child.field))return render({...n.child,operator:'not_contains'})
      if(n.child.type==='and'||n.child.type==='or')return `${tr(n.child.type==='and'?'non si verificano tutte le condizioni':'non si verifica nessuna delle condizioni')} (${render(n.child)})`
      return `${tr('non è vero che')} (${render(n.child)})`
    }
    const phrase=n.children.map(child=>render(child,child.type==='and'||child.type==='or')).join(` ${tr(n.type==='and'?'e':'oppure')} `)
    return nested?`(${phrase})`:phrase
  }
  return render(node)
}
export function ruleNarrative(node:RuleNode,actions:{user?:string|null;group?:string|null;state?:string|null;label?:string|null;stop?:boolean},tr:(s:string)=>string):string {
  const phrases:string[]=[]
  if(actions.user)phrases.push(`${tr('assegna la PEC all’utente')} ${actions.user}`)
  if(actions.group)phrases.push(`${tr('assegna la PEC al gruppo')} ${actions.group}`)
  if(actions.state)phrases.push(`${tr('marca la PEC come')} ${tr(actions.state==='managed'?'Gestita':actions.state==='spam'?'Spam':'Da gestire')}`)
  if(actions.label)phrases.push(`${tr('applica l’etichetta')} “${actions.label}”`)
  return `${tr('Se')} ${ruleSummary(node,tr)}, ${phrases.length?phrases.join(` ${tr('e')} `):tr('specifica almeno un’azione')}${actions.stop?`; ${tr('poi salta le regole successive')}`:''}.`
}
