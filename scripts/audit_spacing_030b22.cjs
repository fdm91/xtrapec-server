#!/usr/bin/env node
'use strict';
const fs=require('fs'),path=require('path'),root=path.resolve(__dirname,'..');
let ts;try{ts=require(require.resolve('typescript',{paths:[path.join(root,'frontend')]}))}catch{ts=require('typescript')}
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name)):[path.join(d,e.name)]);
const files=walk(path.join(root,'frontend/src')).filter(f=>/\.tsx?$/.test(f)).sort(), errors=[], report=[];const titles=new Set();
for(const file of files){
 const rel=path.relative(root,file),ast=ts.createSourceFile(rel,fs.readFileSync(file,'utf8'),ts.ScriptTarget.Latest,true),rows=[];
 const attr=(n,k)=>n.attributes?.properties.find(a=>ts.isJsxAttribute(a)&&a.name.getText(ast)===k)?.initializer?.getText(ast)||'';
 function scan(n){if(ts.isJsxOpeningElement(n)||ts.isJsxSelfClosingElement(n)){
  const tag=n.tagName.getText(ast),at=ast.getLineAndCharacterOfPosition(n.getStart(ast)).line+1,c=attr(n,'className');
  if(tag==='UiPageTitle')titles.add(attr(n,'page').replace(/['"]/g,''));
  if(tag==='h1'&&c==='"page-title"')errors.push(`${rel}:${at} page heading must use UiPageTitle`);
  if(tag==='input'&&/^["'](?:checkbox|radio)["']$/.test(attr(n,'type'))){
   const ancestors=[];for(let x=n.parent;x;x=x.parent){if(ts.isJsxElement(x))ancestors.push({tag:x.openingElement.tagName.getText(ast),class:attr(x.openingElement,'className')});if(ts.isFunctionDeclaration(x)||ts.isArrowFunction(x)&&ancestors.length>5)break}
   const context=ancestors.slice(0,5).map(x=>x.tag+(x.class?' '+x.class:''));
   rows.push({line:at,kind:attr(n,'type'),context});
   if(!ancestors.some(x=>['td','th'].includes(x.tag)||/ui-checkline|receipt-toggle|initial-sync|checkbox|check-row|checkline|check-option|label-targets|ui-pref-checks|ui-permissions-box|rights|config-grid|ui-fieldset/.test(x.class)))errors.push(`${rel}:${at} unclassified selection control ${context.join(' > ')}`);
  }
 }ts.forEachChild(n,scan)}scan(ast);report.push({file:rel,selectionControls:rows});
}
const css=fs.readFileSync(path.join(root,'frontend/src/styles/components.css'),'utf8');
for(const [selector,rules] of [['.ui-section',['display:grid','gap:var(--ui-space-4)','padding:var(--ui-card-padding)']],['.ui-checkline',['display:flex','gap:var(--ui-space-3)','padding:var(--ui-space-3)']],['.ui-pref-checks',['display:grid','gap:var(--ui-space-3)']]]){const line=css.match(new RegExp(selector.replace('.','\\.')+'\\s*\\{([^}]+)\\}'))?.[1]||'';for(const rule of rules)if(!line.includes(rule))errors.push(selector+' missing '+rule)}
const ids=['dashboard','inbox','outbox','bulk','drafts','contacts','mailboxes','workflow','integrations','users','audit','settings','admin','customization','security'];
// Inbox/outbox share a dynamic title, verified in App below.
const app=fs.readFileSync(path.join(root,'frontend/src/App.tsx'),'utf8');
for(const id of ids)if(!titles.has(id)&&!['inbox','outbox'].includes(id))errors.push('Missing UiPageTitle for '+id);
if(!app.includes('pageTitle(')||!app.includes('<UiPageTitle page={'))errors.push('Shared dynamic navigation/title missing');
if(process.argv.includes('--json'))console.log(JSON.stringify({files:report,titles:[...titles],errors},null,2));else console.log(`[spacing-source] ${files.length} TS/TSX files, ${report.reduce((n,r)=>n+r.selectionControls.length,0)} selection controls, ${ids.length} navigation destinations; ${errors.length} findings`);
if(errors.length){console.error(errors.join('\n'));process.exit(1)}
