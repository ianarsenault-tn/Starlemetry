const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const context=vm.createContext({});
for(const file of ['flight.js','mfd.adaptive.js']){
  vm.runInContext(fs.readFileSync(path.join(__dirname,'../studio',file),'utf8'),context);
}
const {mobileFlight,mobileWarning,displayWake}=context;
const pilot={status:'online',game:3,vehicleType:1,seated:true,role:1,shipClass:'Fixture'};
const f={vsi:-5,gear:1,landed:false,h2:.12,qfuel:.5};
const prefs={sink:5,fuel:15,gear:true};
const test=mobileFlight();
const sample=(seq,flight,extra={})=>test.sample({...pilot,flight,seq,...extra},180*seq);
let d;
for(let i=0;i<6;i++){
  const data={...f,radar:98-i*.9};
  d=sample(i,data);
  if(i<4)assert.equal(d.page,'cruise');
  else{
    assert.equal(d.page,'landing');
    assert.equal(mobileWarning(d,data,prefs),'Gear up on approach');
    assert.equal(mobileWarning(d,data,{...prefs,gear:false}),'High descent rate');
    assert.equal(mobileWarning(d,data,{...prefs,sink:0,gear:false}),'Low hydrogen fuel');
    assert.equal(mobileWarning(d,data,{gear:false,sink:0,fuel:0}),'');
  }
}
assert.ok(Math.abs(d.estimate-18.7)<1e-4);
assert.equal(sample(5,f),d);
assert.equal(sample(6,{...f,landed:true,gear:3}).phase,'touchdown');
assert.equal(sample(7,{...f,gear:3,radar:1}).phase,'touchdown');
assert.equal(sample(8,f,{vehicleType:2}),null);
assert.equal(sample(9,f,{role:2}),null);
assert.equal(sample(10,f,{status:'lost'}),null);
assert.equal(sample(11,f,{seated:false}),null);
assert.equal(sample(12,f,{route:{jump:{state:3,name:'Wiley Flats'}}}).page,'quantum');
assert.equal(sample(13,f,{route:{jump:{state:4,name:null}}}).page,'quantum');
assert.equal(sample(14,f).page,'cruise');
assert.equal(sample(15,{...f,gear:3}).page,'landing');
assert.equal(sample(24,{...f,radar:120}).page,'cruise');
assert.equal(sample(1,{...f,radar:120}).estimate,null);
assert.equal(mobileWarning(null,f,prefs),'');
assert.equal(mobileWarning(d,{vsi:-20,gear:1},prefs),'');
assert.equal(mobileWarning(d,{qfuel:.1},prefs),'Low quantum fuel');
// The bridge sends decimal strings. Keep elapsed time independent of the counter
// so a real restart cannot pass just because the test clock went backwards.
function approach(first){
  const display=mobileFlight();
  const tick=(seq,i,flight)=>display.sample({...pilot,seq:String(seq),flight},i*180);
  let last;
  for(let i=0;i<6;i++)last=tick(first+BigInt(i),i,{...f,radar:98-i*.9});
  assert.equal(last.phase,'approach');
  assert.ok(Math.abs(last.estimate-18.7)<1e-4);
  assert.equal(tick(first+5n,6,f),last);
  return seq=>tick(seq,7,{...f,landed:true,gear:3,radar:0});
}
const maxSequence=(1n<<64n)-1n;
for(const first of [94n,95n,994n,maxSequence-6n]){
  const landed=approach(first)(first+6n);
  assert.equal(landed.phase,'touchdown');
  assert.equal(landed.page,'landing');
  assert.equal(landed.contact.vsi,f.vsi);
}
const restarted=approach(100n)(9n);
assert.equal(restarted.phase,'parked');
assert.equal(restarted.contact,null);
const mixed=mobileFlight();
const firstDecision=mixed.sample({...pilot,flight:f,seq:'99'},0);
assert.equal(mixed.sample({...pilot,flight:f,seq:99},180),firstDecision);
for(const seq of [undefined,'','bad','-1',String(maxSequence+1n),Number.MAX_SAFE_INTEGER+1]){
  assert.equal(mixed.sample({...pilot,flight:f,seq},360),null);
}
console.log('PASS string sequences through approach and touchdown, uint64 precision, duplicates and restart');
async function awake(){
  let visible=true,attempts=0,released=0,report;
  const tick=()=>new Promise(resolve=>setImmediate(resolve));
  const provider={async request(kind){
    assert.equal(kind,'screen');attempts++;
    return {async release(){released++},addEventListener(){}};
  }};
  const note=m=>report=m;
  const update=displayWake(provider,()=>visible,note);
  update(false);assert.equal(attempts,0);
  update(true);update(true);await tick();assert.equal(attempts,1);
  visible=false;update(true);assert.equal(released,1);
  visible=true;update(true);update(false);await tick();
  assert.equal(attempts,2);assert.equal(released,2);
  displayWake(null,()=>true,note)(true);assert.match(report,/unavailable/);
  displayWake({request:async()=>{throw Error()}},()=>true,note)(true);
  await tick();assert.match(report,/declined/);
}
awake().then(()=>console.log('PASS mobile flight estimates, priority, stale reset, contact, unknown jumps, screen wake lifecycle'));
