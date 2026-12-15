#!/usr/bin/env node
/* Release gate: every human-facing JSX literal requires both Italian source and
 * an English translation. Do not merge UI changes without documentation.
 * Run: node scripts/check_i18n.cjs (requires frontend TypeScript dependency).
 */
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const root = path.resolve(__dirname, '..')
let ts
try { ts = require(require.resolve('typescript', {paths: [path.join(root, 'frontend')]})) }
catch { try { ts = require('typescript') } catch { console.error('[i18n] Install frontend dependencies before checking translations'); process.exit(2) } }
const front = path.join(root, 'frontend', 'src')
const sf = ts.createSourceFile('i18n.ts', fs.readFileSync(path.join(front, 'lib/i18n.ts'), 'utf8'), ts.ScriptTarget.Latest, true)
const translated = new Map()
const dict = {it: new Set(), en: new Set()}
function visitMap(node) {
  if (ts.isVariableDeclaration(node) && node.name.getText(sf) === 'localizedEnglish') {
    for (const prop of node.initializer.properties) {
      if (!ts.isPropertyAssignment(prop) || !ts.isStringLiteral(prop.name) || !ts.isStringLiteral(prop.initializer)) continue
      const key = prop.name.text, value = prop.initializer.text
      if (translated.has(key)) errors.push(`Duplicate English translation: ${key}`)
      translated.set(key, value)
    }
  }
  if (ts.isVariableDeclaration(node) && node.name.getText(sf) === 'dictionaries') {
    for (const locale of (ts.isAsExpression(node.initializer) ? node.initializer.expression : node.initializer).properties) {
      if (dict[locale.name.text]) for (const item of locale.initializer.properties) dict[locale.name.text].add(item.name.getText(sf))
    }
  }
  ts.forEachChild(node, visitMap)
}
const errors = []
visitMap(sf)
const itOnly = [...dict.it].filter(v => !dict.en.has(v))
const enOnly = [...dict.en].filter(v => !dict.it.has(v))
for (const key of itOnly) errors.push(`Key missing in EN dictionary: ${key}`)
for (const key of enOnly) errors.push(`Key missing in IT dictionary: ${key}`)
function walkFiles(dir) { return fs.readdirSync(dir, {withFileTypes:true}).flatMap(e => e.isDirectory() ? walkFiles(path.join(dir,e.name)) : e.name.endsWith('.tsx') ? [path.join(dir,e.name)] : []) }
// Protocol identifier and IEC unit are locale-invariant. Keep this exception
// scoped to the exact provider-retention preview labels; never exempt prose,
// translated strings, or accessibility attributes.
function isInvariantProviderLabel(rel, text) {
  return rel.split(path.sep).join('/') === 'frontend/src/components/ProviderRetentionPanel.tsx' &&
    (text === '\u00b7 UID' || text === 'KiB')
}
const invariantAssert = require('node:assert/strict')
const previewPath = path.join('frontend', 'src', 'components', 'ProviderRetentionPanel.tsx')
invariantAssert.equal(isInvariantProviderLabel(previewPath, '\u00b7 UID'), true)
invariantAssert.equal(isInvariantProviderLabel(previewPath, 'KiB'), true)
for (const text of ['UID', 'UID PEC', '\u00b7 UID messaggio', 'KiB disponibili', 'KB', 'Conferma']) {
  invariantAssert.equal(isInvariantProviderLabel(previewPath, text), false)
}
invariantAssert.equal(isInvariantProviderLabel('frontend/src/Other.tsx', '\u00b7 UID'), false)
invariantAssert.equal(isInvariantProviderLabel('frontend/src/Other.tsx', 'KiB'), false)
let used = 0
for (const file of walkFiles(front)) {
  const rel = path.relative(root, file)
  const ast = ts.createSourceFile(rel, fs.readFileSync(file,'utf8'),ts.ScriptTarget.Latest,true,ts.ScriptKind.TSX)
  if(ast.parseDiagnostics.length) errors.push(`${rel}: TSX parse failed`)
  function scan(n) {
    const line=ast.getLineAndCharacterOfPosition(n.pos).line+1
    if (ts.isJsxText(n) && /[A-Za-zÀ-ž]/.test(n.getText(ast).trim()) && !['Italiano','English','PEC'].includes(n.getText(ast).trim()) && !isInvariantProviderLabel(rel, n.getText(ast).trim())) {
      errors.push(`${rel}:${line} untranslated JSX literal: ${n.getText(ast).trim().slice(0,100)}`)
    }
    if (ts.isJsxAttribute(n) && ['placeholder','aria-label','title'].includes(n.name.text) && n.initializer && ts.isStringLiteral(n.initializer) && !['XtraPEC','••••••••••••'].includes(n.initializer.text)) {
      errors.push(`${rel}:${line} literal ${n.name.text} must use tr(...)`)
    }
    if (ts.isCallExpression(n) && n.expression.getText(ast) === 'tr' && n.arguments.length) {
      const strings=[]
      function known(expr) {
        if(ts.isStringLiteralLike(expr)) strings.push(expr.text.trim())
        else if(ts.isConditionalExpression(expr)){known(expr.whenTrue);known(expr.whenFalse)}
        else if(ts.isParenthesizedExpression(expr))known(expr.expression)
        else if(ts.isElementAccessExpression(expr) && ts.isObjectLiteralExpression(expr.expression)){
          for(const prop of expr.expression.properties){if(ts.isPropertyAssignment(prop))known(prop.initializer)}
        }
      }
      known(n.arguments[0])
      for(const k of strings) {
        if(!k) continue
        used++
        if(!translated.has(k)) errors.push(`${rel}:${line} no EN translation for ${JSON.stringify(k)}`)
      }
    }
    ts.forEachChild(n, scan)
  }
  scan(ast)
}
// Check the current release and both complete, matching manuals; no unpublished version artifacts required.
const version=JSON.parse(fs.readFileSync(path.join(root,'frontend/package.json'),'utf8')).version
const current=['index','installation','portainer','requirements','configuration','administration','identity','auth','ldap','inbox','operator','campaigns','backup','recovery','api','endpoints','security','upgrade','release-notes','first-release-candidate']
const required=['RELEASE_NOTES_'+version+'.md',...['it','en'].flatMap(lang=>current.map(slug=>'docs/content/'+lang+'/'+slug+'.md'))]
for(const f of required) if(!fs.existsSync(path.join(root,f))) errors.push(`Release documentation missing: ${f}`)
const pages=lang=>fs.readdirSync(path.join(root,'docs/content',lang)).filter(f=>f.endsWith('.md')).sort()
if(JSON.stringify(pages('it'))!==JSON.stringify(pages('en'))) errors.push('Italian/English documentation page inventories differ')
if (errors.length){ console.error('[i18n/docs] FAIL\n'+errors.join('\n'));process.exit(1) }
console.log(`[i18n/docs] PASS: ${used} translated literals, ${translated.size} EN entries, IT/EN key parity and required docs`)
