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
assert.deepEqual(landed.contact,{t:12150,age:50,radar:0,vsi:-2.8,speed:4,gear:3});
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

const flightEvents=vm.runInNewContext(['flight','recordings'].map(file=>
  readFileSync(require.resolve('../studio/'+file+'.js'),'utf8')).join('\n')+'\nflightEvents');
const log=flightEvents(index,300,true);
const landing=flightDirector(index);
let sequence=0;
function atPad(t,f,seat=3){
  const s={...pilot,systems:{seat},flight:{landed:false,...f},seq:String(++sequence)};
  const d=landing.step(s,t);
  log.push(s,d,t);
  return d;
}
atPad(0,air);
const first=atPad(50,pad);
for(let t=100;t<=3000;t+=50){
  const bouncing=t>=900&&t<2000;
  const result=atPad(t,bouncing?{gear:3,radar:1,vsi:t<1400?1:-1}:pad);
  assert.equal(result.phase,'touchdown');
  assert.equal(result.contact,first.contact);
}
assert.equal(log.touchdowns.length,1);
assert.equal(log.entries.filter(e=>e.label==='Touchdown').length,1);
assert.equal(log.entries.some(e=>e.label==='Combat'),false);
assert.equal(atPad(3050,{gear:3,vsi:2},2).phase,'takeoff');
// Elevated pads can be well above the terrain even at rest.
landing.reset();
atPad(0,{...air,radar:65});
atPad(50,{...pad,radar:64});
assert.equal(atPad(100,{gear:3,radar:65},2).phase,'touchdown');
assert.equal(atPad(150,{gear:3,radar:80},2).phase,'takeoff');
for(const flight of [{gear:4},{gear:1},{gear:3,vsi:10},{gear:3,radar:20}]){
  landing.reset();
  atPad(0,air);
  atPad(50,pad);
  assert.equal(atPad(100,flight,2).phase,'takeoff');
}
landing.reset();
atPad(0,air);
atPad(50,pad);
for(let t=100;t<2550;t+=50)assert.equal(atPad(t,{gear:3,vsi:2},2).phase,'touchdown');
assert.equal(atPad(2550,{gear:3,vsi:2},2).phase,'takeoff');
console.log('PASS touchdown stays stable through a bounce, records once and releases on liftoff');

const events=flightEvents(index,300,true);
function event(t,seq,streamFrame,intervalMs){
  const s=seq?{...pilot,seq:String(seq),flight:air,streamFrame,intervalMs}:{status:'stale'};
  events.push(s,director.step(s,t),t);
}
event(0,100,1,null);
event(45,102,2,45);
event(110,105,3,65);
event(410,109,5,50); // The tab missed one update, the stream was steady.
assert.equal(events.gaps,0);
assert.equal(events.entries.filter(e=>e.label==='Viewer gap').length,1);
event(420,115,6,300); // Immediate delivery to the tab after a real pause.
assert.equal(events.gaps,1);
event(2421);
event(2450,203,7,null);
assert.equal(events.interruptions,1);
assert.equal(events.gaps,1);
event(2460,1,8,null);
assert.equal(events.entries.filter(e=>e.label==='Sequence restarted').length,1);
event(2510,6);
event(2759,8);
assert.equal(events.gaps,1);
event(3009,9);
assert.equal(events.gaps,2);
console.log('PASS steady multi-step sequence, tab skip, pause, outage, sequence restart and old flight timestamps');

const surfaceIndex=directory([{name:'Wala',alias:[],system:'Stanton',
  surface:{tag:'Stanton3b',sites:['Wiley Flats','ArcCorp Mining Area 045']}}]);
const surface=flightDirector(surfaceIndex);
function waypoint(t,name,qt){
  const places=[{name:'Stanton'},{name:'Wala'}];
  if(name)places.push({name});
  return surface.step({...pilot,places,flight:{landed:false,gear:1},qt},t);
}
const toWiley={state:4,dest:{name:'Wiley Flats'}};
assert.equal(waypoint(0,null,toWiley).model.name,'Wala');
assert.equal(waypoint(50,null).phase,'cruise');
assert.equal(waypoint(100,'ArcCorp Mining Area 045').phase,'cruise');
assert.equal(waypoint(150,'Wiley Flats').phase,'arrival');
assert.equal(waypoint(200,'Wiley Flats',toWiley).target,'Wiley Flats');
assert.equal(waypoint(250,'Wiley Flats').phase,'cruise');
assert.equal(waypoint(300,null,{state:4,dest:{name:'Unknown'}}).model,null);
console.log('PASS same-moon flight needs the right site for arrival, no origin art for unknown targets');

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
