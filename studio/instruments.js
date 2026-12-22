// Display keys stay stable across frames, recordings and launcher restarts.
const readingGroups={
  Flight:{
    speed:'Speed',g:'G load',peak:'Peak G',boost:'Boost reserve',boostState:'Boost state',
    cruise:'Cruise control',limiter:'Speed limiter',safe:'G-Safe',coupled:'Flight mode',
    h2:'Hydrogen',burn:'Est. H₂ burn',endurance:'Est. H₂ time',qfuel:'Quantum fuel',
    gear:'Gear',vtol:'VTOL',heading:'Heading',radar:'Radar height',vsi:'Vert. speed',
    closure:'Est. closure',density:'Air density'
  },
  Combat:{
    weakest:'Weakest face',shield:'Shields',gain:'Est. recharge',full:'Est. to full',
    hull:'Ship health',ready:'Guns ready',decoys:'Decoys',noise:'Noise',
    shieldDelta:'Shield Δ 2s',healthDelta:'Health Δ 2s'
  },
  Vehicle:{
    road:'Speed km/h',doors:'Doors',locks:'Locks',lights:'Exterior lights',activity:'Seat mode',work:'Mode time'
  },
  Mission:{
    title:'Contract',objective:'Objective',progress:'Objectives',deadline:'Deadline in',
    after:'Est. after jump',eta:'Jump ETA',distance:'Jump range'
  },
  Vitals:{
    health:'Health',oxygen:'Blood O₂',pulse:'Heart rate',core:'Core temp',food:'Hunger level',
    water:'Hydration',radiation:'Radiation',air:'Atmosphere',temp:'Outside',gravity:'Gravity',pressure:'Pressure'
  },
  Performance:{
    fps:'Client FPS',server:'Server FPS',ping:'Ping',loss:'Packet loss',
    gpu:'GPU time',vram:'VRAM usage',used:'VRAM used',budget:'VRAM budget'
  }
};
const instrumentLabels=Object.assign({},...Object.values(readingGroups));
const readingNotes={
  Flight:'Fuel estimates need at least 6 seconds of flight and use the last 30 seconds. Closure measures how fast radar height is falling. A negative reading means clearance is increasing.',
  Combat:'Recharge and time to full use the recent change in overall shield level. Low reserve warnings start at 5 decoys or 2 noise charges.',
  Vehicle:'Door and lock states cover the vehicle as a whole. Mode time counts observed time in the current mining or salvage mode, including idle time.',
  Mission:'After jump is the time left on the tracked contract when this jump ends. Further jumps, landing and delivery still take time.',
  Vitals:'Oxygen measures blood saturation. Hunger and hydration fall over time and rise with food and drink. Radiation uses the raw exposure rate reported by the SDK, which specifies no unit.',
  Performance:'VRAM usage compares dedicated memory in use with the driver’s budget. Server and GPU readings depend on what the game reports.'
};
function counterTone(id,value){
  return !Number.isFinite(value)?'':value===0?'danger':value<=(id==='decoys'?5:2)?'warn':'';
}
function instrumentData(sample,decision){
  const active=sample?.status==='online',s=active?sample:{};
  const pilot=active&&decision?.mode!=='standby';
  const f=pilot&&s.flight||{},sys=pilot&&s.systems||{},q=pilot&&s.qt||{};
  const w=sys.weapons||{},m=s.mission,v=s.vitals||{},env=s.surroundings||{},p=s.performance||{};
  const r=decision?.rates||{},weak=weakestShield(sys.faces),{left,after}=missionTimes(s);
  const dash='—',fmt=(n,unit='',places=0)=>valid(n)?n.toFixed(places)+unit:dash;
  const flag=n=>n==null?dash:n?'On':'Off';
  const time=n=>!valid(n)?dash:n<0?'−'+eta(-n):eta(n);
  const ratio=valid(p.used)&&p.budget>0?p.used/p.budget:null;
  const traveling=q.state===4,overridden=f.safe&&f.boosting&&f.safeOverride;
  const estimate=r.endurance;
  const values={
    ...vehicleReadings(s,decision,pilot),
    speed:fmt(f.speed,' m/s',decision?.final?1:0),g:fmt(f.g,' G',1),peak:fmt(f.peak,' G',1),boost:percent(f.boost),
    boostState:f.critical?'Locked':f.boosting?'Engaged':f.critical===false?'Ready':dash,
    cruise:flag(f.cruise),limiter:flag(f.limiter),safe:overridden?'Bypassed':flag(f.safe),
    coupled:f.coupled==null?dash:f.coupled?'Coupled':'Decoupled',h2:percent(f.h2),qfuel:percent(f.qfuel),
    burn:valid(r.burn)?fmt(r.burn*6000,'%/min',2):dash,
    endurance:!valid(estimate)?dash:estimate<60?'<1 min':estimate<3600?Math.floor(estimate/60)+' min':
      Math.floor(estimate/3600)+'h '+Math.floor(estimate%3600/60)+'m',
    gear:gearName(f.gear),vtol:vtolName(f.vtol),heading:valid(f.heading)?String(Math.round(f.heading)%360).padStart(3,'0')+'°':dash,
    radar:fmt(radarOf(f),' m',1),vsi:fmt(f.vsi,' m/s',1),closure:fmt(r.closure,' m/s',1),density:fmt(f.density,' kg/m³',2),
    hull:percent(sys.health),shield:percent(sys.shield),weakest:weak?weak.name+' '+percent(weak.level):dash,
    gain:valid(r.gain)?fmt(100*r.gain,' pt/s',1):dash,full:sys.shield===1?'Full':time(r.full),
    ready:valid(w.ready)&&valid(w.total)?w.ready+' / '+w.total:dash,decoys:fmt(w.decoys),noise:fmt(w.noise),
    title:m?.title||dash,objective:m?.objective||dash,progress:valid(m?.done)&&m.total>0?m.done+' / '+m.total:dash,
    deadline:left!==null&&left<=0?'Expired':time(left),after:time(after),
    eta:traveling?time(q.eta):dash,distance:traveling&&q.meters>=1000?fmt(q.meters/1000,' km'):traveling?fmt(q.meters,' m'):dash,
    health:percent(v.health),oxygen:percent(v.oxygen),pulse:fmt(v.pulse,' bpm'),core:fmt(v.core,' °C',1),
    food:percent(v.food),water:percent(v.water),radiation:valid(v.radiation)?String(+v.radiation.toPrecision(4)):dash,
    air:env.air==null?dash:env.air?'Breathable':'Unbreathable',temp:fmt(env.temp,' °C',1),
    gravity:fmt(env.gravity,' g',2),pressure:fmt(env.pressure,' atm',2),
    fps:fmt(p.fps),server:fmt(p.server,'',1),ping:fmt(p.ping,' ms'),loss:fmt(p.loss,'%',2),
    gpu:fmt(p.gpu,' ms',1),vram:valid(ratio)?fmt(100*ratio,'%'):dash,used:fmt(p.used,' MiB'),budget:fmt(p.budget,' MiB')
  };
  const tone={
    boostState:f.critical?'danger':f.boosting?'good':'',boost:f.critical?'danger':'',
    decoys:counterTone('decoys',w.decoys),noise:counterTone('noise',w.noise),
    weakest:weak?.level<.2?'danger':weak?.level<.5?'warn':'',gain:r.gain>0?'good':'',
    after:after!==null&&after<=0?'danger':'',deadline:left!==null&&left<=0?'danger':'',
    air:env.air===false?'warn':'',safe:overridden?'warn':''
  };
  const fractions={h2:f.h2,qfuel:f.qfuel,boost:f.boost,weakest:weak?.level,shield:sys.shield,hull:sys.health,
    oxygen:v.oxygen,food:v.food,water:v.water,health:v.health,vram:ratio,progress:m?.total?m.done/m.total:null,
    after:left>0&&valid(after)?after/left:null,ready:w.total?w.ready/w.total:null,endurance:f.h2};
  const alerts=[];
  if(f.critical)alerts.push('Boost locked');
  for(const id of ['decoys','noise'])if(tone[id])alerts.push(instrumentLabels[id]+(w[id]?' low · '+w[id]:' empty'));
  const guns=w.mounts||[];
  guns.forEach((gun,i)=>{
    const id='gun'+i;
    values[id]=gun.ready?'Ready':gun.powered===false?'Off':gun.ready===false?'Standby':dash;
    tone[id]=gun.ready?'good':gun.powered?'warn':'';
  });
  return {values,tone,fractions,guns,alerts,mission:m,debug:s.performance,active,ground:[2,3].includes(s.vehicleType)};
}

function autoReadings(phase,data){
  const {values:v,mission}=data;
  const basics=['speed','h2','qfuel','gear','boost','g','shield','hull','heading'];
  const combat=['ready','decoys','noise','boostState','h2','speed','weakest','gain','full'];
  const missionClock=['deadline','progress'];
  const work=['work',data.ground?'road':'speed','h2','radar','qfuel','lights','locks','g','oxygen','pulse','health'];
  const byPhase={
    surface:['air','oxygen','pulse','core','health',Number(v.radiation)>0?'radiation':'pressure','food','water','temp','gravity'],
    parked:['h2','qfuel','gear','boost','safe','cruise','speed'],
    takeoff:['speed','gear','boost','g','peak','h2'],
    cruise:['speed','g','boost','h2','endurance','qfuel','gear'],
    combat,systems:['weakest','gain','full','boostState','h2','speed','ready','decoys','noise'],
    drive:['road','heading','g','boost','h2','lights','locks','oxygen','pulse','health'],
    gravlev:['road','radar','heading','boost','h2','g','lights','oxygen','pulse','health'],
    mining:work,salvage:work,
    final:['speed','heading','boost','h2','qfuel','g','closure'],
    align:[...missionClock,'qfuel','h2','speed','gear'],
    // Arrival margin and deadline already have dedicated space above the strip.
    // Promote an overdue projection even if the pilot has no mission pins.
    quantum:[...(data.tone.after?['after']:[]),'qfuel','h2','speed','shield','hull','boost',...missionClock,'distance'],
    arrival:[...missionClock,'h2','qfuel','speed','gear'],
    approach:['closure','density','h2','qfuel','g','peak',...missionClock],
    touchdown:['h2','qfuel','peak','density','hull','shield',...missionClock],
    standby:['fps','server','ping','loss','gpu','vram',...missionClock]
  };
  const preferred=byPhase[phase]||basics;
  // Prefer readings a vessel actually has. Keep calculated slots in place
  // through their warm-up so the strip doesn't jump around during a maneuver.
  const warming=id=>id==='endurance'&&v.h2!=='—'||['gain','full'].includes(id)&&v.shield!=='—'||
    id==='closure'&&v.radar!=='—';
  const fallback=['surface','standby'].includes(phase)?[]:basics;
  const candidates=[...preferred,...fallback,...(mission?missionClock:[])];
  return [...candidates.filter(id=>v[id]!=='—'||warming(id)),...preferred];
}

function createInstruments(){
  const panel=$('metricPanel'),limit=6,storeName='starlemetry.instruments.v1';
  let shared=[],phase='',group='Flight',deckKey='',weaponsKey='',saves=Promise.resolve();
  const profiles=new Map(),scope=$('layoutScope'),action=$('layoutAction');
  const names=new Map(),seenNames=new Set(),duplicates=new Set();
  for(const {name} of fleet){
    if(seenNames.has(name))duplicates.add(name);
    seenNames.add(name);
  }
  for(const {id,name} of fleet)names.set(id,duplicates.has(name)?name+' ('+id+')':name);
  const sortedFleet=[...fleet].sort((a,b)=>a.name.localeCompare(b.name));
  const classKey=id=>typeof id==='string'&&/^[a-z0-9][a-z0-9_-]{0,95}$/i.test(id);
  const shipName=id=>names.get(id)||id;
  const pinsFor=id=>profiles.get(id)??shared;
  const failed=new Set();
  let current='',editing='',identity='',ready=false,pending=0;
  let data=instrumentData();
  const gun=id=>/^gun\d{1,3}$/.test(id);
  const name=id=>gun(id)?'Weapon '+(Number(id.slice(3))+1):instrumentLabels[id];
  const category=id=>Object.keys(readingGroups).find(g=>Object.hasOwn(readingGroups[g],id))||'Combat';
  const pinIcon='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M8 3h8l-1 7 4 4v1H5v-1l4-4-1-7m4 12v6"/></svg>';
  const glyphs={
    Vehicle:'M12 28l3-9h18l3 9v4H12z M17 32v3m14-3v3M16 26h3m10 0h3',
    Flight:'M14 32l10-16 10 16-10-4zM24 28v5',
    Combat:'M24 14q4 3 9 3v7q0 6-9 11-9-5-9-11v-7q5 0 9-3zm0 4v13',
    Mission:'M16 19a10 10 0 1 1-1 9M24 18v6l5 3M14 24h2',
    Vitals:'M14 25h5l3-9 4 16 3-9h5',
    Performance:'M14 30a11 11 0 1 1 20 0M24 26l6-6M19 30h10'
  };
  function node(type,cls,text){
    const el=document.createElement(type);
    if(cls)el.className=cls;
    if(text!=null)el.textContent=text;
    return el;
  }
  const fields=[],buttons=new Map();
  for(let i=0;i<limit;i++){
    const wrap=node('div','readingSlot'),cell=node('button'),label=node('span','label'),value=node('b');
    // Stable hooks used by the deck's accessibility and fixture checks.
    value.id=['h2','qf','val3','val4','val5','val6'][i];label.id='key'+(i+1);
    cell.setAttribute('aria-haspopup','dialog');
    cell.onclick=()=>open(category(wrap.dataset.metric));
    cell.append(label,value);cell.insertAdjacentHTML('beforeend',pinIcon);
    wrap.append(cell);$('statusBar').append(wrap);
    fields.push({wrap,cell,label,value});
  }
  // Do not use the model/scan ID. Distinct variants can share the same art.
  // Uncatalogued SDK classes are still usable. Never save a custom ship name.
  function follow(s,d){
    const pilot=s&&d.mode!=='standby';
    const signature=pilot?JSON.stringify([s.shipClass,s.ship]):'';
    if(signature===identity)return;
    identity=signature;
    const row=pilot&&shipIndex.resolve(s);
    const next=row?.id||(pilot&&classKey(s.shipClass)?s.shipClass:'');
    if(next===current)return;
    current=next;
    // Keep an open editor on its original layout when a replay or pilot changes.
    refresh(true);
  }
  function choices(){
    scope.replaceChildren(new Option('Shared layout',''));
    const seen=new Set();
    function addGroup(label,ids){
      const group=node('optgroup');group.label=label;
      for(const id of ids){
        if(!id||seen.has(id))continue;
        seen.add(id);
        const title=shipName(id);
        group.append(new Option(title+(id===current?' · Current':''),id));
      }
      if(group.childElementCount)scope.append(group);
    }
    addGroup('Flying now',[current]);
    addGroup('Saved layouts',[...profiles.keys()].sort((a,b)=>shipName(a).localeCompare(shipName(b))));
    addGroup('All ships',[...sortedFleet.map(row=>row.id),editing]);
    scope.value=editing;
  }
  function showScope(){
    const saved=profiles.has(editing),target=editing||current;
    scope.disabled=!ready;
    action.hidden=!ready||!target||(!editing&&profiles.has(current));
    action.dataset.confirm='false';
    action.textContent=saved?'Use shared layout':editing?'Save layout':'Save for this ship';
    action.title=saved?'Remove the saved layout for '+shipName(target):'Copy the shared layout to '+shipName(target);
    const hint=!editing
      ? (current?(profiles.has(current)?shipName(current)+' has its own layout.':'Flying '+shipName(current)+'.'):'Choose a ship above to set up its instruments.')+' Shared edits apply to ships without a saved layout.'
      : (saved?'Changes save automatically for this ship.':'Pin a reading or save a copy of the shared layout.')+
        (current&&editing!==current?' Readings are from '+shipName(current)+'.':editing===current?' This ship is active.':' This layout loads when you fly this ship.');
    write('layoutHint',hint);
  }
  function refresh(rebuild=false){
    deckKey='';
    const active=pinsFor(current);
    write('pinSummary',(profiles.has(current)?shipName(current):'Shared')+' · '+(active.length?active.map(name).join(' · '):'Automatic layout'));
    if(rebuild&&panel.open)choices();
    showScope();buildOrder();
    for(const [id,button] of buttons)chosen(button,id);
  }
  function buildOrder(){
    const pins=pinsFor(editing);
    const list=$('pinOrder');
    list.replaceChildren();
    pins.forEach(id=>{
      const remove=node('button','pinChip');
      remove.append(node('span','',name(id)));
      remove.insertAdjacentHTML('beforeend',closeIcon);
      remove.setAttribute('aria-label','Unpin '+name(id));remove.onclick=()=>toggle(id);
      list.append(remove);
    });
    for(let i=pins.length;i<limit;i++)list.append(node('span','autoChip','Auto'));
    write('pinCount',pins.length+' / '+limit);
    $('resetPins').disabled=!ready||!pins.length;
    write('pinHelp',pins.length===limit?'All positions are pinned. Unpin a reading to restore an automatic slot.':
      'Select readings in display order. The other slots follow your flight phase.');
  }
  function chosen(row,id){
    const pins=pinsFor(editing);
    const on=pins.includes(id);
    row.setAttribute('aria-pressed',String(on));
    row.disabled=!ready||(!on&&pins.length===limit);
  }
  function toggle(id){
    const pins=pinsFor(editing);
    const existing=pins.includes(id);
    if(!existing&&pins.length>=limit)return;
    apply(existing?pins.filter(p=>p!==id):[...pins,id]);
  }
  function apply(list){
    if(!ready)return;
    const id=editing,wasSaved=profiles.has(id);
    if(!id)shared=list;
    else if(list===null){profiles.delete(id);editing='';}
    else profiles.set(id,list);
    refresh(wasSaved!==profiles.has(id));paint();
    pending++;
    clearTimeout(savedTimer);
    $('layoutStatus').dataset.tone='';
    write('layoutStatus','Saving…');
    // Capture scope and value before queueing. A subsequent edit can refer
    // to another ship and must never suppress the previous write.
    saves=saves.then(async()=>{
      try{
        if(key){
          const url='/api/instruments'+(id?'?ship='+encodeURIComponent(id):'');
          const saved=await fetch(url,{method:list===null?'DELETE':'POST',headers:{'X-Starlemetry':key,'Content-Type':'application/json'},
            body:list===null?undefined:JSON.stringify(list),signal:AbortSignal.timeout(5000)});
          if(!saved.ok)throw Error();
          failed.delete(id);
        }else{
          localStorage.setItem(storeName,JSON.stringify({version:2,shared,ships:Object.fromEntries(profiles)}));
          failed.clear();
        }
      }catch{failed.add(id);}
      if(--pending===0){
        $('layoutStatus').dataset.error=String(!!failed.size);
        write('layoutStatus',failed.size?'Unsaved changes · '+[...failed].map(id=>id?shipName(id):'Shared').join(', '):
          key?'Layout saved on this PC':'Layout saved in this browser');
        layoutFeedback();
      }
    });
  }
  async function restore(){
    write('layoutStatus','Loading layouts…');
    try{
      const raw=key?await (await apiRead('instruments',AbortSignal.timeout(5000))).json():JSON.parse(localStorage.getItem(storeName)||'[]');
      const store=Array.isArray(raw)?{version:2,shared:raw,ships:{}}:raw;
      if(store?.version!==2||!Array.isArray(store.shared)||!store.ships||typeof store.ships!=='object'||Array.isArray(store.ships))throw Error();
      const validKey=id=>typeof id==='string'&&(Object.hasOwn(instrumentLabels,id)||gun(id));
      const clean=list=>[...new Set(list.filter(validKey))].slice(0,limit);
      const rows=Object.entries(store.ships);
      if(rows.some(([id,list])=>!classKey(id)||!Array.isArray(list)))throw Error();
      shared=clean(store.shared);
      for(const [id,list] of rows)profiles.set(id,clean(list));
      ready=true;
      // A Fleet selection made during startup takes priority over the active ship.
      if(panel.open&&!editing&&profiles.has(current))editing=current;
      refresh(true);paint();
      write('layoutStatus',key?'Saved on this PC':'Saved in this browser');
    }catch{
      $('layoutStatus').dataset.error='true';
      write('layoutStatus','Could not load layouts. Reload to retry. Editing is disabled to protect your settings.');
    }
  }
  function metricTile(id,label,parent,detail){
    const row=node('button','metricChoice'),title=node('span','choiceLabel',label);
    if(id==='objective'||id==='title')row.classList.add('longField');
    if(detail)title.append(node('small','',detail));
    const value=node('b');value.id='reading-'+id;
    row.dataset.key=id;row.setAttribute('aria-label',gun(id)?name(id)+' · '+label:label);
    row.setAttribute('aria-describedby',value.id);
    row.append(title,value);row.insertAdjacentHTML('beforeend',pinIcon);
    chosen(row,id);row.onclick=()=>toggle(id);
    buttons.set(id,row);parent.append(row);
  }
  function mountRows(){
    const list=data.guns;
    const signature=JSON.stringify(list.map(g=>[g.name,g.selected]));
    if(signature===weaponsKey)return;
    weaponsKey=signature;
    const grid=$('mountGrid');grid.replaceChildren();
    for(const id of buttons.keys())if(gun(id))buttons.delete(id);
    write('mountInfo',list.length?'Pins follow the weapon’s position in the SDK list when you change ships or presets.':'No individual weapons reported.');
    list.forEach((w,i)=>metricTile('gun'+i,w.name||'Weapon '+(i+1),grid,
      'Slot '+(i+1)+(w.selected?' · Active preset':' · Outside preset')));
  }
  function details(){
    if(group==='Combat')mountRows();
    for(const [id,row] of buttons){
      const val=data.values[id]||'—';
      write('reading-'+id,val);
      const tone=data.tone[id]||(val==='—'?'muted':'');
      if(row.dataset.tone!==tone)row.dataset.tone=tone;
    }
    const note=group==='Performance'&&!data.debug?(playback?'Performance readings were not recorded for this part of the flight.':debugHint):
      group==='Mission'&&data.active&&!data.mission?'No contract details reported. Track a contract in the game to see it here.':readingNotes[group];
    write('readingHint',note);
    write('readingSource',playback?'Flight replay':fixture?'Simulator':data.active?'Live telemetry':'Layout editor');
  }
  function showGroup(g){
    group=g;weaponsKey='';buttons.clear();
    for(const b of $('readingGroups').children)b.setAttribute('aria-pressed',String(b.textContent===g));
    $('readingGrid').dataset.group=g;
    $('readingGrid').replaceChildren();
    for(const [id,label] of Object.entries(readingGroups[g]))metricTile(id,label,$('readingGrid'));
    visible('mountPanel',g==='Combat');
    details();$('readingScroll').scrollTop=0;
  }
  let savedTimer;
  function layoutFeedback(){
    const status=$('layoutStatus');
    clearTimeout(savedTimer);
    status.dataset.tone=failed.size?'':'accepted';
    if(!failed.size)savedTimer=setTimeout(()=>{
      status.dataset.tone='';
      if(!pending&&!failed.size)write('layoutStatus',key?'Saved on this PC':'Saved in this browser');
    },3600);
  }
  function open(g,shipId){
    if(!g)g=({surface:'Vitals',align:'Mission',quantum:'Mission',systems:'Combat',combat:'Combat',
      mining:'Vehicle',salvage:'Vehicle',drive:'Vehicle',gravlev:'Vehicle',standby:'Performance'})[phase]||'Flight';
    editing=shipId??(profiles.has(current)?current:'');
    panel.showModal();refresh(true);showGroup(g);
  }
  function paint(){
    const pins=pinsFor(current);
    const {values,tone,fractions,alerts,mission}=data;
    const show=data.active&&(phase!=='standby'||pins.length||data.debug||mission);
    const layout=show?[...new Set([...pins,...autoReadings(body.classList.contains('finalApproach')?'final':phase,data)])].slice(0,limit):[];
    visible('statusBar',!!show);
    const brief=mission?.objective||mission?.title;
    visible('missionLine',!!brief||values.deadline!=='—');
    visible('resourceAlert',alerts.length>0);
    body.classList.toggle('hasReadings',!!show);
    write('missionBrief',brief||'Contract');
    const deadlineShown=layout.includes('deadline');
    write('missionTime',values.deadline==='—'||deadlineShown?'':values.deadline==='Expired'?'Expired':'Due in '+values.deadline);
    if($('missionTime').dataset.tone!==tone.deadline)$('missionTime').dataset.tone=tone.deadline;
    const missionHint=mission?[mission.title,mission.objective].filter(Boolean).join(' · '):'';
    if($('missionLine').title!==missionHint)$('missionLine').title=missionHint;
    write('resourceAlert',alerts.join('  /  '));
    const warning=[tone.decoys,tone.noise,tone.boost].includes('danger')?'danger':'warn';
    if($('resourceAlert').dataset.tone!==warning)$('resourceAlert').dataset.tone=warning;
    if(show){
      const debugMissing=!data.debug&&!playback&&!fixture;
      const signature=layout.join('/')+'|'+debugMissing+'|'+(phase==='touchdown');
      if(signature!==deckKey){
        if(deckKey)hideFlightHelp();
        deckKey=signature;
        layout.forEach((id,i)=>{
          const {wrap,label,cell}=fields[i];
          if(wrap.dataset.metric!==id){
            wrap.dataset.metric=id;
            if(flightFx.moving&&!body.classList.contains('motionPaused'))
              cell.animate([{opacity:.66,transform:'translateY(3px)'},{opacity:1,transform:'none'}],
                {duration:body.dataset.motion==='cinematic'?340:220,easing:'ease-out'});
          }
          wrap.classList.toggle('pinned',i<pins.length);
          label.textContent=name(id);
          const help=debugMissing&&Object.hasOwn(readingGroups.Performance,id)?debugHint:
            phase==='touchdown'&&touchdownHelp[id];
          if(help){
            cell.removeAttribute('title');
            cell.dataset.help=help;
          }else{
            delete cell.dataset.help;
            cell.title=(i<pins.length?'Pinned · ':'')+name(id)+' · '+(profiles.has(current)?shipName(current):'Shared layout')+' · Customize instruments';
          }
        });
        $('instrumentGlyph').setAttribute('d',glyphs[category(layout[0])]);
      }
      layout.forEach((id,i)=>{
        const {wrap,value}=fields[i],val=values[id]||'—';
        if(value.textContent!==val){
          value.textContent=val;
          wrap.dataset.length=val.length>10?'long':val.length>7?'medium':'short';
        }
        const level=tone[id]||(val==='—'?'muted':'');
        if(wrap.dataset.tone!==level)wrap.dataset.tone=level;
        if(id==='title'||id==='objective'||gun(id))value.title=gun(id)?data.guns[Number(id.slice(3))]?.name||val:val;
        else if(value.hasAttribute('title'))value.removeAttribute('title');
      });
      const ratio=fractions[layout[0]],arc=$('instrumentArc');
      const length=valid(ratio)?bounded(ratio,0,1)*100:0;
      const curve=length.toFixed(1)+' 100';
      if(arc.getAttribute('stroke-dasharray')!==curve)arc.setAttribute('stroke-dasharray',curve);
      const dialTone=tone[layout[0]]||'';
      if($('readingsButton').dataset.tone!==dialTone)$('readingsButton').dataset.tone=dialTone;
    }else if(deckKey){
      deckKey='';
      for(const {value} of fields){value.textContent='—';value.removeAttribute('title');}
    }
    if(panel.open)details();
  }
  function update(s,d,next){
    phase=next;
    data=instrumentData(s,d);follow(s,d);paint();
  }
  function reset(){phase='';data=instrumentData();follow(null,null);paint();}
  for(const g of Object.keys(readingGroups)){
    const b=node('button','',g);b.onclick=()=>showGroup(g);$('readingGroups').append(b);
  }
  $('readingsButton').onclick=$('configureMetrics').onclick=()=>open();
  $('missionLine').onclick=()=>open('Mission');
  $('resourceAlert').onclick=()=>open(data.tone.boost?'Flight':'Combat');
  $('weaponDetails').onclick=()=>{open('Combat');$('mountPanel').scrollIntoView({block:'nearest'});};
  $('closeMetrics').onclick=()=>panel.close();
  $('resetPins').onclick=()=>apply([]);
  scope.onchange=()=>{editing=scope.value;refresh();};
  action.onclick=()=>{
    if(profiles.has(editing)){
      if(action.dataset.confirm==='true')apply(null);
      else{
        action.dataset.confirm='true';
        action.textContent='Remove layout?';
        write('layoutHint','Select again to remove the layout for '+shipName(editing)+' and use the shared layout.');
      }
    }else{
      editing=editing||current;
      if(editing)apply([...shared]);
    }
  };
  action.onblur=()=>{if(action.dataset.confirm==='true')showScope();};
  refresh();restore();
  return {reset,open,update};
}
