import { useEffect, useState } from 'react'
import { get } from './api'
export type ThemeSettings={preset:'xtrapec'|'ocean'|'forest'|'plum'|'slate'|'custom';login_theme:'system'|'light'|'dark';primary:string;accent:string;force_theme?:boolean}
export const defaultTheme:ThemeSettings={preset:'xtrapec',login_theme:'system',primary:'#286acc',accent:'#087e78'}
export const presets={xtrapec:['#286acc','#087e78'],ocean:['#075985','#0e7490'],forest:['#166534','#047857'],plum:['#6b21a8','#9333a8'],slate:['#475569','#52647a']} as const
const hex=/^#[0-9a-f]{6}$/i
export function useThemeSettings(userTheme?:'system'|'light'|'dark',userId?:string){
  const [settings,setSettings]=useState<ThemeSettings>(defaultTheme)
  useEffect(()=>{let live=true;get<ThemeSettings>(userId?'/branding/personal-theme':'/branding/theme').then(s=>{if(live&&hex.test(s.primary)&&hex.test(s.accent))setSettings(s)}).catch(()=>{});return()=>{live=false}},[userTheme,userId])
  useEffect(()=>{
    const root=document.documentElement
    root.dataset.theme=settings.force_theme?settings.login_theme:userTheme||settings.login_theme
    root.dataset.palette=settings.preset
    // Original preset retains the existing light/dark design tokens unchanged.
    if(settings.preset==='xtrapec'){
      root.style.removeProperty('--brand-primary');root.style.removeProperty('--brand-accent')
    }else{
      root.style.setProperty('--brand-primary',hex.test(settings.primary)?settings.primary:defaultTheme.primary)
      root.style.setProperty('--brand-accent',hex.test(settings.accent)?settings.accent:defaultTheme.accent)
    }
  },[settings,userTheme])
  return [settings,setSettings] as const
}
