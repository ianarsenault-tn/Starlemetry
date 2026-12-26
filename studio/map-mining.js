// A hand-reviewed subset of area associations. No drop rates or coordinates.
// Keep survey data separate from game locations, profiles, commands and routes.
function miningReference(){
  const source='https://scminer.rocks/data/ore-by-location';
  const patch='5.0',reviewed='2026-12-26';
  const records=[];
  function area(system,region,name,ship,vehicle='',hand=''){
    for(const [gear,materials] of Object.entries({Ship:ship,Vehicle:vehicle,Hand:hand})){
      for(const material of materials.split(' ').filter(Boolean)){
        records.push({system,region,name,gear,material,source,patch,reviewed});
      }
    }
  }
  const stanton=(name,ship,hand)=>area('Stanton','World',name,ship,'Beradom Feynmaline Glacosite',hand);
  stanton('Aberdeen','Agricium Quantainium Titanium','Hadanite');
  stanton('Arial','Agricium Copper Quantainium','Hadanite');
  stanton('Calliope','Ice Iron Quantainium','Janalite');
  stanton('Cellin','Agricium Quantainium Taranite','Hadanite');
  stanton('Clio','Copper Ice Quantainium Taranite','Janalite');
  stanton('Daymar','Agricium Quantainium Titanium','Hadanite');
  stanton('Euterpe','Copper Ice Quantainium Taranite','Janalite');
  stanton('Hurston','Agricium Copper Quantainium','Hadanite');
  stanton('Ita','Agricium Copper Quantainium','Hadanite');
  stanton('Lyria','Iron Laranite Quantainium Tungsten','Janalite');
  stanton('Magda','Agricium Iron Quantainium','Hadanite');
  stanton('microTech','Ice Iron Quantainium','Janalite');
  stanton('Wala','Copper Laranite Quantainium Tungsten','Janalite');
  stanton('Yela','Agricium Quantainium Taranite','Hadanite');

  const pyro=(...args)=>area('Pyro','World',...args);
  pyro('Pyro I','Copper Iron Stileron Taranite','Beradom','Hadanite');
  pyro('Monox','Copper Iron Stileron Taranite','Glacosite','Hadanite');
  pyro('Bloom','Bexalite Gold Riccite Stileron','Beradom','Janalite');
  pyro('Pyro IV','Bexalite Gold Laranite Stileron','Feynmaline','Hadanite');
  pyro('Ignis','Bexalite Gold Laranite Riccite','Feynmaline','Hadanite');
  pyro('Vatra','Bexalite Gold Laranite Riccite','Beradom Glacosite','Hadanite');
  pyro('Adir','Bexalite Gold Riccite Tungsten','Glacosite','Hadanite');
  pyro('Fairo','Bexalite Gold Laranite Tungsten','Beradom','Hadanite');
  pyro('Fuego','Agricium Bexalite Gold Titanium','Feynmaline','Janalite');
  pyro('Vuur','Agricium Bexalite Gold Titanium','Glacosite','Hadanite');
  pyro('Terminus','Agricium Bexalite Gold Stileron','Feynmaline','Janalite');

  area('Stanton','Belt','Aaron Halo','Agricium Beryl Ice Quantainium');
  area('Stanton','Belt','Yela Asteroid Belt','Agricium Copper Ice Titanium');
  area('Pyro','Belt','Akiro Cluster','Laranite Riccite Stileron Torite');
  area('Nyx','Belt','Glaciem Ring','Bexalite Gold Lindinium Savrilium');
  area('Nyx','Belt','Keeger Belt','Bexalite Gold Lindinium Savrilium');
  return records;
}

function miningIndex(directory,records=miningReference()){
  const areas=new Map(),worlds=new Map();
  for(const node of directory.all){
    if(node.type!=='world'||!node.canPlan)continue;
    const key=node.system+'/'+node.name;
    worlds.set(key,worlds.has(key)?null:node);
  }
  for(const record of records){
    const {system,region,name,gear,material,source,patch,reviewed}=record;
    if(patch!=='5.0'||!source||!reviewed||!material||!name||!['World','Belt'].includes(region)||
        !['Ship','Vehicle','Hand'].includes(gear)||(region==='Belt'&&gear!=='Ship'))continue;
    const target=region==='World'?worlds.get(system+'/'+name):directory.systems.get(system);
    if(!target)continue;
    const id=[system,region,name].join('/');
    if(!areas.has(id))areas.set(id,{id,name,system,region,target,records:[]});
    areas.get(id).records.push(record);
  }
  return [...areas.values()].sort((a,b)=>a.name.localeCompare(b.name,'en'));
}

function miningMatches(areas,{gear,system,region,search}){
  const words=search.trim().toLowerCase().split(/\s+/);
  const matches=[];
  for(const area of areas){
    if((system&&area.system!==system)||(region&&area.region!==region))continue;
    const records=area.records.filter(r=>(!gear||gear===r.gear)&&
      words.every(word=>(r.name+' '+r.material).toLowerCase().includes(word)));
    if(records.length)matches.push({...area,records});
  }
  return matches;
}

// Stable catalogue keys keep the equipment filters independent of display text.
const miningGear={
  Ship:['Mining ship','Prospector or MOLE','M12 2 8 10 2 15v4l8-3 2 4 2-4 8 3v-4l-6-5zM9 20v2m6-2v2'],
  Vehicle:['Ground vehicle','ROC or ROC-DS','M2 15V9h8l3-4h4l2 7h3v4h-2m-6 0H9M7 9 4 3H2m14 6h2M9 17a3 3 0 1 1-6 0 3 3 0 1 1 6 0Zm11 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z'],
  Hand:['Hand tool','Multi-Tool','M3 6h13v7h-6l-2 8H4l2-8H3zM16 8h4v3h-4m-6 5h3l1-3M7 9h4']
};
function gearLabel(gear){
  const [name,example,d]=miningGear[gear],ns='http://www.w3.org/2000/svg';
  const label=document.createElement('b'),icon=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
  label.className='mineMethod';
  label.title=name+' · '+example;
  icon.setAttribute('viewBox','0 0 24 24');
  icon.setAttribute('aria-hidden','true');
  path.setAttribute('d',d);icon.append(path);
  label.append(icon,name);
  return label;
}

function preferredGear(){
  if(document.body.classList.contains('manualMining')||(typeof playback!=='undefined'&&playback))return '';
  return miningEquipment(recent);
}
function miningLayer(directory,state,visit,render){
  const modal=$('mineDialog'),open=$('mineOpen'),list=$('mineList'),query=$('mineSearch');
  const areas=state.miningAreas;
  let applied=null;
  const filters=()=>({search:query.value,gear:$('mineGear').value,region:$('mineRegion').value,system:$('mineSystem').value});
  function restore(filter){
    query.value=filter?.search||'';
    for(const key of ['Gear','Region','System'])$('mine'+key).value=filter?.[key.toLowerCase()]||'';
  }
  function apply(matches,selection){
    applied=matches.length?filters():null;
    const worlds=new Set(),parents=new Set();
    for(const area of matches){
      if(area.region!=='World')continue;
      worlds.add(area.target);
      for(let n=area.target.parent;n?.type==='world';n=n.parent)parents.add(n);
    }
    const names=new Set(matches.flatMap(area=>area.records.map(r=>r.material)));
    const title=names.size===1?[...names][0]:'Mining';
    state.showMineables=!!applied;
    state.mining=applied?{worlds,parents,matches,selection}:null;
    write('mineLabel',applied?title+' · '+matches.length:'Mining');
    writeAttr(open,'aria-label',applied?'Mining reference, '+title+', '+matches.length+' areas':'Mining reference');
    open.classList.toggle('mineActive',!!applied);
    modal.close();
    if(selection)visit(selection.target);
    else if(applied){
      // Start on the current matching body or the nearest relevant system overview.
      const inSystem=matches.some(area=>area.system===state.system.name);
      if(worlds.has(state.focus)&&!state.points)render();
      else visit(inSystem?state.system:directory.systems.get(matches[0].system));
    }else render();
  }
  function update(){
    const matches=miningMatches(areas,filters());
    const suggested=preferredGear(),hint=$('mineSuggest');
    hint.hidden=!suggested||suggested===$('mineGear').value;
    if(!hint.hidden){
      hint.textContent=suggested==='Ship'?'Use ship':'Use rover';
      hint.title='Filter by your current equipment · '+miningGear[suggested][0];
      hint.onclick=()=>{$('mineGear').value=suggested;update()};
    }
    list.replaceChildren();list.scrollTop=0;
    write('mineCount',matches.length+(matches.length===1?' area':' areas'));
    $('mineShow').disabled=!matches.length;
    $('mineShow').onclick=()=>apply(matches,null);
    $('mineReset').disabled=!Object.values(filters()).some(Boolean);
    if(!matches.length){
      const p=document.createElement('p');
      p.textContent='No reports for these filters. Try another material or reset the filters.';
      list.append(p);return;
    }
    for(const area of matches){
      const row=document.createElement('button'),info=document.createElement('span');
      const name=document.createElement('strong'),type=document.createElement('small'),arrow=document.createElement('i');
      name.textContent=area.name;
      type.textContent=area.system+' · '+(area.region==='Belt'?'Belt · System view':area.target.kind);
      arrow.setAttribute('aria-hidden','true');
      info.append(type,name);
      for(const gear of ['Ship','Vehicle','Hand']){
        const materials=area.records.filter(r=>r.gear===gear).map(r=>r.material);
        if(!materials.length)continue;
        const line=document.createElement('span');
        line.append(gearLabel(gear),materials.join(' · '));info.append(line);
      }
      row.append(info,arrow);
      row.onclick=()=>apply(matches,area);
      list.append(row);
    }
  }
  function show(){
    restore(applied);update();
    $('mineOff').hidden=!applied;
    modal.showModal();
  }
  $('mineClose').onclick=()=>modal.close();
  $('mineReset').onclick=()=>{restore(null);update()};
  $('mineOff').onclick=()=>apply([],null);
  $('mineFilters').addEventListener('input',update);
  modal.addEventListener('keydown',e=>e.stopPropagation());
  modal.addEventListener('close',()=>{if(!modal.open)list.replaceChildren()});
  return show;
}

function miningNote(layer,node){
  if(!layer)return '';
  const {selection,matches}=layer;
  if(node.type==='system'){
    const local=matches.filter(area=>area.system===node.name);
    if(!local.length)return 'No matching reports here. Open Mining to explore other systems.';
    const belts=local.filter(area=>area.region==='Belt');
    if(selection?.region==='Belt'&&selection.target===node)
      return selection.name+' · '+selection.records.map(r=>r.material).join(', ')+' · Belt report only. No coordinates.';
    const count=local.length-belts.length;
    return (count?count+(count===1?' matching world':' matching worlds')+'. ':'')+
      (belts.length?'Belt reports · '+belts.map(area=>area.name).join(', ')+'. ':'')+'Reference only.';
  }
  return '';
}

// The reference covers whole worlds. A selected site keeps its own description
// and coordinates while this strip continues to describe its parent body.
function showAreaReport(state,world,visit){
  const panel=$('mapMinerals'),toggle=$('mapMineables');
  const on=!!world&&state.showMineables;
  visible('mapMinerals',on);
  writeAttr(toggle,'aria-checked',on);
  panel.replaceChildren();
  state.reportWorld=null;
  if(!world)return;
  const areas=state.miningAreas;
  const area=areas.find(a=>a.target===world);
  const matches=state.mining?.matches.find(a=>a.target===world)?.records;
  const count=area?.records.length||0;
  const summary=!count?'No reports':!state.mining?count+' materials':
    (matches?.length||0)+' of '+count+' matched';
  write('mapMineCount',summary);
  toggle.title='Show or hide area reports for '+world.name+'. Scan in game for deposits.';
  if(!on)return;

  const title=document.createElement('div'),heading=document.createElement('b');
  heading.textContent='Area report';
  title.append(heading,world.name);
  panel.append(title);
  if(!area){
    const moons=areas.filter(a=>a.target.parent===world);
    const empty=document.createElement('div');
    empty.className='mineEmpty';
    empty.append(moons.length?'No local reports. Explore nearby moons':'No area reports. Scan in game for deposits.');
    panel.append(empty);
    for(const moon of moons){
      const link=document.createElement('button');
      link.textContent=moon.name;
      link.title='View mineables on '+moon.name;
      link.onclick=()=>visit(moon.target);
      empty.append(link);
    }
    return;
  }
  state.reportWorld=world;
  for(const gear of ['Ship','Vehicle','Hand']){
    const records=area.records.filter(r=>r.gear===gear);
    if(!records.length)continue;
    const section=document.createElement('div'),row=document.createElement('span');
    const method=gearLabel(gear);
    if(gear===preferredGear()){
      method.classList.add('suggested');
      method.title+=' · Matches your vehicle';
      const hint=document.createElement('small');hint.textContent='Your vehicle';method.append(hint);
    }
    section.append(method,row);
    panel.append(section);
    for(const [i,record] of records.entries()){
      if(i)row.append(' · ');
      if(matches?.includes(record)){
        const hit=document.createElement('mark');
        hit.textContent=record.material;
        row.append(hit);
      }else row.append(record.material);
    }
  }
}
