#!/usr/bin/env node
'use strict'
/* WCAG contrast regression for filled badges with arbitrary user-selected colors. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
let ts
try {ts=require(require.resolve('typescript',{paths:[path.resolve(__dirname,'../frontend')]}))}catch{ts=require('typescript')}
const source=fs.readFileSync(path.resolve(__dirname,'../frontend/src/lib/display.ts'),'utf8')
const js=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText
const moduleExports={}; new Function('exports','require',js)(moduleExports,()=>{throw Error('No runtime dependencies allowed')})
const lum=hex=>{
 const cs=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4)
 return .2126*cs[0]+.7152*cs[1]+.0722*cs[2]
}
const contrast=(a,b)=>{const la=lum(a),lb=lum(b);return (Math.max(la,lb)+.05)/(Math.min(la,lb)+.05)}
const examples=['#ffffff','#000000','#ffff00','#eeeeee','#777777','#777700','#8d7bfa','#ee2580','#5bc072','#0066ff','#00d1ad','#f6f7fb','#123456']
for(const hex of examples){
 const style=moduleExports.labelStyle(hex); assert.equal(style.backgroundColor,hex)
 const ratio=contrast(hex,style.color)
 assert.ok(ratio>=4.5,`${hex} badge has low contrast ${ratio}`)
}
assert.equal(moduleExports.displaySubject('POSTA CERTIFICATA: Richiesta'),'Richiesta')
assert.equal(moduleExports.displaySender('"Per conto di: Example <sender@pec.test>"'),'Example <sender@pec.test>')
assert.equal(moduleExports.conversationSubject('POSTA CERTIFICATA: Re: I: Richiesta'),'Richiesta')
console.log('[contrast] PASS: 13 light/dark label colors meet WCAG AA, sender/subject display normalization')
