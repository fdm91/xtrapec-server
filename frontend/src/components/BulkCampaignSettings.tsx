import { useEffect, useState } from 'react'
import { get, put } from '../lib/api'
import { useI18n } from '../lib/i18n'
import { UiField, UiPanel, UiHelp, UiActionBar } from './UiPrimitives'

type Config={enabled:boolean;min_interval_seconds:number}
export function BulkCampaignSettings({notify}:{notify:(message:string)=>void}){
  const tr=useI18n()
  const [data,setData]=useState<Config>({enabled:false,min_interval_seconds:30})
  const [busy,setBusy]=useState(false)
  useEffect(()=>{void get<Config>('/bulk-campaigns/settings').then(setData).catch(e=>notify(String(e)))},[notify])
  const save=async()=>{
    if(data.enabled&&!window.confirm(tr('Abilitare gli invii massivi sul worker?')))return
    setBusy(true)
    try{setData(await put<Config>('/bulk-campaigns/settings',data));notify(tr('Impostazioni invii massivi salvate'));window.dispatchEvent(new Event('xtrapec-bulk-changed'))}
    catch(e){notify(String(e))}finally{setBusy(false)}
  }
  return <UiPanel embedded>
    <div className="ui-grid-two">
      <div className="ui-field-label"><label className="ui-checkline ui-checkline-plain"><input type="checkbox" checked={data.enabled} onChange={e=>setData(v=>({...v,enabled:e.target.checked}))}/>{tr('Abilita invii massivi')}</label><UiHelp title={tr('Abilita invii massivi')} description={`${tr('L’abilitazione è globale. Gli utenti necessitano anche del permesso esplicito per casella.')} ${tr('Gli invii restano disabilitati finché non confermi queste impostazioni. Una PEC separata per destinatario.')}`}/></div>
      <UiField title={tr('Intervallo minimo tra PEC (secondi)')} help={tr('Pausa minima tra due tentativi della stessa campagna, da 10 a 3600 secondi. Il worker può introdurre ulteriori attese.') }><input type="number" min={10} max={3600} value={data.min_interval_seconds} onChange={e=>setData(v=>({...v,min_interval_seconds:Number(e.target.value)}))}/></UiField>
    </div>
    <UiActionBar><button className="btn btn-primary" type="button" disabled={busy} onClick={()=>void save()}>{tr('Salva impostazioni')}</button></UiActionBar>
  </UiPanel>
}
