#!/usr/bin/env node
'use strict';
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');
let ts;try{ts=require(require.resolve('typescript',{paths:[path.join(root,'frontend')]}))}catch{ts=require('typescript')}
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(d,e.name)):[path.join(d,e.name)]);
const tables=[];
for(const file of walk(path.join(root,'frontend/src')).filter(f=>f.endsWith('.tsx')).sort()){
 const ast=ts.createSourceFile(file,fs.readFileSync(file,'utf8'),ts.ScriptTarget.Latest,true,ts.ScriptKind.TSX);
 const is=(n,t)=>ts.isJsxElement(n)&&n.openingElement.tagName.getText(ast)===t;
 const find=(n,t)=>{let a=[];function v(x){if(is(x,t))a.push(x);ts.forEachChild(x,v)}v(n);return a};
 const attr=(n,k)=>n.openingElement.attributes.properties.find(a=>ts.isJsxAttribute(a)&&a.name.getText(ast)===k)?.initializer;
 const str=(n,k)=>attr(n,k)?.text||'';
 const assert=(v,msg)=>{if(!v)throw Error(path.relative(root,file)+': '+msg)};
 function visit(n){if(is(n,'table')){
  assert(str(n,'className').split(/\s+/).includes('ui-responsive-table'),'table missing shared responsive class');assert(str(n,'role')==='table','missing table role');
  const thead=find(n,'thead')[0],tbody=find(n,'tbody')[0];assert(thead&&tbody,'missing header/body');assert(str(thead,'role')==='rowgroup'&&str(tbody,'role')==='rowgroup','missing rowgroup roles');
  const headers=find(thead,'th');headers.forEach(h=>assert(str(h,'role')==='columnheader'&&str(h,'scope')==='col','missing header semantics'));
  const rows=find(tbody,'tr');assert(rows.length,'missing row');let columns=null,details=false;
  for(const row of rows){assert(str(row,'role')==='row','missing row role');const cells=find(row,'td');
   if(cells.length===1&&str(cells[0],'data-mobile-cell')==='detail'){assert(attr(cells[0],'colSpan'),'detail row missing colspan');details=true;continue;}
   assert(cells.length===headers.length,'cell count differs from headers');
   const cols=cells.map((c,i)=>{const kind=str(c,'data-mobile-cell'),label=attr(c,'data-label');assert(str(c,'role')==='cell','missing cell role');assert(['primary','field','compact','action','subject','select'].includes(kind),'missing or invalid mobile cell layout');
    assert(kind==='select'||label,'missing localized data-label');
    if(label){const headerExpr=headers[i].children.find(x=>ts.isJsxExpression(x));if(headerExpr)assert(label.getText(ast)===headerExpr.getText(ast),'mobile label differs from column header');}
    let text=label?.text||label?.expression?.arguments?.[0]?.text||'';
    return {kind,label:text};});
   if(!columns)columns=cols;
  }
  assert(columns,'missing data row');const msg=str(n,'className').includes('messages-table');if(msg)assert(str(headers[0],'data-select-all')==='true','select all must remain accessible');
  tables.push({file:path.relative(root,file),line:ast.getLineAndCharacterOfPosition(n.getStart(ast)).line+1,message:msg,details,columns});return;
 }ts.forEachChild(n,visit)}visit(ast);
}
if(process.argv.includes('--json'))console.log(JSON.stringify(tables,null,2));else console.log(`[mobile-table] PASS: ${tables.length} annotated data tables, matching localized headers/cells, selection and detail semantics`);
