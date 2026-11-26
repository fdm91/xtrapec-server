const BASE='width=device-width, initial-scale=1, viewport-fit=cover'
export function applyMobileViewport(){
  const viewport=document.querySelector<HTMLMetaElement>('meta[name="viewport"]')
  if(!viewport)return
  const mobile=window.matchMedia('(pointer: coarse), (any-pointer: coarse) and (max-width: 1024px)').matches
  viewport.content=mobile?`${BASE}, maximum-scale=1, user-scalable=no`:BASE
}
export function initializeMobileViewport(){
  applyMobileViewport()
  const media=window.matchMedia('(pointer: coarse), (any-pointer: coarse) and (max-width: 1024px)')
  media.addEventListener('change',applyMobileViewport)
}
