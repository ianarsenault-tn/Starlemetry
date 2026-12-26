// Control layout data has a separate, deliberately small format for sharing.
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const read=vm.runInNewContext(fs.readFileSync('studio/mfd.workspace.js','utf8')+'\nmfdLayoutFile',{TextEncoder});
const key={name:'v_invoke_ping',label:'Ping',color:'mint',holdMs:1000,directional:false};
const slots=Array.from({length:12},(_,i)=>i%3?null:{...key});
const valid={format:'starlemetry.mfd',version:1,pages:Array.from({length:6},(_,i)=>({title:'Page '+i,slots:structuredClone(slots)}))};
assert.deepEqual(JSON.parse(JSON.stringify(read(valid))),valid);
const page=valid.pages[0];
for(const changes of [
  {token:'private'},{revision:'legacy'},{ship:'Any'},{version:2},{format:'other'},{pages:null},{pages:[]},
  {pages:[...valid.pages,page]},{pages:[page,{...page,title:'PAGE 0'}]},
  {pages:[{...page,credential:'secret'}]},{pages:[{...page,title:'\u202eHello'}]},{pages:[{...page,title:' '}]},
  {pages:[{...page,title:'x'.repeat(25)}]},{pages:[{...page,slots:[key]}]}
])assert.throws(()=>read({...valid,...changes}));
for(const bad of [
  {command:'v_eject'},{ticket:'x'},{status:'live'},{holdMs:-100},{holdMs:10001},{holdMs:10},{holdMs:'100'},
  {name:''},{name:'<script>'},{label:'a\nb'},{label:'x'.repeat(25)},{color:'red'},{directional:1}
]){
  const data=structuredClone(valid);
  Object.assign(data.pages[0].slots[0],bad);
  assert.throws(()=>read(data));
}
assert.throws(()=>read(JSON.parse(JSON.stringify(valid).replace('{"format"','{"__proto__":{},"format"'))));
console.log('PASS layout exchange schema, six pages, invalid names, unknown fields, control limits and restricted values');
