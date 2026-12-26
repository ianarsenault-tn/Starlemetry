// Exercise the same reference and filter functions shipped to both displays.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {miningReference,miningIndex,miningMatches,miningNote}=new Function(
  fs.readFileSync('studio/map-mining.js','utf8')+'\nreturn {miningReference,miningIndex,miningMatches,miningNote};')();
const records=miningReference();
const systems=new Map(['Stanton','Pyro','Nyx'].map(name=>[name,{type:'system',name}]));
const all=Array.from(new Map(records.filter(r=>r.region==='World').map(({system,name})=>
  [system+'/'+name,{type:'world',system,name,canPlan:true}])).values());
const directory={all,systems},areas=miningIndex(directory),find=(search,extra)=>miningMatches(areas,{search,...extra});
assert.equal(areas.length,30);
assert.equal(all.length,25);
assert.equal(new Set(records.map(r=>[r.system,r.name,r.region,r.gear,r.material].join('/'))).size,records.length);
assert.ok(records.every(r=>r.patch==='5.0'&&r.source.startsWith('https://scminer.rocks/')&&r.reviewed&&!r.coords));
assert.equal(find('HADANITE  aber',{gear:'Hand'})[0].target.name,'Aberdeen');
assert.equal(find('Hadanite',{gear:'Vehicle'}).length,0);
assert.equal(find('Glacosite',{gear:'Vehicle',system:'Pyro'}).length,4);
assert.equal(find('Quantainium',{region:'Belt'})[0].name,'Aaron Halo');
assert.equal(find('Quantainium',{system:'Nyx'}).length,0);
assert.equal(find('ice',{region:'Belt',gear:'Hand'}).length,0);
assert.equal(find('Unknown').length,0);
const matches=find('lindinium',{system:'Nyx',region:'Belt'});
assert.equal(matches.length,2);
const selection=matches[0];
assert.equal(selection.target,systems.get('Nyx'));
assert.match(miningNote({matches,selection},selection.target),/No coordinates/);
assert.equal(miningNote({matches,selection},{type:'site'}),'');
const r=records[0],copy={...all[0]};
for(const invalid of [{patch:'4.8'},{source:''},{reviewed:''},{system:'Pyro'},{region:'City'},{gear:'Unknown'}]){
  assert.equal(miningIndex(directory,[{...r,...invalid}]).length,0);
}
for(const candidates of [[{...copy,canPlan:false}],[copy,{...copy}],[{...copy,type:'station'}]]){
  assert.equal(miningIndex({all:candidates,systems},[r]).length,0);
}
assert.equal(miningIndex({all:[copy,{...copy,system:'Pyro'}],systems},[r])[0].target,copy);
console.log('PASS mining reference:',records.length,'associations,',new Set(records.map(r=>r.material)).size,'materials,',areas.length,'areas');
