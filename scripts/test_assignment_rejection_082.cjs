const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let ts;try{ts=require('../frontend/node_modules/typescript')}catch{ts=require('typescript')}
function load(path,stubs){const mod={exports:{}};vm.runInNewContext(ts.transpileModule(fs.readFileSync(path,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2022}}).outputText,{exports:mod.exports,module:mod,require:n=>{if(!(n in stubs))throw Error(n);return stubs[n]}});return mod.exports;}
const react={createContext:()=>({}),createElement:()=>{},useCallback:x=>x,useContext:()=> 'it'};
const {translateText}=load('frontend/src/lib/i18n.ts',{react});
let locale='it';const UiHelp='UiHelp';const jsx=(type,props)=>({type,props});
const {AssignmentSummary}=load('frontend/src/components/AssignmentSummary.tsx',{'react/jsx-runtime':{jsx,jsxs:jsx},'./UiPrimitives':{UiHelp},'../lib/i18n':{useI18n:()=>s=>translateText(locale,s)}});
const base={direction:'inbound',workflow_state:'unmanaged',assigned_users:[],assigned_groups:[]};
const reason='<img src=x onerror=alert(1)>',item={...base,assignment_rejection:{actor:'Utente 2',reason}};
const render=i=>AssignmentSummary({item:i});
for(const l of ['it','en']){locale=l;let tree=render(item);const help=tree.props.children.props.children;assert.equal(help.type,UiHelp);assert.equal(help.props.badge.label,l==='it'?'Rifiutata':'Rejected');assert.equal(help.props.badge.className,'tag tag-error');assert.equal(help.props.description,(l==='it'?'Utente 2 ha rifiutato con il seguente motivo:':'Utente 2 rejected the assignment for the following reason:')+'\n'+reason);assert.ok(!JSON.stringify(tree).includes('dangerouslySetInnerHTML'));assert.ok(!JSON.stringify(render({...item,assigned_users:[{name:'Test'}]})).includes(reason));assert.ok(!JSON.stringify(render(base)).includes(reason));assert.equal(render({...item,is_receipt:true}),null);}
console.log('Assignment rejection badge IT/EN and inert reason: PASS (actual component render tree, not full SPA)');

// 1.0.0: the actual shared mode policy must never default to Personal.
const {usesOperatorWorkflow}=load('frontend/src/lib/personalWorkflow.ts',{});
assert.equal(usesOperatorWorkflow('private'),false);
for(const mode of ['enterprise','pending',undefined])assert.equal(usesOperatorWorkflow(mode),true);
const app=fs.readFileSync('frontend/src/App.tsx','utf8');
assert.ok(app.includes("if((action==='managed'&&operatorWorkflow)||action==='add_label'||action==='remove_label')"));
assert.ok(app.includes("else if(!operatorWorkflow)void mutate("));
assert.ok(app.includes("if(replyId&&usesOperatorWorkflow(user.installation_mode))"));
assert.ok(app.includes("!privateMode&&seed?.reply_message_id&&(shareGroups.length>0||shareGroup)"));
console.log('Personal mode policy and list/reader/reply/draft integration: PASS');
