// Deterministic checks for the derived readings in both live and indexed playback.
const assert=require('node:assert/strict');
const {flightDirector,directory,missionTimes,weakestShield}=require('../studio/flight.js');
const close=(actual,want)=>assert.ok(Math.abs(actual-want)<1e-6,actual+' vs '+want);
const director=flightDirector(directory([]));
function step(t,h2,shield=.5,radar=80,other={}){
  return director.step({status:'online',game:3,ship:'A',role:1,seated:true,vehicleType:1,
    flight:{landed:false,gear:1,vsi:-4,h2,radar},systems:{shield,faces:[shield]},...other},t).rates;
}
let r;
for(let i=0;i<=120;i++)r=step(i*100,.85-i*.00001,.35+i*.004,150-i*.62);
close(r.burn,.0001);close(r.endurance,.8488/.0001);close(r.gain,.04);close(r.full,.17/.04);close(r.closure,6.2);
r=step(12100,.95,.43);
assert.equal(r.endurance,null);assert.equal(r.full,null);assert.equal(r.gain,null);
for(let i=122;i<=185;i++)r=step(i*100,.95,.43,95);
assert.equal(r.burn,0);assert.equal(r.endurance,null);assert.equal(r.full,null);assert.equal(r.closure,0);
r=step(18700,.94,.44,null);
assert.equal(r.closure,null);
r=step(18800,.94,.48,91,{ship:'B'});
assert.deepEqual(r,{burn:null,endurance:null,gain:null,full:null,closure:null});
for(let i=189;i<=260;i++)r=step(i*100,.95-(i-189)*.00001,.45+(i-189)*.004,95,{ship:'B'});
assert.ok(r.endurance>0&&r.gain>0);
r=step(28000,.88,.55,90,{ship:'B'});
assert.ok(r.gain===null&&r.endurance===null&&r.closure===null);
assert.equal(step(28100,.87,.48,90,{qt:{state:4}}),null);
assert.equal(step(28200,.84,.52).burn,null);
assert.equal(step(28300,.84,.55,80,{status:'stale'}),null);
assert.equal(step(28400,.84,.55).gain,null);
assert.equal(weakestShield([.2,.5,.1,.9]).name,'Left');
assert.equal(weakestShield([.54,.35]).name,'Rear');
assert.equal(weakestShield([.57]).name,'Bubble');
assert.equal(weakestShield([.4,.4]).name,'All');
assert.equal(weakestShield([.1,null]),null);
assert.equal(weakestShield([]),null);
const f={gameTimeMs:1800000000000,mission:{ends:1800000680000},qt:{state:4,eta:160}};
assert.deepEqual(missionTimes(f),{left:680,after:520});
assert.equal(missionTimes({...f,qt:{state:4,eta:700}}).after,-20);
assert.equal(missionTimes({...f,qt:{state:3,eta:100}}).after,null);
assert.equal(missionTimes({...f,qt:{state:4}}).after,null);
assert.equal(missionTimes({...f,gameTimeMs:null}).left,null);
assert.equal(missionTimes({...f,mission:{}}).left,null);
console.log('PASS fuel burn, endurance, recharge, closure, gaps, shield layouts and mission time estimates');
