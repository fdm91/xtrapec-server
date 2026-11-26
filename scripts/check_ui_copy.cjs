#!/usr/bin/env node
// Enforce user-approved UI copy policy: actionable UI only, no promotional slogans.
const fs = require('node:fs')
const path = require('node:path')
const root = path.join(__dirname, '../frontend/src')
const blocked = [
  /Secure by design/i,
  /La tua corrispondenza in un unico workspace/i,
  /L'invio SMTP non dimostra l'accettazione/i,
  /La correlazione delle ricevute non ne verifica ancora la firma digitale/i,
  /il servizio non sostituisce la conservazione a norma/i,
  /questa applicazione non sostituisce la conservazione a norma/i,
]
const files = []
function walk(dir) {
  for (const item of fs.readdirSync(dir, {withFileTypes:true})) {
    const full=path.join(dir,item.name)
    if(item.isDirectory())walk(full)
    else if(item.name.endsWith('.tsx'))files.push(full)
  }
}
walk(root)
const failures = []
for(const file of files) {
  const src=fs.readFileSync(file,'utf8')
  for(const phrase of blocked)if(phrase.test(src))failures.push(`${path.relative(root,file)}: ${phrase}`)
}
if(failures.length) {console.error('UI copy policy FAILED\n'+failures.join('\n'));process.exit(1)}
console.log(`[ui-copy] PASS: ${files.length} React components contain no banned slogans`)
