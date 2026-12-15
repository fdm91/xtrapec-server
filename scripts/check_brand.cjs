const fs=require('fs');
const path=require('path');
const root=path.resolve(__dirname,'..');
const version=JSON.parse(fs.readFileSync(path.join(root,'frontend/package.json'),'utf8')).version;
const expectFiles=[
  'frontend/public/xtrapec-icon.png','frontend/public/xtrapec-wide.png',
  'frontend/public/favicon.ico','frontend/public/favicon-192.png',
  'assets/xtrapec-icon.png','assets/xtrapec-wide.png',
  'docs/content/assets/xtrapec-icon.png','docs/content/assets/xtrapec-wide.png',
  'frontend/public/manifest.webmanifest'];
for (const f of expectFiles){if(!fs.existsSync(path.join(root,f)))throw Error('Missing XtraPEC branding asset: '+f);}
for (const name of ['frontend/src/App.tsx','frontend/src/components/Brand.tsx','frontend/index.html','backend/app/main.py','docs/mkdocs.yml']){
 const s=fs.readFileSync(path.join(root,name),'utf8');
 if(!s.includes('XtraPEC'))throw Error('Missing XtraPEC product name: '+name);
 if(/MegaPEC/.test(s))throw Error('Outdated visible brand in: '+name);
}
// Verify the current release templates, not obsolete deployment definitions.
for(const profile of ['integrated','external']){
 const file=path.join(root,'release','first-public','templates','compose.'+profile+'.yaml');
 const s=fs.readFileSync(file,'utf8');
 if(!s.includes('XTRAPEC_API_IMAGE:?')||!s.includes('XTRAPEC_WEB_IMAGE:?'))throw Error('Missing explicit image references: '+file);
 if(/megapec_(postgres|mail)_data|container_name:|\bbuild:/.test(s))throw Error('Unsafe legacy/development template: '+file);
 if(profile==='integrated'&&!s.includes('XTRAPEC_POSTGRES_IMAGE:?'))throw Error('Missing explicit PostgreSQL image reference: '+file);
}
const settings=fs.readFileSync(path.join(root,'backend/app/config.py'),'utf8');
if(!settings.includes("postgres_db: str = 'megapec'")||!settings.includes("postgres_user: str = 'megapec'"))throw Error('Legacy database defaults changed');
const html=fs.readFileSync(path.join(root,'frontend/index.html'),'utf8');
if(!html.includes('favicon-32.png'))throw Error('Favicon not connected');
console.log('XtraPEC branding, icons and legacy-stack compatibility: OK');

const brand=fs.readFileSync(path.join(root,'frontend/src/components/Brand.tsx'),'utf8');
const footer=brand.split('export function AppFooter(')[1]||'';
if(footer.split("tr('Versione "+version+"')").length!==3||!footer.includes('© 2026 xtraPEC')||!footer.includes(`<a className="footer-attribution" href="https://github.com/fdm91" target="_blank" rel="noopener noreferrer">{tr('Developed by FDM91')}</a>`)||!footer.includes('src="/xtrapec-icon.png"')||footer.includes('branding/logo'))throw Error('Missing or mutable static footer attribution');
const appText=fs.readFileSync(path.join(root,'frontend/src/App.tsx'),'utf8');
if(!appText.includes("tr('v"+version+"')"))throw Error('Login chip and package version differ');
if(!footer.includes('authenticated=false')||!footer.includes('authenticated?<button')||!footer.includes('authenticated&&versionOpen&&<VersionDialog')||(appText.match(/<AppFooter authenticated admin=\{user\.role===\x27admin\x27\}\/>/g)||[]).length!==1)throw Error('Version dialog must be available only in the authenticated workspace');
