/** Register a network-only service worker. Never persist or replay PEC operations. */
export function initializePwa(){
  if(!window.isSecureContext||!('serviceWorker' in navigator))return
  const register=()=>{void navigator.serviceWorker.register('/service-worker.js',{scope:'/',updateViaCache:'none'}).catch(()=>{/* optional enhancement: online app remains usable */})}
  if(document.readyState==='complete')register()
  else window.addEventListener('load',register,{once:true})
}
