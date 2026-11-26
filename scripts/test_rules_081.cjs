const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let ts;try{ts=require('../frontend/node_modules/typescript')}catch{ts=require('typescript')}
function load(path,stubs){const mod={exports:{}};vm.runInNewContext(ts.transpileModule(fs.readFileSync(path,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2022}}).outputText,{exports:mod.exports,module:mod,require:n=>{if(!(n in stubs))throw Error(n);return stubs[n]}});return mod.exports;}
const react={createContext:()=>({}),createElement:()=>{},useCallback:x=>x,useContext:()=> 'it'};
const {translateText}=load('frontend/src/lib/i18n.ts',{react});
const {ruleNarrative,ruleSummary,serializeRule}=load('frontend/src/components/RuleBuilder.tsx',{'lucide-react':{},'react/jsx-runtime':{},'../lib/i18n':{}});
const cond=(field,operator,value,displayUnit)=>({type:'condition',field,operator,value,...(displayUnit?{displayUnit}:{})});
const subject=cond('subject','contains','Prova'),size=cond('size_bytes','gte','102400','KB');
const rule={type:'not',child:{type:'and',children:[subject,size]}};
const it=s=>translateText('it',s),en=s=>translateText('en',s);
const a=ruleNarrative(rule,{user:'Utente 2'},it),b=ruleNarrative(rule,{user:'User 2'},en);
assert.equal(a,'Se non si verificano tutte le condizioni (l’oggetto contiene “Prova” e la dimensione del messaggio è maggiore o uguale a 100 KB), assegna la PEC all’utente Utente 2.');
assert.match(b,/100 KB/);assert.ok(!b.includes('l’oggetto')&&!b.includes('assegna'));
assert.equal(ruleSummary(cond('recipient','not_contains','test'),it),'nessun destinatario contiene “test”');
assert.equal(ruleSummary(cond('size_bytes','lt','102400'),it),'la dimensione del messaggio è inferiore a 100 KB');
assert.equal(ruleSummary(cond('size_bytes','gt','102400'),it),'la dimensione del messaggio è maggiore di 100 KB');
assert.equal(ruleSummary(cond('size_bytes','equals','102400'),it),'la dimensione del messaggio è uguale a 100 KB');
assert.equal(JSON.stringify(serializeRule(size)),JSON.stringify(cond('size_bytes','gte','102400')));
console.log(a);console.log(b);console.log('Rule narrative and byte contract: PASS (actual pure TS functions; React not mounted)');
