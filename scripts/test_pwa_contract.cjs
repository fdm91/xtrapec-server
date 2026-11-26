/* Isolated contract tests. Not service worker installation in a real browser. */
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
let ts;try{ts=require(require.resolve('typescript',{paths:[require('node:path').resolve(__dirname,'../frontend')]}))}catch{ts=require('typescript')}
async function main(){
  const listeners=new Map(); let fail=false, requests=0, installed=false, claimed=false, displayed=null, opened=null;
  const self={location:{origin:'https://xtrapec.test'},addEventListener:(n,fn)=>listeners.set(n,fn),skipWaiting:async()=>{installed=true},registration:{showNotification:async(title,options)=>{displayed={title,options}}},clients:{claim:async()=>{claimed=true},matchAll:async()=>[],openWindow:async url=>{opened=url}}};
  vm.runInNewContext(fs.readFileSync('frontend/public/service-worker.js','utf8'),{self,URL,Response,fetch:async(req,opts)=>{requests++;assert.equal(opts.cache,'no-store');if(fail)throw Error('offline');return new Response('online')}});
  for(const k of ['install','activate']){let promise;listeners.get(k)({waitUntil:p=>promise=p});await promise}assert.ok(installed&&claimed);
  function dispatch(url,method='GET',mode='navigate'){let result;listeners.get('fetch')({request:{url,method,mode},respondWith:p=>result=p});return result;}
  for(const [path,method,mode] of [['/api/test','GET','cors'],['/api/test','POST','cors'],['/api/download','GET','navigate'],['/assets/app.js','GET','cors'],['/','POST','navigate'],['/','GET','cors']])assert.equal(dispatch('https://xtrapec.test'+path,method,mode),undefined);
  assert.equal(dispatch('https://other.test/'),undefined);assert.equal(requests,0);
  assert.equal(await (await dispatch('https://xtrapec.test/')).text(),'online');fail=true;
  const offline=await dispatch('https://xtrapec.test/');assert.equal(offline.status,503);assert.equal(offline.headers.get('Cache-Control'),'no-store');assert.match(await offline.text(),/Connessione non disponibile/);fail=false;assert.equal(await(await dispatch('https://xtrapec.test/')).text(),'online');assert.equal(requests,3);
  // Generic copy is intentional: notifications may represent more than new PEC.
  // IT and EN must never expose payload fields on a locked device.
  for(const [data,expected] of [
    [{json:()=>({locale:'en',subject:'secret-subject',mailbox:'private-mailbox',sender:'private-sender',message_id:'private-id'})},'New notification. Open XtraPEC to view it.'],
    [{json:()=>({locale:'it',subject:'secret-subject',mailbox:'private-mailbox',sender:'private-sender',message_id:'private-id'})},'Nuova notifica. Apri XtraPEC per consultarla.'],
    [{json:()=>({locale:'unknown',subject:'secret-subject'})},'Nuova notifica. Apri XtraPEC per consultarla.'],
    [{json:()=>{throw Error('malformed payload')}},'Nuova notifica. Apri XtraPEC per consultarla.'],
    [null,'Nuova notifica. Apri XtraPEC per consultarla.']]){
    let pushPromise;listeners.get('push')({data,waitUntil:p=>pushPromise=p});await pushPromise;
    assert.equal(displayed.title,'XtraPEC');assert.equal(displayed.options.body,expected);
    for(const forbidden of ['secret-subject','private-mailbox','private-sender','private-id'])assert.ok(!JSON.stringify(displayed).includes(forbidden));
  }
  let clickPromise;listeners.get('notificationclick')({notification:{close(){}},waitUntil:p=>clickPromise=p});await clickPromise;assert.equal(opened,'/');
  const meta={content:''};const store=new Map();let coarse=true;
  const box={document:{querySelector:()=>meta},window:{matchMedia:()=>({matches:coarse,addEventListener(){}})},localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)}};
  const compiled=ts.transpileModule(fs.readFileSync('frontend/src/lib/mobileViewport.ts','utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText.replace(/export /g,'');vm.createContext(box);vm.runInContext(compiled,box);
  vm.runInContext('applyMobileViewport()',box);assert.match(meta.content,/user-scalable=no/);const touchViewport=meta.content;store.set('xtrapec-mobile-allow-zoom','1');vm.runInContext('applyMobileViewport()',box);assert.equal(meta.content,touchViewport);assert.match(meta.content,/maximum-scale=1/);coarse=false;vm.runInContext('applyMobileViewport()',box);assert.doesNotMatch(meta.content,/maximum-scale/);
  const manifest=JSON.parse(fs.readFileSync('frontend/public/manifest.webmanifest','utf8'));assert.equal(manifest.display,'standalone');assert.equal(manifest.start_url,'/');assert.equal(manifest.scope,'/');for(const icon of manifest.icons){const png=fs.readFileSync('frontend/public'+icon.src);assert.equal(png.readUInt32BE(16)+'x'+png.readUInt32BE(20),icon.sizes)}assert.ok(manifest.icons.some(i=>i.purpose==='maskable'));
  console.log('PASS isolated PWA contracts: manifest/icon dimensions, fixed mobile viewport, worker lifecycle, network-only GET, bypass API/downloads/mutations, offline 503 and reconnect, generic push payload and notification click');
}
main().catch(e=>{console.error(e);process.exitCode=1});
