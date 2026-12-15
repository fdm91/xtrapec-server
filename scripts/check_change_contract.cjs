#!/usr/bin/env node
/* Strict PR check: all source changes must carry IT/EN updates and docs. */
const cp=require('node:child_process'),fs=require('node:fs'),path=require('node:path')
const root=path.resolve(__dirname,'..')
if (!fs.existsSync(path.join(root,'.git'))) {console.log('[change-contract] Skip diff check outside Git; run check_i18n and source/docs checks');process.exit(0)}
const base=process.env.GITHUB_BASE_REF
if (!base) {console.log('[change-contract] No PR base, skip diff scope check');process.exit(0)}
const run=(...args)=>cp.execFileSync('git',args,{cwd:root,encoding:'utf8'}).trim()
let files
try {run('fetch','--no-tags','origin',`refs/heads/${base}`);files=run('diff','--name-only','FETCH_HEAD...HEAD').split('\n').filter(Boolean)}
catch(e){console.error('[change-contract] Cannot determine PR base:',e.message);process.exit(1)}
const source=files.some(f=>/^(backend\/(app|alembic)|frontend\/src|scripts\/)/.test(f))
if(source && !files.some(f=>/^docs\/(content\/|RELEASE_NOTES_)/.test(f))){ console.error('[change-contract] A source change must also update docs/content or release notes');process.exit(1)}
if(source && !files.includes('frontend/src/lib/i18n.ts')) {console.error('[change-contract] Source changes must include IT/EN translation review in i18n.ts');process.exit(1)}
console.log(`[change-contract] PASS: ${files.length} files checked; source=${source}`)
