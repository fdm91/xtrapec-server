import { UiPageTitle } from './UiPrimitives'
import { useEffect, useRef, useState } from 'react'
import { api, get, put } from '../lib/api'
import { ThemePreview } from './ThemePreview'
import { useI18n } from '../lib/i18n'
import { defaultTheme, presets, type ThemeSettings, type CardMotif, type CardMotifSettings } from '../lib/theme'
import { UiPanel, UiField, UiActionBar, UiColorInput } from './UiPrimitives'

export function BrandCustomization({revision,onChanged,notify,theme,onThemeChanged,admin,global=false,motif='aurora',motifReady=false,onMotifChanged}:{motif?:CardMotif;motifReady?:boolean;onMotifChanged?:(v:CardMotifSettings)=>void;admin:boolean;global?:boolean;revision:string|null;onChanged:(revision:string|null)=>void;notify:(message:string)=>void;theme:ThemeSettings;onThemeChanged:(theme:ThemeSettings)=>void}){
  const tr=useI18n()
  const [palette,setPalette]=useState(theme)
  const [themeBusy,setThemeBusy]=useState(false)
  const [draftMotif,setDraftMotif]=useState<CardMotif>(motif)
  const [motifBusy,setMotifBusy]=useState(false)
  useEffect(()=>setDraftMotif(motif),[motif])
  const saveMotif=async()=>{if(!motifReady||motifBusy||theme.force_theme)return;setMotifBusy(true);try{const result=await put<CardMotifSettings>('/branding/card-motif',{motif:draftMotif});onMotifChanged?.(result);notify(tr('Grafica aggiornata'))}catch(e){notify(e instanceof Error?tr(e.message):tr('Impossibile salvare la grafica'))}finally{setMotifBusy(false)}}
  useEffect(()=>{if(!global)setPalette(theme);else void get<ThemeSettings>('/branding/theme').then(setPalette).catch(e=>notify(e.message))},[theme,global,notify])
  const choose=(preset:ThemeSettings['preset'])=>setPalette(v=>preset==='custom'?{...v,preset}:{...v,preset,primary:presets[preset][0],accent:presets[preset][1]})
  const saveTheme=async(value:ThemeSettings)=>{setThemeBusy(true);try{const result=await put<ThemeSettings>(global?'/branding/theme':'/branding/personal-theme',value);setPalette(result);if(global){onThemeChanged(await get<ThemeSettings>('/branding/personal-theme'))}else onThemeChanged(result);notify(tr('Tema aggiornato'))}catch(e){notify(e instanceof Error?tr(e.message):tr('Impossibile salvare il tema'))}finally{setThemeBusy(false)}}
  const [file,setFile]=useState<File|null>(null)
  const [busy,setBusy]=useState(false)
  const input=useRef<HTMLInputElement>(null)
  const clear=()=>{setFile(null);if(input.current)input.current.value=''}
  const save=async()=>{
    if(!file||busy)return
    if(file.size>1024*1024){notify(tr('Il logo deve avere una dimensione massima di 1 MiB'));return}
    setBusy(true)
    try{
      const bytes=new Uint8Array(await file.arrayBuffer())
      let binary=''
      for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192))
      const data=await put<{revision:string}>('/branding',{image_base64:btoa(binary)})
      onChanged(data.revision);clear();notify(tr('Logo aggiornato'))
    }catch(e){notify(e instanceof Error?tr(e.message):tr('Impossibile salvare il logo'))}
    finally{setBusy(false)}
  }
  const reset=async()=>{
    if(busy)return
    setBusy(true)
    try{await api<{revision:null}>('/branding',{method:'DELETE'});onChanged(null);clear();notify(tr('Logo originale ripristinato'))}
    catch(e){notify(e instanceof Error?tr(e.message):tr('Impossibile salvare il logo'))}
    finally{setBusy(false)}
  }
  return <div className="page-stack ui-section-stack">
    {!global&&<div className="page-heading"><UiPageTitle page="customization"/></div>}
    <UiPanel title={tr(global?'Tema della piattaforma':'Tema personale')} description={tr(global?'La palette si applica al login e al portale. Il tema personale resta selezionabile nelle preferenze.':'Scegli i tuoi colori senza modificare quelli degli altri utenti.')}>
      <div className="ui-theme-editor"><div className="ui-section-stack"><UiField title={tr('Preset colori')}><select value={palette.preset} onChange={e=>choose(e.target.value as ThemeSettings['preset'])}>
        <option value="xtrapec">{tr('XtraPEC')}</option><option value="ocean">{tr('Oceano')}</option><option value="forest">{tr('Foresta')}</option><option value="plum">{tr('Prugna')}</option><option value="slate">{tr('Ardesia')}</option><option value="custom">{tr('Personalizzato')}</option>
      </select></UiField>
      <div className="ui-grid-two"><UiColorInput label={tr('Colore primario')} value={palette.primary} onChange={primary=>setPalette(v=>({...v,preset:'custom',primary}))}/><UiColorInput label={tr('Colore accento')} value={palette.accent} onChange={accent=>setPalette(v=>({...v,preset:'custom',accent}))}/></div>
      {global&&<UiField title={tr('Aspetto della schermata di accesso')}><select value={palette.login_theme} onChange={e=>setPalette(v=>({...v,login_theme:e.target.value as ThemeSettings['login_theme']}))}><option value="system">{tr('Sistema')}</option><option value="light">{tr('Chiaro')}</option><option value="dark">{tr('Scuro')}</option></select></UiField>}
      {global&&<label className="ui-checkline"><input type="checkbox" checked={!!palette.force_theme} onChange={e=>setPalette(v=>({...v,force_theme:e.target.checked}))}/>{tr('Imponi il tema a tutti gli utenti')}</label>}
      {!global&&theme.force_theme&&<p>{tr('Tema imposto dall’amministratore')}</p>}
      <UiActionBar><button type="button" className="btn btn-secondary" disabled={themeBusy||(!global&&!!theme.force_theme)} onClick={()=>void saveTheme(defaultTheme)}>{tr('Ripristina tema originale')}</button><button type="button" className="btn btn-primary" disabled={themeBusy||(!global&&!!theme.force_theme)} onClick={()=>void saveTheme(palette)}>{tr('Salva tema')}</button></UiActionBar>
      {!global&&<><UiField title={tr('Grafica delle schede')}><select value={draftMotif} disabled={!motifReady||motifBusy||!!theme.force_theme} onChange={e=>setDraftMotif(e.target.value as CardMotif)}><option value="aurora">{tr('Aurora')}</option><option value="bubbles">{tr('Bubbles')}</option><option value="none">{tr('Nessun tema')}</option><option value="eclipse">{tr('Eclipse')}</option></select></UiField><UiActionBar><button type="button" className="btn btn-secondary" disabled={!motifReady||motifBusy||!!theme.force_theme||draftMotif===motif} onClick={()=>void saveMotif()}>{tr('Salva grafica')}</button></UiActionBar></>}
      </div><ThemePreview theme={palette} motif={global||theme.force_theme?'aurora':draftMotif}/></div>
    </UiPanel>
    {admin&&global&&<UiPanel title={tr('Logo della sidebar')}>
      <div className="ui-brand-preview">
        <img src={revision?`/api/v1/branding/logo?v=${encodeURIComponent(revision)}`:'/xtrapec-wide.png'} alt={tr('Anteprima logo')} />
      </div>
      <UiField title={tr('Carica logo')} hint={tr('PNG, JPEG o WebP. Massimo 1 MiB e 1600 × 600 pixel.')}>
        <input type="file" accept="image/png,image/jpeg,image/webp" ref={input} disabled={busy} onChange={e=>setFile(e.target.files?.[0]||null)}/>
      </UiField>
      <UiActionBar>
        <button type="button" className="btn btn-secondary" disabled={busy||!revision} onClick={()=>void reset()}>{tr('Ripristina logo originale')}</button>
        <button type="button" className="btn btn-primary" disabled={busy||!file} onClick={()=>void save()}>{tr(busy?'Salvataggio...':'Salva logo')}</button>
      </UiActionBar>
    </UiPanel>}
  </div>
}
