#!/usr/bin/env node
'use strict'
const fs=require('node:fs'),path=require('node:path');const root=path.resolve(__dirname,'..');
let ts;try{ts=require(require.resolve('typescript',{paths:[path.join(root,'frontend')]}))}catch{ts=require('typescript')}
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name)):[path.join(d,e.name)])
const files=walk(path.join(root,'frontend/src')).filter(f=>/\.tsx?$/.test(f)).sort()
const approved=['surface-panel','ui-embedded-panel','ui-section','ui-permissions-box','login-box','drawer','initial-sync-config','rule-group']
const errors=[],inventory=[]
for(const file of files){
 const rel=path.relative(root,file),source=fs.readFileSync(file,'utf8'),ast=ts.createSourceFile(rel,source,ts.ScriptTarget.Latest,true);
 let nodes=0,controls=0,sections=0,tables=0,dialogs=0;const cls=new Set();
 if(ast.parseDiagnostics.length)errors.push(rel+': parser errors')
 function scan(n){
  if(ts.isJsxOpeningElement(n)||ts.isJsxSelfClosingElement(n)){
   const name=n.tagName.getText(ast),attrs=n.attributes.properties;nodes++
   const attr=k=>attrs.find(a=>ts.isJsxAttribute(a)&&a.name.getText(ast)===k)?.initializer?.getText(ast)||'';
   const at=`${rel}:${ast.getLineAndCharacterOfPosition(n.getStart(ast)).line+1}`;
   const c=attr('className');if(c)cls.add(c)
   if(['input','select','textarea','button'].includes(name))controls++
   if(name==='section'){sections++;if(!approved.some(x=>c.includes(x)))errors.push(at+' unapproved bare section; use UiPanel or shared panel')}
   if(['details','summary'].includes(name)&&!rel.endsWith('/UiPrimitives.tsx'))errors.push(at+' use UiDisclosure')
   if(name==='input'&&/^['"]color['"]$/.test(attr('type'))&&!rel.endsWith('/UiPrimitives.tsx'))errors.push(at+' use UiColorInput')
   if(name==='table'){tables++;const outer=n.parent?.parent;if(!outer||!ts.isJsxElement(outer)||!/\b(?:ui-)?table-wrap\b/.test(outer.openingElement.getText(ast)))errors.push(at+' table must be inside a scroll wrapper')}
   if(attr('role')==='"dialog"'){dialogs++;if(!attr('aria-modal')||!attr('aria-label')&&!attr('aria-labelledby'))errors.push(at+' dialog requires accessible name and aria-modal');if(!attr('ref')||!source.includes('useDialogFocus(')&&!source.includes('useDialogFocus<'))errors.push(at+' modal requires shared focus lifecycle')}
  }
  ts.forEachChild(n,scan)
 }
 scan(ast);inventory.push({file:rel,lines:source.split('\n').length,jsx:nodes,controls,sections,tables,dialogs,classes:cls.size})
}
if(errors.length){console.error(errors.join('\n'));process.exit(1)}
if(process.argv.includes('--json'))console.log(JSON.stringify(inventory,null,2))
else console.log(`[ui-source] PASS: ${files.length} TS/TSX files; ${inventory.reduce((a,b)=>a+b.jsx,0)} JSX elements; ${inventory.reduce((a,b)=>a+b.tables,0)} wrapped tables; ${inventory.reduce((a,b)=>a+b.dialogs,0)} named dialogs; approved sections and shared disclosure/color controls. NOT a rendered application audit.`)
