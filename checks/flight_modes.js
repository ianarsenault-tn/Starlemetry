// Run without a game, browser, or sound device.
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
const {directory,flightDirector,descentWindow}=require('../studio/flight');
const index=directory(['microTech','Port Tressler'].map(name=>({name,system:'Stanton',alias:[]})));
const director=flightDirector(index);
const pilot={status:'online',game:3,ship:'Test',role:1,vehicleType:1,seated:true,places:[{name:'microTech'}]};
function step(t,flight={},data={}){
  return director.step({...pilot,flight:{landed:false,gear:1,radar:null,vsi:0,...flight},...data},t);
}
const pad={landed:true,gear:3,radar:0};
const air={gear:3,vsi:-2.8,speed:4,radar:1};
assert.equal(step(0,pad).phase,'parked');
assert.equal(step(50,{gear:3,radar:5,vsi:4}).phase,'takeoff');
assert.equal(step(12000,{gear:3,radar:50,vsi:3}).phase,'cruise');
assert.equal(step(12100,air).phase,'approach');
const landed=step(12150,pad);
assert.equal(landed.phase,'touchdown');
assert.deepEqual(landed.contact,{t:12150,age:50,vsi:-2.8,speed:4,gear:3});
assert.equal(step(13150,pad).contact,landed.contact);
assert.equal(step(24150,pad).phase,'parked');
step(24200,air);
assert.equal(step(26000,pad).phase,'parked');
step(26100,air);
assert.equal(step(26150,pad,{ship:'Different'}).phase,'parked');
step(26200,air);
director.step({status:'stale'},26220);
assert.equal(step(26250,pad).phase,'parked');
assert.equal(step(26300,{}, {seated:false,surroundings:{eva:true}}).phase,'surface');
assert.equal(step(26350,{}, {seated:false}).phase,'standby');
console.log('PASS on foot, pad, climb with gear, contact sampling, expiry, ship change and interruption');

const hit={systems:{alerts:{hit:4}}},quiet={systems:{seat:2}};
assert.equal(step(27000,{},hit).phase,'combat');
assert.equal(step(30999,{},quiet).phase,'combat');
assert.equal(step(31000,{},quiet).phase,'cruise');
assert.equal(step(31100,{}, {systems:{seat:5}}).phase,'combat');
assert.equal(step(31200,air,hit).phase,'approach');
const jump={qt:{state:4,dest:{name:'Port Tressler'}}},there={places:[{name:'Port Tressler'}]};
assert.equal(step(31250,air,{...jump,...hit}).phase,'quantum');
assert.equal(step(31300,{}, {qt:{state:5}}).phase,'cruise');
assert.equal(step(41000,{},there).phase,'cruise');
step(41100,{},{...jump,...there});
assert.equal(step(41200,{},there).phase,'cruise');
step(41300,{},{...jump,places:[]});
assert.equal(step(41400,{},there).phase,'cruise');
step(41500,{},jump);
assert.equal(step(41600,{},there).phase,'arrival');
assert.equal(step(51600,{},there).phase,'cruise');
console.log('PASS threat hold, landing and jump priority, aborted travel and location-confirmed arrival');

const descent=descentWindow();
const sample=(t,r=100-t/500,v=-2)=>descent.sample({radar:r,vsi:v},t);
for(let i=0;i<700;i+=50)assert.equal(sample(i),null);
assert.equal(sample(700),49.3);
assert.equal(sample(750,99.3),null); // Terrain drops away
assert.equal(sample(800,null),null);
for(let i=900;i<2200;i+=50)assert.equal(sample(i,80),null); // Flat or frozen radar
for(let i=2200;i<=3600;i+=50)sample(i);
assert.equal(sample(3650),46.35);
assert.equal(sample(4050),null);
assert.equal(sample(4100,92,null),null);
assert.equal(sample(4150,92,3),null);
for(let i=4200;i<5800;i+=50)assert.equal(sample(i,1000-i/500),null); // Too far ahead
console.log('PASS stable radar and vertical speed estimate, missing readings, terrain, gaps and horizon');

const cues=[],calls={checked:true};
const ctx=vm.createContext({valid:Number.isFinite,playback:null,$:()=>calls});
vm.runInContext(readFileSync(require.resolve('../studio/deck.js'),'utf8'),ctx);
ctx.playCue=h=>cues.push(h);
let t=0;
function height(r,vsi=-3,enabled=true){ctx.checkCallouts(enabled,r,t+=50,{vsi});}
[510,499,201,199,104,99,101,99,51,49,21,19,11,9,6,4].forEach(r=>height(r));
assert.deepEqual(cues,[500,200,100,50,20,10,5]);
height(56,2);height(50); // Climb through the rearm margin
assert.equal(cues.length,8);
assert.equal(cues.at(-1),50);
height(111);height(99,2);height(60);height(null);height(48);
height(55);t+=500;height(45);
height(66);height(44,-2,false);
calls.checked=false;height(55);height(45);
calls.checked=true;ctx.playback={};height(55);height(45);
assert.equal(cues.length,8);
console.log('PASS seven altitude thresholds, noise rejection, rearming, missing radar, opt-out and silent replay');
