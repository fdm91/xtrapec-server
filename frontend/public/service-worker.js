'use strict';
// XtraPEC online-only PWA: no CacheStorage, IndexedDB, credentials or offline send queue.
self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
const offline=`<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#121827"><title>XtraPEC — Offline</title><style>body{margin:0;padding:24px;font:16px/1.5 system-ui,sans-serif;color:#e9f2ff;background:#081629}main{max-width:420px;margin:12vh auto;padding:24px;border:1px solid #27415c;border-radius:16px}h1{font-size:24px;margin-top:0}a{display:inline-block;padding:12px 16px;border-radius:8px;background:#286acc;color:white;text-decoration:none;font-weight:700}</style><main><h1>XtraPEC</h1><p>Connessione non disponibile. Riconnettiti per accedere alle PEC.</p><p lang="en">Connection unavailable. Reconnect to access your PEC messages.</p><a href="/">Riprova / Try again</a></main></html>`;
self.addEventListener('fetch',event=>{
  const req=event.request,url=new URL(req.url);
  // Only app-document navigation; API, downloads, static resources and mutations bypass the worker.
  if(req.method!=='GET'||url.origin!==self.location.origin||req.mode!=='navigate'||url.pathname!=='/')return;
  event.respondWith(fetch(req,{cache:'no-store'}).catch(()=>new Response(offline,{status:503,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}})));
});

// Privacy: never display sender, subject, mailbox or message identifiers on the lock screen.
self.addEventListener('push',event=>{let locale='it';try{if(event.data.json().locale==='en')locale='en'}catch{/* generic fallback */}event.waitUntil(self.registration.showNotification('XtraPEC',{body:locale==='en'?'New notification. Open XtraPEC to view it.':'Nuova notifica. Apri XtraPEC per consultarla.',icon:'/favicon-192.png',tag:'xtrapec-notification'}))});
self.addEventListener('notificationclick',event=>{event.notification.close();event.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(clients=>{const window=clients.find(c=>new URL(c.url).origin===self.location.origin);return window?window.focus():self.clients.openWindow('/')}))});
