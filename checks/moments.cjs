const fs=require('node:fs'),assert=require('node:assert/strict');
const source=['flight','recordings','mfd.combat','mfd.adaptive'].map(name=>
  fs.readFileSync('studio/'+name+'.js','utf8')).join('\n');
const {vehicleWarning,mobileWarning,combatWarnings,flightSummary,flightEvents,readFlight,directory}=
  new Function(source+'\nreturn {vehicleWarning,mobileWarning,combatWarnings,flightSummary,flightEvents,readFlight,directory}')();
const landing={phase:'approach'},low={radar:25,gear:1,vsi:-6,h2:.1};
const prefs={gear:true,sink:5,fuel:15};
for(const code of [undefined,0,1,2,3.5,7,'6'])assert.equal(vehicleWarning({missile:code}),null);
for(const code of [3,4,5,6]){
  const incoming=vehicleWarning({missile:code,hit:6,engines:6},false);
  assert.equal(incoming.id,'missile');
  assert.equal(mobileWarning(landing,low,prefs,incoming),'Incoming missile');
}
assert.equal(vehicleWarning({engines:6,plant:5}).id,'plant');
assert.equal(vehicleWarning({hit:4,proximity:3}).id,'proximity');
assert.equal(vehicleWarning({plant:4},false),null);
assert.equal(vehicleWarning({plant:5},false).id,'plant');
assert.equal(mobileWarning(landing,low,prefs,vehicleWarning({plant:3})),'Gear up on approach');
assert.equal(mobileWarning(landing,low,prefs,vehicleWarning({engines:6})),'Thruster warning');
assert.deepEqual(combatWarnings({alerts:{missile:4,proximity:6,hit:5}}),['Incoming missile','Proximity','Projectile hit']);
const flight=flightSummary(),at=flight.stats.at;
const sample=(seq,shield=.8,speed=71)=>({status:'online',game:3,seated:true,role:1,vehicleType:1,
  ship:'Example',seq:String(seq),flight:{landed:false,gear:1,speed,h2:shield},systems:{shield}});
const cruise={mode:'flight',phase:'cruise',at:{system:'Stanton'}};
flight.push(sample(100),cruise,0);
flight.push(sample(2,.2,50),cruise,100);
assert.equal(flight.stats.h2,null);
flight.push(sample(3,0,200000),{...cruise,mode:'quantum'},200);
flight.push(sample(4,.6,300),cruise,300);
flight.push(sample(5,.5,715),{...cruise,mode:'align'},400);
flight.push(sample(6,-1,0),{...cruise,phase:'touchdown',contact:{vsi:-2}},450);
flight.push(sample(7,.4,0),{...cruise,phase:'touchdown',contact:{vsi:-4}},500);
assert.equal(at.steepest,500);
assert.equal(at.maxSpeed,300);
assert.equal(flight.stats.maxSpeed,300);
assert.equal(at.lowest,200);
assert.equal(flight.stats.lowest,0);
const index=directory([]),events=flightEvents(index);
for(const [i,missile] of [3,4,5,6,1,3].entries()){
  events.push({...sample(i),systems:{alerts:{missile}}},cruise,i*40);
}
assert.equal(events.entries.filter(r=>r.label==='Incoming missile').length,2);
const meta={format:'starlemetry-flight',source:'simulator',startedUtc:'2026-01-01T01:01:01Z',version:1};
const rows=[meta,{t:0,sample:sample(11)},{t:100,bookmark:25,sample:sample(12)},{finish:'stopped',t:210,frames:2,bookmark:204}];
const read=(lines,partial='')=>readFlight(new Blob([lines.map(r=>JSON.stringify(r)+'\n').join(''),partial]).stream(),index);
(async()=>{
 const p=await read(rows);
 assert.deepEqual(p.bookmarks.map(m=>m.t),[25,204]);
 assert.deepEqual(p.bookmarks.map(m=>p.at(m.t)),[0,1]);
 assert.equal(p.count,2);
 assert.equal(p.complete,true);
 const partial=await read(rows.slice(0,-1),'{"t":120,');
 assert.equal(partial.complete,false);
 assert.deepEqual(partial.bookmarks,[{label:'Bookmark 1',t:25}]);
 for(const bookmark of [-1,99,211,1.3,'100',null])await assert.rejects(read([...rows.slice(0,-1),{...rows.at(-1),bookmark}]));
 await assert.rejects(read([meta,rows[1],...Array.from({length:65},(_,i)=>({t:i+1,sample:sample(i+2),bookmark:i+1}))]));
 const old=await read([{...meta,format:'downlink-flight'},rows[1],{finish:'stopped',t:1,frames:1}]);
 assert.deepEqual(old.bookmarks,[]);
 console.log('PASS alert priority, continuity, debrief time points, bookmarks, recovery and legacy playback');
})().catch(error=>{console.error(error);process.exitCode=1});
