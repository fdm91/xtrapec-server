#!/usr/bin/env node
'use strict'
const fs=require('node:fs'),path=require('node:path')
const root=path.resolve(__dirname,'..')
const pkg=JSON.parse(fs.readFileSync(path.join(root,'frontend/package.json'),'utf8'))
const pathname=path.join(root,'frontend/package-lock.json')
if(!fs.existsSync(pathname))throw Error('RELEASE BLOCKED: frontend/package-lock.json must be committed to the release sources')
const lock=JSON.parse(fs.readFileSync(pathname,'utf8'))
const meta=lock.packages?.['']
if(!meta||meta.name!==pkg.name||meta.version!==pkg.version||JSON.stringify(meta.dependencies)!==JSON.stringify(pkg.dependencies)||JSON.stringify(meta.devDependencies)!==JSON.stringify(pkg.devDependencies)||Object.keys(lock.packages).length<2)throw Error('RELEASE BLOCKED: npm lockfile does not match manifest or lacks resolved package graph')
if(![2,3].includes(lock.lockfileVersion)||lock.version!==pkg.version)throw Error('RELEASE BLOCKED: invalid npm lockfile version')
for(const [name,version] of Object.entries({...pkg.dependencies,...pkg.devDependencies}))if(lock.packages['node_modules/'+name]?.version!==version)throw Error('RELEASE BLOCKED: missing exact direct package '+name)
for(const [name,entry] of Object.entries(lock.packages))if(name&&(!entry.version||!entry.resolved?.startsWith('https://registry.npmjs.org/')||!entry.integrity))throw Error('RELEASE BLOCKED: unresolved/non-registry package '+name)
console.log('[lockfile] PASS: manifest and resolved registry entries; npm ci must also pass')
