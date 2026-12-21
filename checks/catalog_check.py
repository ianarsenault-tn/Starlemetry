"""Verify offline payloads, catalog matching, station directory coverage and source provenance."""
import sys,json,base64,gzip,hashlib,subprocess
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from catalog import entries,systems
sources=json.loads((ROOT/'sdk/sources.json').read_text(encoding='utf8'))
for name,src in sources['files'].items():
    raw=(ROOT/'sdk'/name).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==src['blob'],name
print('PASS unchanged sources from SDK',sources['release'])
html=(ROOT/'Starlemetry.html').read_text(encoding='utf8')
assert '<!--BRIDGE-->' in html and '<meta name="starlemetry-key"' not in html
assert 'Copyright' in html and 'three.js authors' in html
data=json.JSONDecoder().raw_decode(html.split('const catalog=',1)[1])[0]
assert len(data)==len(entries)==len(set(e['file'] for e in entries))==237
digests=set()
for entry,model in zip(data,entries):
    assert entry.pop('thumb').startswith('data:image/webp;base64,') and model==entry
    name=model['file']
    glb=(ROOT/name).read_bytes()
    assert glb[:4]==b'glTF' and int.from_bytes(glb[8:12],'little')==len(glb)
    digests.add(hashlib.sha256(glb).digest())
    pack=(ROOT/'Offline'/name).with_suffix('.js').read_text('ascii')
    filename,compressed=json.loads('['+pack.removeprefix('window.downlinkModel(').removesuffix(');')+']')
    assert filename==name and glb==gzip.decompress(base64.b64decode(compressed)),name
assert len(digests)==len(entries)
print('PASS',len(entries),'distinct GLBs, full matching offline payloads and catalog thumbnails')
directory=[]
for line in (ROOT/'studio/stations.txt').read_text('utf8').splitlines():
    if line and not line.startswith('#'):
        number,name,short,code=line.split('|')
        directory.append([number,name,short,systems[code]])
assert len(directory)==60
js="""
const fs=require('node:fs'),assert=require('node:assert/strict');
const {directory,flightDirector}=require('./studio/flight');
const {entries,rows}=JSON.parse(fs.readFileSync(0,'utf8'));
const index=directory(entries);
for(const e of entries){
  assert.equal(index.resolve({name:e.name},e.system)?.file,e.file,e.name);
}
for(const [number,name,short,system] of rows){
  const e=index.resolve({name},system);
  assert.equal(e?.source,'UEX '+number,name);
  if(short!=='PO')assert.equal(index.resolve({name:short},system),e,short);
}
assert.equal(index.resolve({name:'Pyro Gateway'}),null);
assert.equal(index.resolve({name:'A site near Hurston'}),null);
assert.equal(index.resolve({name:'GrimHEX'}).name,'Grim HEX');
assert.equal(index.resolve({name:'Wiley Flats'}).name,'Wala');
assert.equal(index.resolve({id:'Stanton3b_Wiley_Flats',name:'Localized'}).name,'Wala');
assert.equal(index.resolve({name:'ArcCorp Mining Area 045'}).name,'Wala');
assert.equal(index.resolve({name:'Bueno Ravine'}).name,'Bloom');
assert.equal(index.resolve({name:'Outpost 54'},'Stanton'),null);
assert.equal(index.resolve({name:'Outpost 54 (Aberdeen)'}).name,'Aberdeen');
assert.equal(index.destination({name:'Port Tressler'}).site,null);
assert.equal(index.destination({name:'Lamina OLP (Daymar)'}).model.name,'Lamina OLP');
assert.equal(index.destination({name:'Lamina OLP (Daymar)'}).site,null);
const local=index.locate([{name:'Stanton'},{name:'Aberdeen'},{name:'Outpost 54'}]);
assert.equal(local.site,index.destination({name:'Outpost 54 (Aberdeen)'}).site);
assert.ok(local.site);
assert.equal(index.resolve({name:'Wiley Flats Lookout'}),null);
const bodies=entries.filter(e=>e.surface);
const shared=new Map();
let total=0,custom=0;
for(const e of bodies){
  for(const name of e.surface.sites){
    const dedicated=entries.find(entry=>entry.name===name&&entry.style);
    if(dedicated)custom++;
    assert.equal(index.resolve({name:name+' ('+e.name+')'}),dedicated||e,name);
    assert.equal(index.resolve({id:e.surface.tag+'_'+name}),dedicated||e,name);
    if(!shared.has(name))shared.set(name,[]);
    shared.get(name).push(e);
    total++;
  }
}
for(const [name,matches] of shared){
  const model=index.resolve({name});
  if(model?.style)continue; // A dedicated model takes priority.
  assert.equal(model,matches.length===1?matches[0]:null,name);
}
console.log('PASS',total-custom,'surface mappings across',bodies.length,'bodies,',custom,'dedicated platforms and shared names');
assert.equal(index.resolve({id:'microTech',name:'localized name'}).name,'microTech');
const d=flightDirector(index);
const s={status:'online',game:3,role:1,seated:true,vehicleType:1,ship:'test',flight:{vsi:-5,gear:1,radar:0}};
const phase=t=>d.step(s,t).mode;
assert.equal(phase(0),'flight');assert.equal(phase(900),'flight');
s.flight.radar=500;
assert.equal(phase(1000),'flight');assert.equal(phase(1649),'flight');assert.equal(phase(1650),'approach');
s.flight.vsi=12;
assert.equal(phase(1700),'approach');assert.equal(phase(3050),'approach');assert.equal(phase(3101),'flight');
s.flight.gear=2;assert.equal(phase(3150),'approach');
s.qt={state:4,dest:{name:'Monox'}};
assert.equal(phase(3200),'quantum');
s.status='stale';assert.equal(phase(3300),'standby');
console.log('PASS all canonical names and 60 station-directory entries, transitions and ambiguity checks');
"""
subprocess.run(['node','-e',js],input=json.dumps({'entries':entries,'rows':directory}),text=True,cwd=ROOT,check=True)
for system in systems.values():
    print(system,dict(Counter(e['group'] for e in entries if e['system']==system)))
