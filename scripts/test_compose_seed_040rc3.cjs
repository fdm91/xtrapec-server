#!/usr/bin/env node
// Regression fixture: compile the actual openCompose handler with strict null checks,
// then exercise it in isolation. This is not a full React/SPA build or browser test.
const assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),cp=require('node:child_process');
const root=path.resolve(__dirname,'..');
const source=process.env.QA_COMPOSE_APP||path.join(root,'frontend/src/App.tsx');
const app=fs.readFileSync(source,'utf8');
const start=app.indexOf('  const openCompose=async(seed:ComposeSeed|null)=>{');
const end=app.indexOf('  const closeCompose=()=>{',start);
assert.ok(start>=0&&end>start,'openCompose handler not found');
const compiler=fs.existsSync(path.join(root,'frontend/node_modules/typescript/bin/tsc'))?path.join(root,'frontend/node_modules/typescript/bin/tsc'):null;
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'xtrapec-compose-'));
try {
  fs.writeFileSync(path.join(temp,'fixture.ts'),`
type ComposeSeed={mailbox_id?:string;to?:string;cc?:string;draft_id?:string;reply_message_id?:string;reply_token?:string;reply_sender?:string;reply_legacy_unverified?:boolean;in_reply_to?:string};
export function harness(initialPreview=false,restricted=false,fail=false){
  const preview=initialPreview;let compose=false;const composeOpening={current:false};
  const boxes=[{id:'box',permissions:{reply_only:restricted}}];
  let result:ComposeSeed|null=null;const errors:string[]=[];const calls:string[]=[];
  const notify=(v:string)=>errors.push(v);
  const post=async<T>(url:string):Promise<T>=>{calls.push(url);if(fail)throw Error('lease rejected');return {token:'qa-token',sender:'sender@example.test',reference:'qa-ref',ttl:120,integrity_verified:false} as T};
  const setCurrentMessage=(_v:string)=>{};
  const setComposeSeed=(v:ComposeSeed|null)=>{result=v};
  const setCompose=(v:boolean)=>{compose=v};const refresh=()=>{};
${app.slice(start,end)}
  return {openCompose,state:()=>({compose,result,errors,calls,opening:composeOpening.current})};
}
`);
  const args=['--strict','--target','ES2022','--module','commonjs','--skipLibCheck','--outDir',temp,path.join(temp,'fixture.ts')];
  cp.execFileSync(compiler?process.execPath:'tsc',compiler?[compiler,...args]:args,{stdio:'inherit'});
  const {harness}=require(path.join(temp,'fixture.js'));
  (async()=>{
    const newMail=harness();await newMail.openCompose(null);assert.equal(newMail.state().compose,true);assert.equal(newMail.state().result,null);assert.equal(newMail.state().calls.length,0);
    const reply=harness();await reply.openCompose({mailbox_id:'box',reply_message_id:'msg',to:'old@example.test',cc:'cc@example.test, sender@example.test'});assert.deepEqual(reply.state().calls,['/messages/msg/reply-lease']);assert.equal(reply.state().result.to,'sender@example.test');assert.equal(reply.state().result.cc,'cc@example.test');assert.equal(reply.state().result.reply_legacy_unverified,true);assert.equal(reply.state().result.reply_token,'qa-token');assert.equal(reply.state().result.in_reply_to,'qa-ref');
    const draft=harness();await draft.openCompose({mailbox_id:'box',reply_message_id:'msg',draft_id:'draft',to:'custom@example.test'});assert.equal(draft.state().result.to,'custom@example.test');
    const restricted=harness(false,true);await restricted.openCompose({mailbox_id:'box',reply_message_id:'msg',draft_id:'draft',to:'custom@example.test'});assert.equal(restricted.state().result.to,'sender@example.test');
    const preview=harness(true);await preview.openCompose({mailbox_id:'box',reply_message_id:'msg'});assert.equal(preview.state().compose,false);assert.equal(preview.state().calls.length,0);assert.equal(preview.state().errors.length,1);
    const rejected=harness(false,false,true);await rejected.openCompose({reply_message_id:'msg'});assert.equal(rejected.state().compose,false);assert.equal(rejected.state().opening,false);assert.deepEqual(rejected.state().errors,['lease rejected']);
    const simultaneous=harness();await Promise.all([simultaneous.openCompose({reply_message_id:'msg'}),simultaneous.openCompose({reply_message_id:'msg'})]);assert.equal(simultaneous.state().calls.length,1);
    console.log('PASS: strict TypeScript openCompose fixture and 7 isolated behavioral scenarios.');
  })().catch(e=>{console.error(e);process.exitCode=1});
} finally {fs.rmSync(temp,{recursive:true,force:true});}
