#!/usr/bin/env node
/* Pure source check for clipboard/tokenization before the full Vite build. */
const fs=require('fs'),path=require('path'),vm=require('vm'),ts=require('typescript')
const raw=fs.readFileSync(path.join(__dirname,'../frontend/src/lib/recipients.ts'),'utf8')
const compiled=ts.transpileModule(raw,{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText
const sandbox={exports:{}};vm.runInNewContext(compiled,sandbox)
const fn=sandbox.exports.tokenizeEmails
const tests=[
['a@pec.it, b@pec.it', ['a@pec.it','b@pec.it']],
['Mario Rossi <mario@pec.it>; "Contabilità" <conti@pec.it>', ['mario@pec.it','conti@pec.it']],
['a@pec.it\n b@pec.it c@pec.it', ['a@pec.it','b@pec.it','c@pec.it']],
['a@pec.it;not-an-email', ['a@pec.it','not-an-email']],
['not@valid', ['not@valid']],
]
for(const [input,expected] of tests){const got=Array.from(fn(input));if(JSON.stringify(got)!==JSON.stringify(expected))throw Error(`Bad address recognition: ${JSON.stringify(got)} vs ${JSON.stringify(expected)}`)}
console.log(`[recipients] PASS: ${tests.length} clipboard/address cases`)
