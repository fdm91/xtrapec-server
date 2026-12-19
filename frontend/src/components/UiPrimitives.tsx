import { useEffect, useLayoutEffect, useId, useRef, useState, cloneElement, isValidElement, type ReactElement, type ReactNode, type InputHTMLAttributes } from 'react'
import { ChevronDown, MoreHorizontal, Info, Search, X, SlidersHorizontal } from 'lucide-react'
import { createPortal } from 'react-dom'
import { useI18n, useLocale } from '../lib/i18n'
import { pageTitle, type Page } from '../lib/pageNames'
import { installDialogFocus } from '../lib/dialogFocus'

/** Shared layout primitives; all visual values live in styles/tokens.css and components.css. */
export function UiPanel({title,description,actions,children,className='',embedded=false}:{title?:string;description?:string;actions?:ReactNode;children:ReactNode;className?:string;embedded?:boolean}){
  return <section className={`${embedded?'ui-embedded-panel':'surface-panel ui-panel'} ${className}`}>
    {(title||description||actions)&&<header className="ui-panel-heading">
      <div className="ui-panel-heading-copy">{title&&(embedded?<h3>{title}</h3>:<h2>{title}</h2>)}{description&&<p>{description}</p>}</div>
      {actions&&<div className="ui-panel-heading-actions">{actions}</div>}
    </header>}
    {children}
  </section>
}
export function UiPageTitle({page}:{page:Page}){
  return <h1>{pageTitle(useLocale(),page)}</h1>
}

/** Non-interactive contextual tooltip. Desktop hover closes immediately on exit;
 * keyboard focus and touch have equivalent access. No modal or focus trap. */
export function UiHelp({title,description,badge}:{title:string;description:string;badge?:{label:string;className:string}}){
  const tr=useI18n(),[open,setOpen]=useState(false),id=useId()
  const trigger=useRef<HTMLButtonElement>(null),tip=useRef<HTMLDivElement>(null)
  const [position,setPosition]=useState({top:0,left:0})
  useLayoutEffect(()=>{
    if(!open||!trigger.current||!tip.current)return
    const a=trigger.current.getBoundingClientRect(),b=tip.current.getBoundingClientRect(),inset=12,gap=8
    const left=Math.max(inset,Math.min(a.left,window.innerWidth-b.width-inset))
    const top=Math.max(inset,Math.min(a.bottom+gap+b.height<=window.innerHeight-inset?a.bottom+gap:a.top-gap-b.height,window.innerHeight-b.height-inset))
    setPosition({top,left})
  },[open,description,title])
  useEffect(()=>{
    if(!open)return
    const outside=(e:PointerEvent)=>{if(!trigger.current?.contains(e.target as Node))setOpen(false)}
    const escape=(e:KeyboardEvent)=>{if(e.key==='Escape')setOpen(false)}
    const close=()=>setOpen(false)
    document.addEventListener('pointerdown',outside);document.addEventListener('keydown',escape)
    window.addEventListener('resize',close);window.addEventListener('scroll',close,true)
    return()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape);window.removeEventListener('resize',close);window.removeEventListener('scroll',close,true)}
  },[open])
  return <><button ref={trigger} className={badge?badge.className:"ui-help-trigger"} type="button" aria-label={`${tr('Informazioni su')} ${title}`} aria-describedby={open?id:undefined}
    onPointerEnter={e=>{if(e.pointerType!=='touch')setOpen(true)}} onPointerLeave={e=>{if(e.pointerType!=='touch')setOpen(false)}}
    onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))setOpen(true)}} onBlur={()=>setOpen(false)}
    onPointerUp={e=>{if(e.pointerType==='touch')setOpen(v=>!v)}} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();setOpen(v=>!v)}}}>
    {badge?badge.label:<Info size={16} aria-hidden="true"/>}</button>{open&&createPortal(<div ref={tip} role="tooltip" id={id} className="ui-help-tooltip" style={position}><strong>{title}</strong><p>{description}</p></div>,document.body)}</>
}
export function UiField({title,children,hint,help,span}:{title:string;children:ReactNode;hint?:string;help?:string;span?:'full'}){
  const id=useId(),classes=`field ui-field${span==='full'?' ui-field-full':''}`
  if(help&&isValidElement(children))return <div className={classes}><div className="ui-field-label"><label htmlFor={id}>{title}</label><UiHelp title={title} description={help}/></div>{cloneElement(children as ReactElement<{id?:string}>,{id})}{hint&&<small>{hint}</small>}</div>
  return <label className={classes}><span>{title}</span>{children}{hint&&<small>{hint}</small>}</label>
}
export function UiFieldActionRow({children}:{children:ReactNode}){return <div className="ui-field-action-row">{children}</div>}
export function UiActionBar({children}:{children:ReactNode}){return <div className="ui-action-bar">{children}</div>}

export function UiSearchInput(props:Omit<InputHTMLAttributes<HTMLInputElement>,'type'>){
  return <span className="search-box"><Search size={17} aria-hidden="true"/><input {...props} type="search"/></span>
}

/** Shared structured data cells and key/value details. */
export function UiStackedCell({primary,secondary,children}:{primary:ReactNode;secondary?:ReactNode;children?:ReactNode}){
  return <div className="ui-stacked-cell"><strong>{primary}</strong>{secondary!=null&&<small className="ui-help-text">{secondary}</small>}{children}</div>
}
export function UiDetailList({items}:{items:{label:string;value:ReactNode;wide?:boolean}[]}){
  return <dl className="ui-detail-list">{items.map((item,i)=><div key={i} className={item.wide?'ui-detail-wide':undefined}><dt>{item.label}</dt><dd>{item.value}</dd></div>)}</dl>
}

/** Shared modal with a single informational action; also usable from a drawer. */
export function UiInfoDialog({title,description,children,onClose,confirmLabel,onConfirm,compact=false,positive=false}:{title:string;description?:string;children?:ReactNode;onClose:()=>void;confirmLabel?:string;onConfirm?:()=>void;compact?:boolean;positive?:boolean}){
  const tr=useI18n(),ref=useDialogFocus<HTMLElement>(true,onClose)
  return createPortal(<div className="action-modal-backdrop" role="presentation" onMouseDown={e=>{if(e.target===e.currentTarget)onClose()}}><section className={`action-modal surface-panel ui-section-stack${compact?' ui-compact-dialog':children?' ui-detail-dialog':''}`} ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title}><div className="panel-head"><h2>{title}</h2><button type="button" className="icon-button" onClick={onClose} aria-label={tr('Chiudi')}><X size={20}/></button></div>{description&&<p>{description}</p>}{children}<UiActionBar>{onConfirm?<><button type="button" className="btn btn-secondary" onClick={onClose}>{tr('Annulla')}</button><button type="button" className={`btn ${positive?'btn-primary':'btn-danger'}`} onClick={onConfirm}>{confirmLabel}</button></>:<button type="button" className="btn btn-primary" onClick={onClose}>{tr('Chiudi')}</button>}</UiActionBar></section></div>,document.body)
}

/** Shared action menu: real popup, not an inline row of buttons, and never clipped by tables. */
export function UiActionMenu({items,label='Azioni'}:{label?:string;items:{label:string;onClick:()=>void;danger?:boolean;disabled?:boolean}[]}){
  const [open,setOpen] = useState(false)
  const [position,setPosition] = useState({top:0,left:0})
  const root=useRef<HTMLDivElement>(null)
  const popup=useRef<HTMLDivElement>(null)
  const toggle=()=>{
    if(!open&&root.current){
      const r=root.current.getBoundingClientRect()
      setPosition({top:Math.max(12,Math.min(r.bottom+6,window.innerHeight-(items.length*44+24))),left:Math.max(12,Math.min(r.right-210,window.innerWidth-222))})
    }
    setOpen(v=>!v)
  }
  useEffect(()=>{
    if(!open)return
    const outside=(event:PointerEvent)=>{
      if(!root.current?.contains(event.target as Node)&&!popup.current?.contains(event.target as Node))setOpen(false)
    }
    const escape=(event:KeyboardEvent)=>{if(event.key==='Escape'){setOpen(false);root.current?.querySelector('button')?.focus()}}
    const scroll=(event:Event)=>{if(!(event.target instanceof Node)||!popup.current?.contains(event.target))setOpen(false)}
    const resize=()=>setOpen(false)
    popup.current?.querySelector<HTMLButtonElement>('button:not(:disabled)')?.focus()
    document.addEventListener('pointerdown',outside)
    document.addEventListener('keydown',escape)
    window.addEventListener('scroll',scroll,true)
    window.addEventListener('resize',resize)
    return()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape);window.removeEventListener('scroll',scroll,true);window.removeEventListener('resize',resize)}
  },[open])
  return <div className="ui-action-dropdown" ref={root}>
    <button type="button" className="btn btn-secondary btn-sm" aria-expanded={open} aria-haspopup="true" onClick={toggle}><MoreHorizontal size={16}/>{label}</button>
    {open&&createPortal(<div className="ui-action-dropdown-menu" role="group" aria-label={label} ref={popup} style={{top:position.top,left:position.left,maxHeight:Math.max(48,window.innerHeight-position.top-12)}}>
      {items.map((item,i)=><button key={i} type="button" className={`ui-action-dropdown-item${item.danger?' danger':''}`} disabled={item.disabled} onClick={()=>{setOpen(false);root.current?.querySelector('button')?.focus();item.onClick()}}>{item.label}</button>)}
    </div>,document.body)}
  </div>
}

/** Details with one content wrapper and consistent spacing, regardless of page. */
export function UiDisclosure({title,children,help,className='',onToggle}:{title:string;children:ReactNode;help?:string;className?:string;onToggle?:(open:boolean)=>void}){
  return <details className={`ui-disclosure ${className}`} onToggle={event=>onToggle?.(event.currentTarget.open)}><summary>{title}{help&&<span className="ui-disclosure-help" onClick={e=>{e.preventDefault();e.stopPropagation()}}><UiHelp title={title} description={help}/></span>}</summary><div className="ui-disclosure-body">{children}</div></details>
}

/** One DOM for desktop and mobile. Desktop content is always available; mobile starts collapsed. */
export function UiResponsiveDisclosure({title,children,forceOpen=false,className=''}:{title:string;children:ReactNode;forceOpen?:boolean;className?:string}){
  const [open,setOpen]=useState(false)
  const id=useId()
  const expanded=open||forceOpen
  return <div className={`ui-responsive-disclosure ${className}`} data-open={expanded?'true':'false'}>
    <button type="button" className="btn btn-secondary ui-responsive-trigger" aria-expanded={expanded} aria-controls={id} disabled={forceOpen} onClick={()=>setOpen(v=>!v)}>
      <span>{title}</span><ChevronDown size={16} aria-hidden="true"/>
    </button>
    <div id={id} className="ui-responsive-body">{children}</div>
  </div>
}

/** Compact native color input; keyboard-accessible, with a bounded swatch. */
export function UiColorInput({label,ariaLabel,value,onChange}:{label:string;ariaLabel?:string;value:string;onChange:(value:string)=>void}){
  return <label className="ui-color-field"><span>{label}</span><input className="ui-color-input" type="color" aria-label={ariaLabel||label} value={value} onChange={e=>onChange(e.target.value)}/></label>
}

/** Use for every modal/drawer. Keep async close guards current without reinitializing focus. */
export function useDialogFocus<T extends HTMLElement>(active:boolean,onClose:()=>void,busy=false){
  const dialog=useRef<T>(null)
  const callbacks=useRef({onClose,busy})
  callbacks.current={onClose,busy}
  useEffect(()=>{
    if(!active||!dialog.current)return
    return installDialogFocus(dialog.current,()=>callbacks.current.onClose(),()=>!callbacks.current.busy)
  },[active])
  return dialog
}

/** Shared compact filter entry; filters stay in parent state and retain their apply semantics. */
export function UiFilterDialog({title,children,onOpen,className=''}:{title:string;children:ReactNode|((close:()=>void)=>ReactNode);onOpen?:()=>void;className?:string}){
 const tr=useI18n(),[open,setOpen]=useState(false)
 return <div className={`ui-filter-entry ${className}`}><button type="button" className="btn btn-secondary btn-sm" aria-haspopup="dialog" aria-expanded={open} onClick={()=>{onOpen?.();setOpen(true)}}><SlidersHorizontal size={16}/>{title}</button>{open&&<UiInfoDialog title={tr('Filtri')} onClose={()=>setOpen(false)}><div className="ui-section-stack">{typeof children==='function'?children(()=>setOpen(false)):children}</div></UiInfoDialog>}</div>
}
