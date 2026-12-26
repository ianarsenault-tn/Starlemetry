// A plan is advisory. This directory has no write path to the game.
function mapDirectory(entries,lookup){
  const systems=new Map(),models=new Map(),all=[];
  const prefixes={Hurston:'HUR',Crusader:'CRU',ArcCorp:'ARC',microTech:'MIC',
    'Pyro I':'PYR1',Monox:'PYR2',Bloom:'PYR3','Pyro V':'PYR5',Terminus:'PYR6'};
  function add(parent,name,type,kind,asset=null){
    const node={parent,name,type,kind,asset,system:parent?.system||name,children:[],points:[]};
    parent?.children.push(node);
    if(asset)models.set(asset,node);
    all.push(node);
    return node;
  }
  for(const e of entries){
    if(!systems.has(e.system))systems.set(e.system,add(null,e.system,'system','Star system'));
    if(!e.style) add(null,e.name,'world',e.kind,e).system=e.system;
  }
  const worlds=[...models.values()];
  const world=name=>worlds.find(n=>n.name===name);
  for(const n of worlds){
    n.parent=world(n.name==='Pyro IV'?'Pyro V':n.asset.parent)||systems.get(n.system);
    n.parent.children.push(n);
    if(n.name==='Delamar')continue;
    for(let i=1;i<=6;i++)add(n,'OM-'+i,'marker',i===1?'North pole':i===2?'South pole':'Equatorial marker');
    // L1–L5 are a reference frame. Only associate a model with an indexed station.
    for(let i=1;i<=5;i++){
      const code=prefixes[n.name];
      const point=add(n,(code?code+'-':'')+'L'+i,'point','Lagrange reference');
      point.slot=i;
      n.points.push(point);
    }
  }
  for(const e of entries.filter(e=>e.style)){
    const code=[e.name,...e.alias].map(s=>s.match(/^(ARC|HUR|MIC|CRU|PYR\d)[- ]L([1-5])\b/)).find(Boolean);
    const primary=code&&worlds.find(n=>prefixes[n.name]===code[1]);
    const point=primary?.points[Number(code?.[2])-1];
    const station=add(point||world(e.parent)||systems.get(e.system),e.name,'station',e.kind,e);
    for(const name of e.facilities||[])add(station,name,'facility','Station POI');
  }
  for(const n of worlds){
    const names=new Set(n.asset.surface?.sites||[]);
    for(const name of n.asset.alias)if(/spaceport$/i.test(name))names.add(name);
    n.sites=[];
    for(const name of names){
      if(!lookup.resolve({name},n.system)?.style){
        const site=add(n,name,'site','Surface POI');
        site.coords=n.asset.coordinates?.[name];
        site.unmarked=n.asset.unmarked?.includes(name);
        n.sites.push(site);
      }
    }
    n.mapped=n.sites.filter(site=>site.coords);
  }
  // The model index is fixed by verify_map_ids. POI order, aliases and labels can change independently.
  const byId=new Map(),numbers=new Map(entries.map((entry,i)=>[entry,i]));
  for(const n of all){
    n.id=n.type==='system'?'s/'+normalize(n.name):n.asset?'m/'+numbers.get(n.asset):
      'm/'+numbers.get(n.parent.asset)+'/'+n.type+'/'+normalize(n.name);
    if(byId.has(n.id)||n.id.includes('undefined'))throw Error('Duplicate or invalid map ID '+n.id);
    n.canPlan=n.type!=='system'&&n.type!=='point'&&!(n.asset||n.parent?.asset)?.status;
    byId.set(n.id,n);
    n.context=n.parent&&n.parent.type!=='system'?n.parent.name:n.system;
    if(n.type==='site'||n.type==='facility'){
      n.symbol=poiSymbol(n);
      n.kind=n.symbol.name;
    }
    const keys=[n.name,...(n.asset?.alias||[])];
    if(n.type==='point')keys.push('L'+n.slot,'Lagrange '+n.slot);
    n.terms=keys.map(normalize);
    n.search=normalize([n.name,n.context,n.system,n.kind,...keys].join(' '));
  }
  function resolve(entry,site,place){
    const n=models.get(entry),ids=[site,place?.name,place?.id].filter(Boolean).map(normalize);
    const local=n?.children.find(c=>['facility','site','marker','point'].includes(c.type)&&ids.includes(normalize(c.name)));
    return local||n||null;
  }
  return {all,systems,models,resolve,byId};
}

// Directory and projected labels share one set of pictograms. Names classify
// landmarks for browsing only. They say nothing about current access.
const poiSymbols=[
  ['Spaceport',/Spaceport|Landing Zone/i,'M12 2v20M3 15l9-8 9 8-9-3zM8 21l4-3 4 3'],
  ['City district',/^(Area\d+.*|Lorville|New Babbage|Orison)$/i,'M2 21h20M4 21V9h5v12M9 10V4h6v17M15 12h5v9M12 4V1'],
  ['Medical',/Clinic|Hospital|Medstation|Care Center|Orison General|Maria Pure of Heart|Green Imperial Medical|Pharmacy/i,'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z'],
  ['Security',/^HDRSO-|Security|Klescher|Contested Zone|Ghost Arena/i,'M12 2 4 5v6q0 6 8 11 8-5 8-11V5zM12 7v5m0 4v.1'],
  ['Mining',/^HDMS-|Mining|Mines|Mineral Reserve|Kudre Ore|^Ore Refinery$|^Refinery Supply Shop$/i,'M4 20 16 8M7 4q11-1 13 13L14 10z'],
  ['Salvage',/Salvage|Scrap|Reclamation|Waste|Breaker Yard/i,'M5 6h14l-1 15H6zM3 6h18M9 6V3h6v3M10 10v7m4 0v-7'],
  ['Research',/Research|^Onyx Facility|Data ?Center/i,'M9 3h6M10 3v7L4 20q8 3 16 0l-6-10V3M8 14h8'],
  ['Agriculture',/Farm|Growery|Hydroponics/i,'M4 20 16 8M7 17Q0 6 20 3q0 20-13 14Z'],
  ['Logistics',/Distribution|Logistics|Depot|Cargo|Storage|Transport Hub|^HDSF-/i,'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M8 5l9 5'],
  ['Industry',/Processing|Production|Workcenter|Manufacturing|^HDPC-/i,'M3 20V4h4l1 9 6-5v5l7-5v12zM7 16h2m4 0h3'],
  ['Shelter',/Shelter/i,'M2 12 12 3l10 9M5 10v11h14V10M10 21v-7h4v7'],
  ['Station POI',null,'M3 7h18v10H3zM7 7V4h10v3M7 17v3h10v-3M8 12h8'],
  ['Surface POI',null,'M19 10q0 5-7 12-7-7-7-12a7 7 0 1 1 14 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0']
].map(([name,pattern,path])=>({name,pattern,path}));
function poiSymbol(node){
  return poiSymbols.find(s=>s.pattern?.test(node.name))||poiSymbols.at(node.type==='facility'?-2:-1);
}

// Short offline pilot notes. A directory entry does not guarantee that a
// service is open, that the site has a QT marker or that landing is permitted.
const poiNotes={
  Area18:'ArcCorp’s main landing zone. Cityflight connects the central plaza to Riker Memorial Spaceport.',
  'Area18 Central':'Central district of Area18. Take Cityflight to reach the spaceport.',
  'Riker Memorial Spaceport':'Area18’s spaceport. Look for the Y-shaped terminal and Cityflight service to the plaza.',
  'Bevic Convention Center':'Exhibition venue in Area18. Event access varies.',
  DefenseCon:'A limited-time Drake exhibition at Area18. Check the event schedule before visiting.',
  'Wiley Flats':'An outpost on Wala, one of ArcCorp’s two moons.',
  'Cloudrest Retreat':'A cluster of floating platforms outside Orison.',
  'Empyrean Park':'A cluster of floating platforms outside Orison.',
  'Prospect Point':'A cluster of floating platforms outside Orison.',
  'Admin Center':'An administrative platform in Inspiration Business Park outside Orison.',
  'Tobin Center':'An event venue in New Babbage.',
  'Operations Depot Lyria-1':'A remote operations depot on Lyria with restricted access.',
  Lorville:'Hurston’s industrial capital. Teasa Spaceport connects to the city by train.',
  'Teasa Spaceport':'Lorville’s spaceport. Take the city train to the residential and commercial districts.',
  Orison:'Crusader’s floating city. Shuttle lines connect the platforms to August Dunlow Spaceport.',
  'August Dunlow Spaceport':'Orison’s spaceport, linked to the city platforms by shuttle.',
  'New Babbage':'The main city on microTech. The Metroloop connects the Commons, Aspire Grand and the spaceport.',
  'New Babbage Interstellar Spaceport':'The main spaceport for New Babbage. The Metroloop serves the Commons and Aspire Grand.',
  'Klescher Rehabilitation Facility':'A prison complex on Aberdeen. Access to the compound is restricted.',
  'Ghost Hollow':'A settlement built around a wrecked Reclaimer on microTech.',
  'Contested Zone':'An area for armed encounters inside the station. Expect other players.',
  'Ghost Arena':'An arena inside the station. Check current event access before entering.',
  'Cargo Center':'Station freight services. Follow signs for the cargo center from the elevators.',
  Pharmacy:'A station shop for medical supplies.',
  'Platinum Bay':'A shop for ship components. Stock varies by station.',
  'Traveler Rentals':'Vehicle rental counter. Check the terminal for available models and rental periods.'
};
const poiTypes=[
  [/^(Solanki|Brushwood|Hartmoore)$/,'A platform in Inspiration Business Park outside Orison.'],
  [/^Area\d+$/,'An industrial and commercial district on ArcCorp.'],
  [/Clinic|Hospital|Medstation|Care Center|Orison General|Maria Pure of Heart|Green Imperial Medical/,'Medical facility. Check local terminals for treatment or regeneration services.'],
  [/^Onyx Facility/,'An inactive ASD research facility with restricted access.'],
  [/^Farro Data Center/,'A data center supporting ASD science facilities.'],
  [/^Lazarus Transport Hub/,'An ASD transport center with restricted access.'],
  [/^HDRSO-/,'A remote Hurston Dynamics security outpost.'],
  [/^HDSF-/,'A Hurston Dynamics storage facility. Check access restrictions before approaching.'],
  [/^HDPC-/,'A Hurston Dynamics production center for authorized personnel.'],
  [/SecurityCenter|Security Post/,'A security installation. Check for restricted airspace before approaching.'],
  [/DataCenter|Data Center|OpCenter/,'A data or operations facility. Check site access before landing.'],
  [/PAF-/,'A decommissioned alignment facility for an orbital laser platform.'],
  [/Mining Compound/,'A mining compound listed as closed due to unstable conditions.'],
  [/^HDMS-|Mining|Mines|Mineral Reserve|Kudre Ore/,'A mining site. Check local contracts before making a cargo run.'],
  [/Shelter/,'A surface shelter that can serve as a landmark for ground travel.'],
  [/Research/,'A surface research outpost.'],
  [/Salvage|Scrap|Reclamation|Waste|Breaker Yard/,'An industrial salvage or waste handling site.'],
  [/Farm|Growery|Hydroponics/,'An agricultural outpost.'],
  [/Processing|Production|Workcenter|Manufacturing/,'An industrial production or processing site.'],
  [/Distribution|Logistics|Depot/,'A logistics site. Verify the exact delivery address against your contract.'],
  [/Vision Center|Exhibition Hall/,'An exhibition venue. Event access varies.'],
  [/^Pyro\d |^Stanton4 /,'A catalog designation. A named destination has not been verified.']
];
// Floor references apply only to this interior, even when another facility shares its name.
const levskiNotes={
  "Cargo Deck": "Level 00. Trade commodities here. The exterior airlock and landing pads are on this level.",
  "Mercy Hospital": "Sublevel 01. Seek medical care on the same level as the hangars and security checkpoint.",
  "Home & Heart": "Sublevel 01. The habs share a level with Mercy Hospital and the hangars.",
  "Teach's Ship Shop": "Sublevel 01. Browse ships and ship components near the hangar level.",
  "Grand Barter Bazaar": "Sublevel 02. Look for market stalls selling clothing, furnishings and food. Armor and weapon shops are on this floor.",
  "Conscientious Objects": "Sublevel 02. Shop for personal weapons on the bazaar level.",
  "Cordry's Armor": "Sublevel 02. Browse personal armor on the bazaar level.",
  "Café Musain": "Sublevel 02. A bar on the same floor as the Grand Barter Bazaar.",
  "Borehole Station": "Sublevel 02. Check here for mining work. Ore processing is one floor down.",
  "Ore Refinery": "Sublevel 03. Process ore or salvaged material here. Check this floor for mining vehicle rentals.",
  "Refinery Supply Shop": "Sublevel 03. Look for mining supplies on the refinery deck."
};
function namedNote(pick){
  if(pick.type==='facility'&&pick.system==='Nyx'&&pick.parent.name==='Levski'&&Object.hasOwn(levskiNotes,pick.name))return levskiNotes[pick.name];
  return Object.hasOwn(poiNotes,pick.name)?poiNotes[pick.name]:null;
}
function poiInfo(pick){
  const {name,parent,coords,unmarked}=pick;
  const note=namedNote(pick)||poiTypes.find(([pattern])=>pattern.test(name))?.[1];
  if(pick.type==='facility')return note||'A facility inside '+parent.name+'. Check the station directory for directions.';
  const description=note||'An outpost on '+parent.name+(parent.asset.kind==='Moon'?', a moon of '+parent.parent.name:' in '+parent.system)+'.';
  if(!coords)return description+' No reliable surface position is available.';
  if(unmarked)return description+' This site may be hidden on the in-game map.';
  // Surface arc between indexed sites, not distance from the player or a flight route.
  const [lat,lon]=coords.map(deg=>deg*Math.PI/180);
  let nearest,km=Infinity;
  for(const site of parent.mapped){
    if(site===pick||site.unmarked)continue;
    const [a,b]=site.coords.map(deg=>deg*Math.PI/180);
    const dot=Math.sin(lat)*Math.sin(a)+Math.cos(lat)*Math.cos(a)*Math.cos(lon-b);
    const distance=parent.asset.radiusKm*Math.acos(Math.min(1,Math.max(-1,dot)));
    if(distance>=1&&distance<km){km=distance;nearest=site;}
  }
  return description+(nearest?' About '+Math.round(km).toLocaleString()+' km along the surface to '+nearest.name+'.':'');
}

function setupNavigation({trigger=$('openMap'),onClose,thumbnailUrl,journal,planRequest}={}){
  const dialog=$('starMap'),search=$('mapSearch'),list=$('mapResults'),scope=$('mapFilters');
  const state={system:null,focus:null,pick:null,points:false,here:null,jump:null,plan:null,filter:'',showPois:true,showMineables:false};
  let directory,scene,decision,rows=[],limit,following=false,planner;
  // One public image directory keeps map selections off the hosting service.
  // The PC and the offline client already carry their thumbnails inline.
  let thumbnails;
  const imageObserver=thumbnailUrl&&new IntersectionObserver(changes=>{
    for(const {target,isIntersecting} of changes){
      if(!isIntersecting||!target.isConnected)continue;
      imageObserver.unobserve(target);
      thumbnails??=fetch(thumbnailUrl,{signal:AbortSignal.timeout(10000)}).then(r=>{
        if(!r.ok)throw Error();
        return r.json();
      }).catch(()=>{thumbnails=null;return null});
      thumbnails.then(images=>{
        const src=images?.[target.dataset.thumb];
        if(target.isConnected&&src?.startsWith('data:image/webp;base64,'))target.src=src;
      });
    }
  });
  const button=(text,fn)=>{
    const el=document.createElement('button');el.textContent=text;el.onclick=fn;return el;
  };
  function viewFor(node){
    if(node.type==='system')return null;
    return node.asset?node:node.parent;
  }
  function follow(on){
    following=on;
    writeAttr($('mapFollow'),'aria-pressed',on);
    $('mapFollow').querySelector('span').textContent=on?'Following':'Follow';
    const target=state.jump||state.here;
    if(on&&target&&target!==state.pick)visit(target,false,null,true);
  }
  function visit(node,points=false,category=null,automatic=false){
    if(!node)return;
    if(!automatic&&following)follow(false);
    const focus=viewFor(node),system=directory.systems.get(node.system);
    points=points||node.type==='point';
    const changed=system!==state.system||focus!==state.focus||state.points!==points;
    if(changed&&state.system)scene.capture();
    Object.assign(state,{system,focus,pick:node,points});
    search.value='';
    const nearby=focus?.children.some(n=>n.asset&&!n.asset.status);
    const hasSites=focus?.children.some(n=>n.type==='site'||n.type==='facility');
    state.filter=category||(points?'Lagrange':!focus?'Worlds':node.type==='marker'?'Markers':
      node.type==='site'||node.type==='facility'||focus.type==='station'?'POIs':
      nearby?'Nearby':hasSites?'POIs':'Markers');
    if(changed)scene.show();
    scene.center();
    render();
    // The result or breadcrumb that owned focus may have been replaced.
    if(document.activeElement===body||document.activeElement===search)$('mapOverlay').focus({preventScroll:true});
  }
  function up(){
    const {focus,points,pick,system}=state;
    visit(points||pick!==focus?focus||system:focus?.parent||system);
  }
  function render(){
    const {focus,pick,points,system}=state;
    for(const b of $('mapSystems').children)writeAttr(b,'aria-pressed',b.textContent===system.name);
    const trail=$('mapTrail');
    trail.replaceChildren();
    const path=[];
    for(let n=focus||system;n;n=n.parent)path.unshift(n);
    for(const n of path)trail.append(button(n.name,()=>visit(n)));
    if(points)trail.append(button('Lagrange',()=>visit(focus,true)));
    $('mapBack').disabled=!focus;
    let title=pick.name,kind=pick.kind;
    if(!focus){
      title=system.name+' system';
      const count=t=>directory.all.filter(n=>n.system===system.name&&n.type===t).length;
      kind=count('world')+' worlds  ·  '+count('station')+' stations & sites';
    }else if(points&&pick===focus){
      title=focus.name+' · L1–L5';kind='Orbital reference · '+focus.parent.name;
    }else{
      if(pick.type==='point'&&pick.children.length)kind='Lagrange station · '+pick.children[0].name;
      else if(pick.type==='point')kind='Reference only · No station indexed';
      else kind=pick.context+'  /  '+kind+(pick.asset?.status?'  ·  '+pick.asset.status:'');
      if(pick.coords){
        const [lat,lon]=pick.coords;
        kind+=' · ≈ '+Math.abs(lat)+'°\u00a0'+(lat>=0?'N':'S')+'  '+Math.abs(lon)+'°\u00a0'+(lon>=0?'E':'W');
      }else if(pick.type==='facility')kind+=' · Interior';
      else if(pick.type==='site')kind+=' · Area only';
    }
    write('mapKind',kind);write('mapTitle',title);
    const poi=pick.type==='site'||pick.type==='facility';
    const note=poi?poiInfo(pick):points?'':miningNote(state.mining,pick);
    visible('mapInfo',!!note);
    write('mapInfo',note);
    updateLayer();
    visible('mapJournal',!!journal&&!!pick.canPlan&&!points);
    visible('mapPin',!!focus&&!points&&!focus.asset.status);
    results();
    route();
  }
  function updateLayer(){
    const {focus,points,showPois}=state,layer=$('mapPois');
    const world=focus?.type==='world'&&!points;
    visible('mapLayers',world);
    visible('mapPois',world);
    showAreaReport(state,world?focus:null,visit);
    if(!world)return;
    const total=focus.sites.length,mapped=focus.mapped.length;
    layer.disabled=!mapped;
    writeAttr(layer,'aria-checked',!!mapped&&showPois);
    write('mapCoverage',total?mapped+' of '+total+' mapped':'No mapped POIs');
    layer.title=mapped?'Show or hide all mapped sites on '+focus.name+'. Rotate to see the far side.':
      'No known surface coordinates on '+focus.name+'.';
  }
  function route(){
    const {pick,plan}=state;
    const active=plan===pick;
    writeAttr($('mapPin'),'aria-pressed',active);
    const next=active&&planner?.hasNext;
    write('mapPinText',next?'Next stop':active?'Clear waypoint':'Set waypoint');
    writeAttr($('mapClear'),'aria-label',planner?.hasNext?'Advance to next stop':'Clear personal waypoint');
    $('mapClear').title=$('mapClear').getAttribute('aria-label');
    planner?.selection();
    write('mapPlanName',plan?qualified(plan):'None set');
    $('mapWaypoint').disabled=!plan;
    visible('mapClear',!!plan);
    if(trigger){
      trigger.classList.toggle('hasPlan',!!plan);
      trigger.title=plan?'Star map (M) · '+qualified(plan):'Star map (M)';
    }
    scene.refresh();
  }
  function qualified(n){
    return n.asset?n.name:n.context+' / '+n.name;
  }
  function results(){
    const {system,focus,points,pick,filter}=state;
    imageObserver?.disconnect();
    scope.replaceChildren();list.replaceChildren();list.scrollTop=0;
    const query=normalize(search.value);
    const tabs=!focus?['Worlds','Stations','POIs','Lagrange']:focus.type==='station'?['POIs']:
      ['Nearby','POIs',...(focus.points.length?['Markers','Lagrange']:[])];
    for(const tab of tabs){
      const b=button(tab,()=>visit(focus||system,!!focus&&tab==='Lagrange',tab));
      writeAttr(b,'aria-pressed',!query&&filter===tab);
      scope.append(b);
    }
    const within=focus?focus.children:directory.all.filter(n=>n.system===system.name);
    const types={Worlds:['world'],Stations:['station'],POIs:['site','facility'],Nearby:['world','station'],Markers:['marker'],Lagrange:['point']};
    if(query){
      const words=search.value.split(/\s+/).map(normalize).filter(Boolean);
      // A city's exact name outranks an alias on its parent world.
      const rank=n=>n.terms[0]===query?0:n.terms.includes(query)?1:n.terms[0].startsWith(query)?2:
        n.terms.some(t=>t.startsWith(query))?3:4;
      rows=directory.all.filter(n=>n.terms.includes(query)||words.every(w=>n.search.includes(w)))
        .sort((a,b)=>rank(a)-rank(b)||Number(b.system===system.name)-Number(a.system===system.name));
    }else if(pick.type==='point'&&pick.children.length)rows=pick.children.concat(focus.points);
    else {
      rows=within.filter(n=>types[filter].includes(n.type));
      if(!focus&&filter==='Lagrange')rows=rows.filter(n=>n.parent.parent===system);
    }
    write('mapScope',query?'All systems':points?'Lagrange points':focus?.name||system.name+' directory');
    write('mapCount',rows.length);
    if(!rows.length){
      const empty=document.createElement('p');
      empty.textContent=query?'No matching locations. Try a shorter name.':filter==='Nearby'?'No moons or stations indexed here. Browse POIs or orbital markers.':'No named POIs indexed here.';
      list.append(empty);
    }
    // Include the currently selected result even if it lies past the first page.
    limit=0;more(Math.max(65,rows.indexOf(pick)+1));
    list.querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest'});
  }
  function more(count=65){
    const end=Math.min(limit+count,rows.length);
    for(;limit<end;limit++){
      const n=rows[limit],item=button('',()=>visit(n));
      item.className='mapItem';item.dataset.kind=n.type;
      const art=document.createElement('i'),info=document.createElement('span'),name=document.createElement('strong'),sub=document.createElement('small');
      if(n.asset){
        const img=document.createElement('img');
        img.alt='';art.append(img);
        if(imageObserver){img.dataset.thumb=n.asset.file;imageObserver.observe(img)}
        else img.src=n.asset.thumb;
      }else if(n.symbol){
        const ns='http://www.w3.org/2000/svg',icon=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
        icon.setAttribute('viewBox','0 0 24 24');icon.setAttribute('aria-hidden','true');
        path.setAttribute('d',n.symbol.path);icon.append(path);art.append(icon);
        item.dataset.category=n.symbol.name;
      }
      name.textContent=n.name;
      sub.textContent=n.type==='point'?(n.children[0]?.name||n.parent.name+' · Reference only'):
        (n.asset?.status||n.kind)+' · '+n.context+(n.context!==n.system&&search.value?' / '+n.system:'')+(n.coords?' · Mapped':'');
      if(state.mining?.worlds.has(n)||state.mining?.parents.has(n)){
        item.classList.add('oreArea');
        sub.textContent+=state.mining.worlds.has(n)?' · Mining':' · See moons';
      }
      info.append(name,sub);item.append(art,info);
      if(n===state.pick)item.setAttribute('aria-current','true');
      list.append(item);
    }
    if(end<rows.length){
      const next=button('Show more',()=>{next.remove();more();});
      next.className='mapMore';list.append(next);
    }
  }
  function sync(){
    decision=lastDecision;
    const s=recent,d=s?.status==='online'&&s.game===3?decision:null;
    const at=d?.at,jumping=['align','quantum'].includes(d?.mode);
    const location=state.here,destination=state.jump;
    state.here=at&&(directory.resolve(at.model,at.site,at.place)||directory.systems.get(at.system));
    state.jump=jumping?directory.resolve(d.model,d.site,s.qt?.dest):null;
    visible('mapFollow',!!(state.here||state.jump));
    if(!state.here&&!state.jump&&following)follow(false);
    if(following&&(location!==state.here||destination!==state.jump))follow(true);
    $('mapHere').disabled=!state.here;
    $('mapJump').disabled=!state.jump;
    write('mapSource',!d?'Location':playback?'Recorded location':fixture?'Simulated location':'Reported location');
    write('mapLocation',placeName(at?.place)||state.here?.name||(s?.status==='online'?'Unavailable':'No signal'));
    visible('mapJump',jumping);
    if(jumping){
      const q=s.qt,meters=q?.meters;
      const stats=[valid(q?.eta)?eta(q.eta):'',valid(meters)?meters>=1000?measure(meters/1000,'km'):measure(meters,'m'):''].filter(Boolean);
      write('mapTravel',d.mode==='align'?'Aligning':stats.join(' · ')||'Quantum travel');
      write('mapTarget',d.target||'Unnamed target');
    }
    if(location!==state.here||destination!==state.jump)scene.refresh();
  }
  function open(){
    if(document.body.classList.contains('streamer'))return;
    if(dialog.open)return;
    directory??=mapDirectory(catalog,index);
    state.miningAreas??=miningIndex(directory);
    scene??=createMapScene(state,visit);
    dialog.showModal();
    if(planRequest){
      planner??=mapPlanner(planRequest,directory,state,route,visit,()=>follow(false));
      planner.open();
    }
    scene.start();
    sync();
    if(!state.system)visit(directory.systems.get(state.here?.system||wanted?.system||'Stanton'));
    else {scene.show();scene.center();render();}
  }
  if(trigger)trigger.onclick=open;
  $('mineOpen').onclick=()=>{
    const show=miningLayer(directory,state,visit,render);
    $('mineOpen').onclick=show;
    show();
  };
  if(journal)$('mapJournal').onclick=()=>journal(directory,state.pick,visit);
  $('mapBack').onclick=up;
  $('mapMineables').onclick=()=>{
    state.showMineables=!state.showMineables;
    updateLayer();scene.refresh();
  };
  $('mapPois').onclick=()=>{
    state.showPois=!state.showPois;
    updateLayer();scene.refresh();
  };
  $('mapHere').onclick=()=>visit(state.here);
  $('mapJump').onclick=()=>visit(state.jump);
  $('mapFollow').onclick=()=>follow(!following);
  $('mapWaypoint').onclick=()=>visit(state.plan);
  $('mapClear').onclick=()=>{if(planner)return planner.advance();state.plan=null;route();};
  $('mapPin').onclick=()=>{if(planner)return planner.pin();state.plan=state.plan===state.pick?null:state.pick;route();};
  for(const b of $('mapSystems').children)b.onclick=()=>visit(directory.systems.get(b.textContent));
  search.oninput=()=>{if(following)follow(false);results();};
  search.onkeydown=e=>{
    if(e.key==='Enter'&&rows.length){e.preventDefault();visit(rows[0]);}
    if(e.key==='Escape'&&search.value){e.preventDefault();search.value='';results();}
  };
  dialog.addEventListener('keydown',e=>{
    if($('planDialog').open||$('mineDialog').open||e.target===search||e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.key.toLowerCase()==='m'&&!e.repeat){e.stopPropagation();dialog.close();}
    else if(e.key==='/'){e.preventDefault();search.focus();}
    else if(e.key==='Backspace'){e.preventDefault();up();}
    else scene.key(e);
  });
  dialog.addEventListener('close',()=>{
    if(dialog.open)return;
    follow(false);
    planner?.close();
    if($('mineDialog').open)$('mineDialog').close();
    imageObserver?.disconnect();
    if(imageObserver){thumbnails=null;list.replaceChildren()}
    scene.stop();onClose?.();
  });
  return {open,get active(){return dialog.open;},frame(now){
    if(decision!==lastDecision)sync();
    scene.draw(now);
  }};
}
