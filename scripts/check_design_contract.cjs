#!/usr/bin/env node
'use strict'
/* Mandatory reusable CSS system gate; do not duplicate buttons, fields or badges per page. */
const fs=require('node:fs'),path=require('node:path')
const root=path.resolve(__dirname,'..'); const read=x=>fs.readFileSync(path.join(root,x),'utf8')
const checks=[
 ['docs/UX_UI_DESIGN_SYSTEM.md','Contratto di design system e CSS'],
 ['frontend/src/styles/tokens.css','--ui-control-height'],
 ['frontend/src/styles/components.css','.btn-primary'],
 ['frontend/src/components/LabelBadge.tsx','labelStyle'],
 ['frontend/src/components/MailboxPermissions.tsx','PrincipalSearch'],
 ['frontend/src/components/PrincipalSearch.tsx','paginated=true'],
 ['frontend/src/lib/display.ts','labelContrast'],
 ['frontend/src/App.tsx','message-action-trigger'],
 ['frontend/src/App.tsx','<MailHtmlView'],
 ['frontend/src/components/MailHtmlView.tsx','message-html'],
 ['frontend/src/App.tsx','<BodyComposer']
]
for(const [file,token] of checks) if(!read(file).includes(token)) throw Error('Design contract missing '+file+' :: '+token)
const main=read('frontend/src/main.tsx')
for(const file of ["'./styles.css'","'./styles/tokens.css'","'./styles/components.css'"])
 if(!main.includes(file)) throw Error('Missing shared CSS import '+file)
if(!(main.indexOf("'./styles.css'")<main.indexOf("'./styles/tokens.css'") && main.indexOf("'./styles/tokens.css'")<main.indexOf("'./styles/components.css'")))
 throw Error('Shared styles must follow legacy style, tokens before components')
const css=read('frontend/src/styles/components.css')
for(const cls of ['btn-primary','btn-danger','btn-secondary','label-chip','ui-checkline','ui-form-grid','principal-picker','message-menu','message-html']){
  const count=(css.match(new RegExp('\\.'+cls+'\\s*\\{','g'))||[]).length
  if(count!==1 && !(count===2 && ['message-menu','message-html'].includes(cls)))throw Error(`${cls} has ${count} declarations in shared CSS, expected one base declaration and optional responsive override`)
}
if(['frontend/src/App.tsx','frontend/src/components/MailHtmlView.tsx','frontend/src/components/BodyComposer.tsx'].some(f=>/dangerouslySetInnerHTML/.test(read(f))))throw Error('Untrusted message HTML must not enter main application DOM')
// Beta.11: enforce the canonical UX ownership instead of page-specific style drift.
const primitives=read('frontend/src/components/UiPrimitives.tsx')
for(const name of ['UiPanel','UiField','UiActionBar'])if(!primitives.includes(`function ${name}(`))throw Error('Missing shared React primitive '+name)
const contract=read('docs/UX_UI_DESIGN_SYSTEM.md')
for(const marker of ['v1.1','v1.2','Audit','UiPanel','can_bulk_send','Desktop','UiActionMenu','notifiche'])if(!contract.includes(marker))throw Error('UX contract is incomplete: '+marker)
const app=read('frontend/src/App.tsx')
for(const snippet of ["id:'bulk' as Page, icon:MailPlus, area:'workspace'","page === 'admin'","<SystemMailAdmin",'<AuditWorkspace','<UsersAdminPage','ui-quota-meter','contactSender'])
 if(!app.includes(snippet))throw Error('UI route/visual consistency missing: '+snippet)
if((app.match(/<SystemMailAdmin/g)||[]).length!==1)throw Error('System SMTP must be rendered once inside Administration')
for(const file of ['frontend/src/components/AuditWorkspace.tsx','frontend/src/components/UsersAdminPage.tsx',
 'frontend/src/components/BulkCampaignsPage.tsx','frontend/src/components/BulkCampaignSettings.tsx'])
 if(!read(file).includes('ui-')) throw Error('New UI must use shared layout primitives: '+file)
const audit=read('frontend/src/components/AuditWorkspace.tsx')
for(const marker of ['<UiDisclosure','UiPanel','<UiActionBar','exportFiltered'])if(!audit.includes(marker))throw Error('Audit progressive-disclosure UX incomplete: '+marker)
const css11=read('frontend/src/styles/components.css')
for(const cls of ['ui-panel','ui-audit-filter-grid','ui-campaign-editor','ui-quota-meter','ui-grid-two'])
 if(!css11.includes('.'+cls))throw Error('Missing shared CSS primitive '+cls)
for(const [file,token] of [['frontend/src/components/UiPrimitives.tsx','UiActionMenu'],['frontend/src/components/UserPermissionsModal.tsx','RightsEditor'],['frontend/src/components/NotificationPreferences.tsx','email-preferences'],['frontend/src/components/MailboxQuotaDashboard.tsx','/mailboxes/quota/refresh']]) {
 if(!read(file).includes(token))throw Error('Beta.12 shared UX contract missing '+file)
}
// Beta.14 regression contract: all IMAP panels MUST use the shared padded
// UiPanel (not a bare <section>); the new-mailbox discovery is a UiPanel too.
for (const file of ['frontend/src/components/MailboxFolderPanel.tsx','frontend/src/components/MailboxArchivePanel.tsx']) {
 const component=read(file)
 if(!/return\s*<UiPanel[\s\S]*className="ui-folder-panel"/.test(component))
   throw Error('IMAP settings are not wrapped in shared padded UiPanel: '+file)
 if(/return\s*<section\b/.test(component))throw Error('Bare IMAP panel prohibited: '+file)
}
const folderUI=read('frontend/src/components/MailboxFolderPanel.tsx')
const archiveUI=read('frontend/src/components/MailboxArchivePanel.tsx')
if(!folderUI.includes("tr('Rileva cartelle della PEC')") || !archiveUI.includes("tr('Rileva cartelle archivio')"))
 throw Error('Ambiguous IMAP detection buttons')
if(!/<UiPanel[^>]*>\s*<ImapFolderDiscovery/.test(app))throw Error('New mailbox IMAP mapping must be inside shared UiPanel')
for (const cls of ['ui-folder-panel','ui-message-advanced','ui-color-input','ui-list-filters'])
 if (!css.includes('.'+cls))throw Error('Missing shared Beta.14 UI primitive: '+cls)
if(!read('frontend/src/components/Extras.tsx').includes("tr('Salva colore')"))
 throw Error('Label color must be editable from UI')
const api=read('backend/app/routes/messages.py')
for (const parameter of ['label_id:', 'label_state:', 'sender:', 'recipient:', 'subject:', 'source:'])
 if(!api.includes(parameter))throw Error('Missing server-side message filter: '+parameter)

for(const marker of ['Design Policy v2.1','--ui-section-gap','UiDisclosure','UiColorInput','AGENTS.md','200%','Developed by FDM91'])if(!contract.includes(marker))throw Error('Design policy incomplete: '+marker)
for(const name of ['UiDisclosure','UiColorInput'])if(!primitives.includes(`function ${name}(`))throw Error('Missing '+name)
for(const token of ['.ui-disclosure-body','--ui-card-padding','.page-stack,.ui-section-stack','input.ui-color-input','.app-footer','.footer-brand'])if(!css.includes(token))throw Error('Missing layout primitive '+token)
if(!read('AGENTS.md').includes('docs/UX_UI_DESIGN_SYSTEM.md'))throw Error('Missing mandatory agent entrypoint')
if(!app.includes('<MailboxPermissions')||!/<div className="ui-section-stack">\s*(?:\{user\.installation_mode[^\n]*?\?:?|[^\n]*?)?<MailboxPermissions[\s\S]*?<MailboxArchivePanel/.test(app))throw Error('IMAP panels require a shared spaced parent')
if(!app.includes('<UiDisclosure className="ui-message-advanced"'))throw Error('Message advanced filters must use UiDisclosure')
const brand=read('frontend/src/components/Brand.tsx');if(!brand.includes('className="footer-brand"')||!brand.includes('Developed by FDM91'))throw Error('Static attribution missing')
// Shared workflow and role matrix contract (beta.16).
for(const marker of ["setState(options?.state??'')","summary.offline_count>0","tr('Gestite')"])if(!app.includes(marker))throw Error('Workflow or offline KPI contract missing: '+marker)
if(/read_filter|is_read|Non letti da te/.test(app))throw Error('PEC read/unread workflow must not return to the UI')
for(const marker of ['RightsMatrix','UiField','UiActionBar'])if(!read('frontend/src/components/RightsEditor.tsx').includes(marker))throw Error('Shared role matrix contract missing '+marker)
require('./audit_ui_source.cjs')
console.log('[design-system] PASS: shared components/tokens, one canonical class definition with strict IMAP panel semantics and server-side filters')
// v2.2: every data table must actually reflow, with localized cell labels.
require('./mobile_table_inventory.cjs')
if(!contract.includes('Design Policy v2.2')||!primitives.includes('function UiResponsiveDisclosure('))throw Error('Missing mandatory mobile/PWA contract')
if(!app.includes('<UiFilterDialog className="ui-message-filter-shell"'))throw Error('Messages must group standard and advanced filters in shared dialog')

const idAdmin=fs.readFileSync(path.join(root,'frontend/src/components/IdentityAdmin.tsx'),'utf8')
if(idAdmin.includes('showLdap')||idAdmin.includes('setShowLdap'))throw Error('LDAP editor must open directly')
for(const title of ['Il tuo profilo','Protezione account']){if(app.includes(`<h2>{tr("${title}")}</h2>`))throw Error('Duplicated settings heading: '+title)}

// v2.5: one page/dialog title, shared informational help, aligned controls.
for(const f of ['frontend/src/App.tsx',...fs.readdirSync(path.join(root,'frontend/src/components')).filter(f=>f.endsWith('.tsx')).map(f=>'frontend/src/components/'+f)]){
 if(/className=["']eyebrow["']/.test(read(f)))throw Error('Redundant eyebrow in '+f)
}
for(const marker of ['Design Policy v2.5','UiHelp','UiFieldActionRow'])if(!contract.includes(marker))throw Error('Missing v2.5 policy: '+marker)
for(const marker of ['function UiHelp(','function UiFieldActionRow(','role="tooltip"'])if(!primitives.includes(marker))throw Error('Missing accessible shared UI primitive: '+marker)
if(!read('frontend/src/components/StrongAuthAdmin.tsx').includes('<UiFieldActionRow>'))throw Error('Policy buttons must align to fields')
if(!app.includes('<OperationsAdmin notify={notify}/>')||/UiDisclosure title=\{tr\('Monitoraggio e integrità'\)\}/.test(app))throw Error('Health panel must remain visible')
require('./audit_spacing_030b22.cjs')

if(app.includes("offlineOnly")||app.includes("personal_read"))throw Error("Removed mailbox filter or acknowledgement returned")

// beta.25: all genuine text search fields share UiSearchInput and static donation is footer-only.
{ const fs25=require('node:fs'), path25=require('node:path'); const root25=path25.resolve(__dirname,'../frontend/src');
  const walk25=(dir)=>fs25.readdirSync(dir,{withFileTypes:true}).flatMap(d=>d.isDirectory()?walk25(path25.join(dir,d.name)):[path25.join(dir,d.name)]);
  for(const f of walk25(root25).filter(x=>x.endsWith('.tsx'))){const s=fs25.readFileSync(f,'utf8'); if(!f.endsWith('UiPrimitives.tsx')&&/type=["']search["']|className=["']search-box["']/.test(s))throw Error('Use shared UiSearchInput: '+f); if(!f.endsWith('Brand.tsx')&&/PROJECT_DONATION_URL/.test(s))throw Error('Donate me must be footer-only: '+f);}
  const brand=fs25.readFileSync(path25.join(root25,'components/Brand.tsx'),'utf8'); if(!brand.includes('href={PROJECT_DONATION_URL}'))throw Error('Static author donation anchor missing');
  console.log('[beta25] PASS canonical search and footer-only donation');
}
