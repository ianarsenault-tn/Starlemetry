const $=id=>document.getElementById(id);
const body=document.body,canvas=$('space'),index=directory(catalog),director=flightDirector(index);
const key=document.querySelector('meta[name=starlemetry-key]')?.content;
const fixture=document.querySelector('meta[name=starlemetry-mode]')?.content==='simulator';
const bounded=(x,a,b)=>Math.max(a,Math.min(b,x));
const valid=Number.isFinite;
function write(id,text){
  const node=$(id),value=String(text??'—');
  if(node.textContent!==value)node.textContent=value;
}
function writeAttr(node,key,value){
  const text=String(value);
  if(node.getAttribute(key)!==text)node.setAttribute(key,text);
}
const visible=(id,on)=>{if($(id).hidden===!!on)$(id).hidden=!on;};
const percent=v=>valid(v)?Math.round(bounded(v,0,1)*100)+'%':'—';
const numberFormats=[];
function num(v,digits=0){
  if(!valid(v))return '—';
  const format=numberFormats[digits]??=new Intl.NumberFormat('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  return format.format(Number(v.toFixed(digits)));
}
const measure=(v,unit,d=0)=>valid(v)?num(v,d)+' '+unit:'—';
function eta(v){
  if(!valid(v))return '—';
  const t=Math.ceil(v),mins=Math.floor(t/60),pad=n=>String(n).padStart(2,'0');
  return (mins>=60?Math.floor(mins/60)+':':'')+pad(mins%60)+':'+pad(t%60);
}
let online='off',manual=false,recent=null,lastFlight=null,selected=catalog[3],mode='atlas',playback=null;
let engine,model=null,orbit=null,wanted,version=0,activeRequest,dirty=true,dragging=false,previous=0,angle=.1,pitch=0,
    zoom=1,light=.32,shift=.05,clock=0,flytime=null,playing=!matchMedia('(prefers-reduced-motion: reduce)').matches,clouds=true;
const refs={
  Stanton:'RX3lKBA3dq-stanton-system',Pyro:'0ODxJM917N-pyro-system',Nyx:'0jGxP6kpG3-nyx-system',
  'Pyro IV':'RX3AzOBxeM-pyro-iv','Nyx I':'V3GxjndyDa-nyx-I',Delamar:'0GxoZnAGrg-delamar',
  Adir:'0dXpZmg99m-adir-pyro-5c',
  'Port Tressler':'0qaarZkZvq-port-tressler','Port Olisar':'RvlgwMlEpr-port-olisar',
  'Ruin Station':'RX3AzPdnw8-ruin-station',Levski:'0dXQqBMAOp-levski'
};
catalog.forEach((e,i)=>{
  e.number=i;
  e.art=e.view||worlds[i]||{};
  e.haze=e.art.haze||(e.color||(e.system==='Pyro'?'eb7749':e.system==='Nyx'?'50a5ab':'69a3cf')).match(/../g).map(x=>parseInt(x,16)/255);
  e.search=[e.name,...e.alias,e.system,e.kind,e.parent,e.status].map(normalize);
});
function fit(){
  if($('starMap').open)return;
  const factor=Math.min(devicePixelRatio||1,quality.scale,Math.sqrt(quality.pixels/(innerWidth*innerHeight)));
  const width=Math.round(innerWidth*factor),height=Math.round(innerHeight*factor);
  if(canvas.width!==width)canvas.width=width;
  if(canvas.height!==height)canvas.height=height;
  dirty=true;
}
function reset(){
  const w=wanted?.art||{};
  const framing=sceneProfile(wanted);
  angle=framing.yaw??w.yaw??.51;pitch=framing.pitch??w.pitch??(wanted?.style ? .49:-.17);
  shift=.05;zoom=1;light=framing.sun??w.sun??(wanted?.style ? .61:.47);$('light').value=100*light;dirty=true;
}
function pause(flag){
  playing=!flag;
  body.classList.toggle('motionPaused',flag);
  $('playmark').setAttribute('d',playing?'M8 5v14M16 5v14':'M7 4l12 8-12 8z');
  const msg=playing?'Pause motion':'Play motion';
  $('pause').setAttribute('aria-label',msg);
  $('pause').title=msg+' (Space)';
  previous=performance.now();dirty=true;
}
function film(on){
  if(on&&(!model||mode!=='atlas'))return;
  flytime=on?0:null;
  visible('film',on);
  body.classList.toggle('fly',on);
  if(on){pause(false);write('filmname',wanted.name+'   /   Flyby');$('exit').focus({preventScroll:true});}
  dirty=true;
}
const offlineReaders=new Map();
window.downlinkModel=(file,encoded)=>offlineReaders.get(file)?.forEach(done=>done(encoded));
async function binary(file,signal){
  if(location.protocol!=='file:'){
    const res=await fetch(file,{signal});
    if(!res.ok)throw Error('Missing model');
    return new Uint8Array(await res.arrayBuffer());
  }
  // file:// browsers block direct fetch of a neighbouring GLB. Load a local gzip envelope.
  const encoded=await new Promise((resolve,reject)=>{
    const script=document.createElement('script');
    // The map and the flight view can request the same offline asset concurrently.
    if(!offlineReaders.has(file))offlineReaders.set(file,new Set());
    const waiting=offlineReaders.get(file);
    const done=value=>{
      script.remove();waiting.delete(done);
      if(!waiting.size)offlineReaders.delete(file);
      signal.removeEventListener('abort',abort);
      if(value)resolve(value);else reject(Error('Missing offline model'));
    };
    const abort=()=>done(null);
    waiting.add(done);
    script.onerror=abort;
    script.src='Offline/'+file.replace('.glb','.js');
    signal.addEventListener('abort',abort,{once:true});
    document.head.append(script);
  });
  const compressed=Uint8Array.fromBase64?Uint8Array.fromBase64(encoded):Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
  const data=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(data).arrayBuffer());
}
function failure(message){
  write('loader',message);visible('loader',true);$('loader').classList.add('failure');
  body.classList.remove('loading');
}
async function loadScene(e){
  if(wanted===e)return;
  // Transfer the already loaded globe between a world and its orbiting stations.
  // Keep at most one globe, including during rapid destination changes.
  const parent=e?.style&&e.name!=='Levski'&&catalog.find(other=>other.name===e.parent&&!other.style);
  const current=orbit||(!wanted?.style&&model?{parent:wanted,model}:null);
  const reuse=current&&(current.parent===e||current.parent===parent)?current.model:null;
  wanted=e;const id=++version;
  body.classList.toggle('orbital',!!e?.style&&!!e.parent);
  activeRequest?.abort();
  if(model&&model!==reuse)engine.dispose(model);
  if(orbit&&orbit.model!==reuse)engine.dispose(orbit.model);
  orbit=parent&&reuse?current:null;
  model=null;dirty=true;reset();
  visible('cloud',!!e?.cloudLayer);$('cloud').disabled=!e?.cloudLayer;
  $('cloud').setAttribute('aria-pressed',String(!!e?.cloudLayer&&clouds));$('fly').disabled=true;
  canvas.setAttribute('aria-label',e?'Interactive 3D model of '+e.name:'Starfield');
  delete canvas.dataset.loaded;
  if(!engine)return;
  $('loader').classList.remove('failure');
  visible('loader',!!e);body.classList.toggle('loading',!!e);
  if(!e)return;
  write('loader','Loading '+e.name+'…');
  try{
    activeRequest=new AbortController();
    const {signal}=activeRequest;
    const next=(!parent&&reuse)||await engine.readModel(await binary(e.file,signal),signal);
    if(id!==version){engine.dispose(next);return;}
    model=next;dirty=true;
    canvas.dataset.loaded=e.file;$('fly').disabled=false;
    visible('loader',false);body.classList.remove('loading');
    if(parent&&!orbit){
      try{
        const globe=await engine.readModel(await binary(parent.file,signal),signal);
        if(id!==version){engine.dispose(globe);return;}
        orbit={model:globe,parent};dirty=true;
      }catch{ /* The station remains usable without the background. */ }
    }
  }catch(err){
    if(id===version)failure('Could not load '+e.name+'. Check '+(location.protocol==='file:'?'the Offline folder.':'the Models folder.'));
  }
}
function camera(){
  const e=wanted,w=e?.art||{},ratio=innerWidth/innerHeight,port=!!e?.style;
  const narrow=(innerWidth<=820||ratio<=1.2)&&innerHeight>560&&mode!=='approach'&&mode!=='landed';
  let cx=.691,cy=.47,radius=Math.min(.342,.238*ratio);
  if(narrow){
    const top=($('signal').getBoundingClientRect().bottom+11)/innerHeight;
    const bottom=($('view').getBoundingClientRect().top-10)/innerHeight;
    radius=Math.max(.055,Math.min(.46*(bottom-top),.36*ratio));
    cx=.5;cy=(bottom+top)*.5;
  }
  let size=zoom,axial=angle,look=pitch,tilt=w.tilt??(e?.style==='hub'?-.57:-.19),sun=light;
  if(flytime!==null){
    const p=bounded(flytime/17,0,1),arc=Math.sin(Math.PI*p)**2;
    size+=(port?2.35-zoom:3.95-zoom)*arc;
    cx+=((port ? .61:narrow ? .77:1.008)-cx)*arc;
    cy+=((port ? .57:narrow ? .83:1.12)-cy)*arc+.2*Math.sin(2*Math.PI*p)*arc;
    axial+=1.08*p*p*(3-2*p);look+=.4*arc;tilt+=.36*arc;sun-=.38*arc;
  }
  if(port)radius*=e.view?(narrow?1.05:1.19):e.style==='hub'?1.2:1.1;
  const profile=sceneProfile(e);
  if(!narrow&&ratio>1.35&&flytime===null){
    radius*=profile.scale??(port?1.075:1.045);
    cx=.71;cy=.455;
    tilt=profile.tilt??tilt;
  }
  let planet;
  if(port&&orbit){
    const p=orbit.parent;
    const k=p.kind.endsWith('giant')?1:p.number<4?p.number:4;
    const round=Math.max(1.55,ratio*1.18);
    planet={model:orbit.model,state:{k,haze:p.haze,angle:(p.art.yaw||.1)+clock*.004,
        pitch:-.16,tilt:-.3,radius:round,cx:1.12,cy:round+(narrow ? .51:.63),
        light:1.24,shift,zoom:2.8,atmosphere:p.atmosphere,clouds:p.cloudLayer&&clouds?1:0,
        time:flightFx.moving?clock:0,terrain:sceneProfile(p).terrain??0,detail:quality.detail}};
  }
  return {k:!model?21:port?20:e.kind.endsWith('giant')?1:e.number<4?e.number:4,
    haze:e?.haze||[.27,.59,.93],angle:axial,pitch:look,tilt,radius:radius*size,cx,cy,light:sun,shift,zoom:size,
    atmosphere:e?.atmosphere,clouds:e?.cloudLayer&&clouds?1:0,nebula:!!e?.view&&!planet,orbit:planet,
    time:flightFx.moving?clock:0,terrain:profile.terrain??0,detail:quality.detail};
}
let frameTime=0;
function loop(now){
  requestAnimationFrame(loop);
  if(document.hidden)return;
  if(playback)tickRecording(now);
  if($('mfd').open)return;
  if(starMap.active){starMap.frame(now);return;}
  recorderTrace.draw(now,playing&&flightFx.moving);
  const landing=body.classList.contains('landing')||body.classList.contains('systems');
  if(!dirty&&(!playing||now-frameTime<1000/(flytime!==null?quality.fly:quality.fps)-1))return;
  const dt=bounded((now-previous)/1000,0,.12);
  previous=frameTime=now;
  if(playing){
    if(flightFx.moving||flytime!==null){
      if(!dragging&&!landing)angle+=dt*(wanted?.style ? .048:.043);
      shift+=dt*.012;
    }
    clock+=dt;
    if(flytime!==null){
      flytime+=dt;
      if(flytime>=17){angle+=1.08;film(false);}
    }
  }
  let view;
  if(dirty||(!landing&&(flightFx.moving||flytime!==null))||body.hasAttribute('data-atmospheric')){
    view=camera();flightFx.cameraMove(view);
    if(engine&&(dirty||!landing))engine.draw(model,view);
  }
  flightFx.draw(view);
  dirty=false;
}
function setTitle(name){
  write('title',name);
  writeAttr($('title'),'class',name.length>20?'longer':name.length>11?'long':'');
}
function layout(next,phase=next){
  const atlas=next==='atlas',qt=next==='align'||next==='quantum';
  const landing=phase==='approach'||phase==='touchdown';
  const operations=next==='operations';
  const systems=operations||['parked','systems','combat'].includes(phase);
  // Only change screen structure on a transition. Pins, alerts and final
  // approach can still change on any sample within the current phase.
  if(next!==mode||body.dataset.phase!==phase){
    hideFlightHelp();film(false);dirty=true;
    mode=body.dataset.mode=next;body.dataset.phase=phase;
    if(phase!=='combat'&&phase!=='parked')detailPhase='';
    visible('combatDetail',phase==='combat'||phase==='parked');
    body.classList.toggle('landing',landing);body.classList.toggle('systems',systems);
    visible('view',!landing&&!systems);visible('instruments',landing);visible('systemsView',systems);
    for(const id of ['atlas','source','hint','browse','quick'])visible(id,atlas);
    for(const id of ['options','ship'])visible(id,!atlas);
    visible('trip',qt);
    visible('deckFacts',['cruise','surface','arrival','takeoff'].includes(phase));
    visible('pause',!landing&&!systems);
    document.querySelector('.controls').hidden=!atlas;
  }
  body.classList.toggle('finalApproach',phase==='approach'&&lastDecision?.final&&$('autoFinal').checked);
  visible('sinkAdvice',body.classList.contains('finalApproach'));
  write('combatDetail',detailPhase===phase?(phase==='parked'?'Preflight':'Damage monitor'):'All systems');
  if($('hangar').open&&(!detailOnly||viewerShip?.extra?!atlas:!systems||shipIndex.resolve(recent)!==viewerShip))$('hangar').close();
  const canPin=!playback&&!atlas&&!qt&&next!=='standby'&&next!=='landed';
  visible('pin',canPin&&recent?.vehicleType===1&&recent?.role===1&&!!recent?.flight&&(!landing||manual));
  write('pin',manual?'Auto view':'Landing instruments');
  visible('panelToggle',canPin&&!landing&&(!systems||systemsPinned)&&!!recent?.systems);
  write('panelToggle',systemsPinned?'Auto view':'Ship systems');
  if(!atlas&&$('library').open)$('library').close();
  if(atlas)instruments.reset();
}
function buttonFor(e,quick){
  const btn=document.createElement('button'),pic=new Image(),box=document.createElement('span');
  btn.className=quick?'world':'entry';
  btn.setAttribute(quick?'aria-pressed':'aria-current',String(selected===e));
  btn.title=e.name+' · '+e.system;
  pic.alt='';pic.src=e.thumb;pic.loading='lazy';
  const name=document.createElement('b'),tag=document.createElement(quick?'span':'small');
  name.textContent=e.name;
  if(quick){
    tag.className='label';
    tag.textContent=e.group==='Worlds'?e.system+' '+e.code:e.system;
    box.append(tag,name);
  }else{
    tag.textContent=e.system+' · '+e.kind;
    if(e.status){
      const status=document.createElement('em');
      status.textContent=' · '+e.status;tag.append(status);
    }
    box.append(name,tag);
  }
  btn.append(pic,box);btn.onclick=()=>{$('library').close();choose(e);};return btn;
}
function browse(){
  const query=normalize($('search').value),region=$('region').value,group=$('group').value;
  const filtered=catalog.filter(e=>(!group||e.group===group)&&(!region||e.system===region)&&e.search.some(v=>v.includes(query)));
  if(query)filtered.sort((a,b)=>Number(b.search.includes(query))-Number(a.search.includes(query)));
  write('result',filtered.length+' of '+catalog.length+' models');
  const container=$('results');container.replaceChildren(...filtered.map(e=>buttonFor(e,false)));
  if(!filtered.length)container.textContent='No matches. Try another name or clear the filters.';
  container.scrollTop=0;
}
function choose(e){
  if(online!=='off'||playback)return;
  flightFx.reset();
  selected=e;manual=systemsPinned=false;lastDecision=null;previousHeight=null;spoken.clear();recent=null;lastFlight=null;director.reset();historyV.length=0;
  layout('atlas');visible('sceneNote',false);visible('combatStrip',false);
  write('system',e.system+' system');
  $('source').href='https://robertsspaceindustries.com/galactapedia/article/'+(refs[e.name]||refs[e.system]);
  write('type',[e.group==='Worlds'?e.system+' '+e.code:e.system,e.kind,e.status].filter(Boolean).join('  ·  '));
  setTitle(e.name);
  const traits={rest:'A ring of service decks surrounds the main docking spine at this Lagrange point.',
    rock:'Berths and lit approach lanes follow the contours of the surrounding rock.',
    gate:'A jump point station with pairs of navigation pylons on either side of its central hub.',
    derelict:'Broken trusses and irregular service arms mark this industrial site.',
    quarry:'An installation in the QV industrial network. Some sites are closed or unmarked.',
    relay:'A communications relay with a central antenna and four banks of solar panels.',
    laser:'An orbital laser platform with a central emitter and a ring of support equipment.',
    outpost:'A collection of mining structures and exposed berths built into an asteroid.',
    defense:'An outlying security installation with radial berths and a reinforced core.',
    service:'A service station in Nyx. Concentric decks connect its docking arms.',
    collector:'One of Wikelo’s trading posts in the Stanton system.'};
  const description=e.name==='Port Tressler'?'Above microTech’s ice fields, Port Tressler connects orbital traffic with New Babbage below.':
    e.status==='Retired'?'Seraphim Station replaced Port Olisar. This model remains in the historical collection.':
    e.art.desc||e.desc||traits[e.style]||(e.style?e.parent?'An orbital destination near '+e.parent+'. Explore its docking arms and rotating profile.':
    'An industrial outpost in the '+e.system+' system. Explore its trusses, lit berths and service decks.':
    'A natural satellite of '+e.parent+' in the '+e.system+' system.');
  write('desc',description);
  write('factA',e.art.city?'City':e.parent?'Primary':'System');write('dataA',e.art.city||e.parent||e.system);
  write('factB',e.moons?.length?'Moons':'Type');write('dataB',e.moons?.join(', ')||e.kind);
  const nearby=catalog.filter(other=>other.system===e.system&&other.group===e.group);
  const from=Math.min(Math.floor(nearby.indexOf(e)/4)*4,Math.max(nearby.length-4,0));
  const shown=nearby.slice(from,from+4);
  if(innerWidth<=1080&&shown[3]===e)shown.shift();
  $('quick').replaceChildren(...shown.map(entry=>buttonFor(entry,true)));
  loadScene(e);dirty=true;
}
const gearName=v=>['—','Up','Deploying','Down','Retracting'][v]||'—';
const vtolName=v=>['—','Off','Deploying','On','Retracting'][v]||'—';
const historyV=[];
function trend(t,v,force=false,show=true){
  while(historyV.length&&historyV[0][0]<t-20000)historyV.shift();
  if(!valid(v)){historyV.length=0;visible('plot',false);write('plotLimit','Unavailable');return;}
  visible('plot',true);
  if(!force&&historyV.length&&t-historyV.at(-1)[0]<100){
    if(!show||body.dataset.phase==='approach')return;
    t=historyV.at(-1)[0];
  }else{
    if(historyV.at(-1)?.[0]===t)historyV.pop();
    historyV.push([t,v]);
  }
  // Preserve the full approach history in flight, but only build a path for
  // the landing display. Manual view changes must show it immediately.
  if(!show)return;
  let peak=0;
  for(const point of historyV)peak=Math.max(peak,Math.abs(point[1]));
  const limit=Math.max(10,Math.ceil(peak/5)*5);
  scaleCeiling=limit;
  const y=65+61*descentLimit/scaleCeiling;
  writeAttr($('limitLine'),'d','M0 '+y+'H400');
  let d='',lastY;
  for(const [stamp,speed] of historyV){
    lastY=65-61*speed/limit;
    d+=(d?'L':'M')+(400-(t-stamp)*.02).toFixed(1)+' '+lastY.toFixed(1);
  }
  writeAttr($('curve'),'d',d);writeAttr($('point'),'cy',lastY);
  writeAttr($('area'),'d',d+'V130H'+(400-(t-historyV[0][0])*.02)+'Z');
  write('plotLimit','± '+limit+' m/s');
}
const statusText={off:'Connect',connecting:'Connecting',waiting:'Waiting',auth:'Check key',online:'Live',
  stale:'Signal lost',error:'Issue',version:'SDK mismatch',closed:'Bridge offline'};
const guidance={
  off:'',online:'Connected to the telemetry stream.',connecting:'Opening the telemetry stream…',
  waiting:'Waiting for the game. Check that telemetry is enabled. Starlemetry will retry automatically.',
  stale:'No fresh frames. Waiting for the game to resume.',
  auth:'The game rejected the telemetry passphrase. Copy it again from game settings.',
  version:'No compatible telemetry service was found. Check the game and SDK versions.',
  error:'The stream stopped. Disconnect and try again.',
  closed:'The local bridge is unavailable. Start Starlemetry.exe and use the new tab.'
};
let connectionTimer;
function connectionNotice(status){
  const node=$('flightNotice');
  clearTimeout(connectionTimer);
  const message={online:fixture?'Simulator connected':'Telemetry connected',off:'Telemetry disconnected',
    stale:'Signal lost · Waiting for the game',closed:'Local bridge offline',error:'Telemetry interrupted'}[status];
  node.hidden=!message||document.hidden||!!playback;
  if(node.hidden)return;
  node.dataset.tone=status==='online'?'accepted':status==='off'?'neutral':'warn';
  node.textContent=message;
  // A reconnect can arrive while the prior notice is fading out.
  for(const animation of node.getAnimations())animation.currentTime=0;
  connectionTimer=setTimeout(()=>{node.hidden=true},3200);
}
function telemetryLabel(){
  write('signalText',playback?playback.meta.source==='game'?'Replay':'Sim replay':fixture?'Simulator':statusText[online]);
  $('signal').dataset.color=playback||fixture?'gold':online==='online'?'cyan':['auth','stale','version','closed','error'].includes(online)?'red':online==='off'?'':'gold';
  $('signal').title=playback?'Viewing a saved flight':fixture?'Simulator connection':guidance[online]||'Connect game telemetry';
  $('signal').setAttribute('aria-label',playback?'Replay diagnostics':'Telemetry connection');
  write('prefsStatus',playback?'Replay diagnostics':statusText[online]);
}
let lastDecision=null,lastSampleTime=0;
function dataFrame(s,now,decision=null,seek=false,seekEffects=false){
  const previousPhase=lastDecision?.phase;
  recent=s;lastSampleTime=now;
  if(playback)mfdDisplay.observe(s);
  const d=decision||director.step(s,now),q=s.qt||{},f=s.flight||{},sys=s.systems||{};
  lastDecision=d;
  const jumping=['align','quantum'].includes(d.mode);
  if(jumping||d.mode==='standby'||d.mode==='landed'||s.ship!==lastFlight||playback)manual=systemsPinned=false;
  if(!s.flight||s.vehicleType!==1||s.role!==1)manual=false;
  if(d.mode==='approach'||!s.systems)systemsPinned=false;
  const next=manual?'approach':d.mode;
  const phase=manual?'approach':systemsPinned?'systems':d.phase==='combat'&&!$('autoCombat').checked?'cruise':d.phase;
  const landing=phase==='approach'||phase==='touchdown';
  if(d.mode==='standby'||jumping||s.ship!==lastFlight||phase==='parked')historyV.length=0;
  if(phase==='touchdown'){
    // The first landed frame often reads zero. Freeze the graph at the
    // same airborne sample as the dial, including seeks into the summary.
    if(previousPhase!=='touchdown'||seek)trend(d.contact.t-d.contact.age,d.contact.vsi,true);
  }else if(d.mode==='flight'||d.mode==='approach')trend(now,f.vsi,seek,landing);
  lastFlight=s.ship;
  layout(next,phase);
  const inShip=s.status==='online'&&s.vehicleType===1&&!!s.systems;
  const showAltitude=phase==='takeoff'||valid(radarOf(f));
  flightPower(sys,inShip&&['cruise','takeoff','arrival'].includes(phase),showAltitude);
  systemsPower(sys,inShip&&['systems','combat','parked'].includes(phase));
  const e=d.model;
  loadScene(e);
  write('system',e?.system?e.system+' system':d.at.system?d.at.system+' system':'Flight deck');
  write('ship',s.ship||(phase==='surface'?d.at.system||'Local environment':'Game telemetry'));
  instruments.update(s,d,phase);
  checkCallouts(phase==='approach',radarOf(f),now,f);
  let note='';
  if(landing){
    landingDisplay(s,d);
  }else if(['systems','parked','combat'].includes(phase)||next==='operations'){
    systemsDisplay(s,d,phase);
  }else if(jumping){
    const aligning=next==='align';
    write('type',aligning?'Quantum alignment':'Quantum travel');
    setTitle(d.target||'Unnamed target');
    write('jumpLabel',aligning?'Calibration':'Arrival in');
    write('eta',aligning?percent(q.calibration):eta(q.eta));
    $('eta').classList.toggle('hour',!aligning&&q.eta>=3600);
    write('subKey',aligning?'Drive spool':'Distance left');
    write('distance',aligning?percent(q.spool):q.meters>=1000?measure(q.meters/1000,'km',q.meters<100000?1:0):measure(q.meters,'m'));
    $('distance').classList.toggle('wide',q.meters>=1e10||q.eta>=3600);
    visible('track',aligning&&valid(q.calibration));
    $('fill').style.width=percent(q.calibration);
    if(!d.target)note='No named destination in this frame.';
    else if(!e)note='Destination reported by the game. No matching model.';
    else if(d.site)note=e.name+'  /  Surface destination';
    else if(![e.name,e.system+' '+e.code].map(normalize).includes(normalize(d.target)))note='Displaying '+e.name;
    else note=(e.parent||e.system)+'  /  '+e.kind+(e.status?' · '+e.status:'');
    const {after}=missionTimes(s);
    visible('arrivalBudget',!aligning&&valid(after));
    if(valid(after)){
      write('arrivalBalance',eta(Math.abs(after)));
      write('arrivalText',after<0?'past deadline at arrival (est.)':'left on contract at arrival (est.)');
      $('arrivalBudget').classList.toggle('late',after<=0);
    }
  }else if(phase==='surface'){
    const env=s.surroundings;
    write('type',env.eva?'EVA':'On foot');
    setTitle(placeName(d.at.place)||'Local environment');
    flightFacts('Outside',measure(env.temp,'°C',1),'Gravity',measure(env.gravity,'g',2));
    note=[d.at.system,e?.kind].filter(Boolean).join('  /  ');
  }else if(d.mode==='standby'){
    write('type',s.status==='online'?'Standby':'Telemetry');
    setTitle(s.status==='online'?d.reason:statusText[s.status]);
    note=s.status==='online'?'The display follows your ship when you take the pilot seat.':
      playback?'Recorded interruption. Flight readings were unavailable.':guidance[s.status];
  }else{
    write('type',d.phase==='combat'?'Free flight':d.reason);
    setTitle(placeName(d.at.place)||'Free flight');
    if(showAltitude){
      flightFacts('Radar altitude',measure(radarOf(f),'m'),'Vertical speed',signedRate(f.vsi)+' m/s');
    }else flightFacts('Shields',percent(sys.shield),'Health',percent(sys.health));
    const issue=alertName(sys.alerts);
    note=issue?.text||(phase==='arrival'?[e?.kind,e?.parent||e?.system].filter(Boolean).join('  /  '):
      [valid(f.heading)?'Heading '+String(Math.round(f.heading)%360).padStart(3,'0')+'°':'',
        f.coupled==null?'':f.coupled?'Coupled':'Decoupled'].filter(Boolean).join('  ·  '));
    if(!s.flight)note='Flight instruments unavailable.';
  }
  $('sceneNote').classList.toggle('warn',!!alertName(sys.alerts)&&phase==='cruise');
  visible('sceneNote',!!note);write('sceneNote',note);
  flightFx.observe(s,d,phase,now,seekEffects);
  return d;
}
$('pin').onclick=()=>{if(!recent)return;systemsPinned=false;manual=!manual;redrawDeck();};
function connectionUI(){
  const offline=!key,connected=online!=='off';
  visible('auth',!offline&&(!connected||['auth','waiting','error','version'].includes(online)));
  visible('leave',!offline&&connected&&online!=='closed');
  visible('terms',!offline);
  $('phrase').hidden=fixture;$('phrase').required=!fixture;
  document.querySelector('label[for=phrase]').hidden=fixture;
  document.querySelector('#auth p').hidden=fixture;
  write('submit',fixture?'Start simulator':'Connect locally');
  write('leave','Disconnect and return to atlas');
  write('instructions',offline?'This file lets you browse the atlas and fleet or replay saved flights. For live data, open Starlemetry.exe in the same folder. It starts a local bridge on this PC and opens a new browser tab.':
    fixture?'Local test server. No real game data or passphrase required.':
    'In Star Citizen, enable Game Telemetry under Comms, FOIP, VR & Head Tracking. Keep local services set to Local Only. Game Telemetry Actions is optional for the action deck. Enable Game Telemetry Debug Info for performance readings.');
  write('message',guidance[online]);
  $('terms').href=offline?'sdk/LICENSE':'/terms';
}
$('signal').onclick=()=>{
  if(playback){openDiagnostics();return;}
  connectionUI();$('connect').showModal();
};
$('connect').onclose=()=>{$('phrase').value='';};
async function post(route,value=''){
  const res=await fetch('/api/'+route,{method:'POST',headers:{'X-Starlemetry':key,'Content-Type':'text/plain'},body:value});
  if(!res.ok)throw Error('Cannot '+route);
}
$('auth').onsubmit=async ev=>{
  ev.preventDefault();
  if(!key)return;
  $('submit').disabled=true;
  try{
    const sent=post('connect',fixture?'':$('phrase').value);
    $('phrase').value='';await sent;$('connect').close();
  }catch{write('message','Unable to connect. Check your local bridge and passphrase.');}
  finally{$('submit').disabled=false;}
};
$('leave').onclick=async()=>{
  try{await post('disconnect');$('connect').close();}
  catch{write('message',guidance.closed);}
};
// The launcher owns every dashboard on this local address. A browser can
// refuse window.close(), so retire the entire app document in that case.
const exitDialog=$('exitDialog'),confirmExit=$('confirmExit'),cancelExit=$('cancelExit');
let exitPending=false,launcherClosed=false,exitMode='exit',exitRequest=0;
function finishExit(){
  if(launcherClosed)return;
  launcherClosed=true;
  window.speechSynthesis?.cancel();
  if(exitPending&&(window.opener||history.length===1))window.close();
  if(window.closed)return;
  const page=`<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Starlemetry closed</title>
    <style>body{margin:0;display:grid;place-items:center;min-height:100dvh;color:#bad1e5;background:radial-gradient(ellipse at top,#0a243c,#030911 70%);font:17px/1.5 'Segoe UI',sans-serif}
    main{padding:32px;text-align:center}strong{color:#40dcff;font:600 14px monospace;letter-spacing:.17em}
    h1{font-size:clamp(26px,5vw,42px);color:#edf7ff;font-weight:500;margin:12px 0}p{margin:6px 0}</style>
    <main><strong>STARLEMETRY</strong><h1>Launcher closed</h1><p>You can close this tab.</p>
    <p>To fly again, open Starlemetry.exe.</p></main></html>`;
  // Unload the renderer, audio, session key and polling loops in every tab.
  location.replace(URL.createObjectURL(new Blob([page],{type:'text/html'})));
}
function exitPrompt(mode,message=''){
  exitMode=mode;
  const saving=mode==='save',failed=mode==='acknowledge';
  write('confirmExit',saving?'Save & exit':failed?'Exit anyway':'Exit Starlemetry');
  const notice=message||(saving?'Recording in progress. Your flight will be saved on this PC before the launcher closes.':
    failed?'Your last recording could not be saved completely. Check Saved flights before exiting.':'');
  write('exitNotice',notice);visible('exitNotice',!!notice);
  cancelExit.disabled=false;
  confirmExit.disabled=false;
}
$('exitLauncher').onclick=async()=>{
  const request=++exitRequest;
  exitPrompt('exit');
  confirmExit.disabled=true;
  exitDialog.showModal();
  try{
    const {recording}=await (await apiRead('diagnostics',AbortSignal.timeout(3500))).json();
    if(request!==exitRequest||!exitDialog.open)return;
    exitPrompt(recording.active?'save':recording.reason==='storage'?'acknowledge':'exit');
  }catch{
    if(request===exitRequest&&exitDialog.open)exitPrompt('exit','Could not check the recorder. The launcher will check again before closing.');
  }
};
cancelExit.onclick=()=>exitDialog.close();
exitDialog.oncancel=event=>{if(exitPending)event.preventDefault();};
confirmExit.onclick=async()=>{
  if(exitPending)return;
  exitPending=true;
  cancelExit.disabled=confirmExit.disabled=true;
  write('confirmExit',exitMode==='save'?'Saving…':'Exiting…');
  try{
    const response=await fetch('/api/exit?confirm='+exitMode,{
      method:'POST',headers:{'X-Starlemetry':key},signal:AbortSignal.timeout(10000)
    });
    if(response.status===204){finishExit();return;}
    if(response.status===409)exitPrompt('save');
    else if(response.status===507)exitPrompt('acknowledge');
    else throw Error('Exit failed');
  }catch{
    if(!launcherClosed)exitPrompt(exitMode,'Could not confirm shutdown. If the launcher is still open, retry or press Ctrl+C in its console.');
  }
  exitPending=false;
  cancelExit.focus();
};
visible('exitLauncher',!!key);

let lastSignal=0;
function receive(s){
  actionDeck.observe(s);
  if(!playback||s.status!=='off')mfdDisplay.observe(s);
  if(s.status==='exited'){finishExit();return;}
  lastSignal=performance.now();
  if(s.status==='off'&&online==='off')return;
  if(s.status==='online'&&online==='online'&&recent?.seq===s.seq)return;
  if(playback&&s.status!=='off')exitRecording();
  if(online!==s.status){
    if(s.status==='connecting'||online==='off')resetFlightLog();
    online=s.status;telemetryLabel();connectionUI();
    connectionNotice(online);
    if(online==='off'){resetFlightLog();choose(selected);refreshMeter();}
    if(online==='auth'&&!$('connect').open)$('connect').showModal();
    if(online==='online'&&$('connect').open&&!$('leave').hidden)$('connect').close();
  }
  if(online!=='off'){
    const d=dataFrame(s,lastSignal);
    observeFlight(s,d,lastSignal);
    recorderTrace.sample(s,lastSignal);
  }
  if(!fixture)performanceNotice(s,lastSignal);
}
async function readStream(){
  // The page accepts the session token only from the loopback bridge's HTML response.
  while(key&&!launcherClosed){
    const controller=new AbortController();
    lastSignal=performance.now();
    const watch=setInterval(()=>{
      if(performance.now()-lastSignal>3100)controller.abort();
    },550);
    try{
      const response=await fetch('/api/stream',{headers:{'X-Starlemetry':key},signal:controller.signal,cache:'no-store'});
      if(!response.ok)throw Error('Bridge unavailable');
      const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer='';
      while(true){
        const {value,done}=await reader.read();if(done)break;
        const lines=(buffer+value).split('\n');
        buffer=lines.pop();
        for(const line of lines)if(line)receive(JSON.parse(line));
      }
    }catch{}finally{clearInterval(watch);controller.abort();}
    if(launcherClosed)return;
    if(online!=='off')receive({status:'closed'});
    await new Promise(resolve=>setTimeout(resolve,2000));
  }
}
function interact(){
  if(flytime!==null)film(false);

  dirty=true;
}
function bind(){
  function toggleMotion(){
    pause(playing);
  }
  $('pause').onclick=toggleMotion;
  $('fly').onclick=()=>film(true);
  $('exit').onclick=()=>film(false);
  $('light').oninput=e=>{light=Number(e.target.value)/100;dirty=true};
  $('cloud').onclick=()=>{clouds=!clouds;$('cloud').setAttribute('aria-pressed',String(clouds));dirty=true};
  $('reset').onclick=()=>{film(false);reset()};
  $('full').onclick=async()=>{
    try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
    catch(e){$('full').title='Full screen unavailable in this window'}
  };
  document.addEventListener('fullscreenchange',()=>$('full').setAttribute('aria-label',document.fullscreenElement?'Exit full screen':'Full screen'));
  const points=new Map();
  const span=()=>{const [a,b]=Array.from(points.values());return b?Math.max(5,Math.hypot(a[0]-b[0],a[1]-b[1])):1};
  canvas.onpointerdown=e=>{
    interact();
    points.set(e.pointerId,[e.clientX,e.clientY]);dragging=true;
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove=e=>{
    if(!points.has(e.pointerId))return;
    const old=points.get(e.pointerId),dist=span();
    points.set(e.pointerId,[e.clientX,e.clientY]);
    if(points.size>1)zoom=bounded(zoom*span()/dist,.62,2.5);
    else{
      const scale=3.2/Math.min(innerWidth,innerHeight)/zoom;
      angle+=(e.clientX-old[0])*scale;
      pitch=bounded(pitch+(e.clientY-old[1])*scale,-1.46,1.46);
    }
    dirty=true;
  };
  canvas.onlostpointercapture=canvas.onpointercancel=canvas.onpointerup=e=>{points.delete(e.pointerId);dragging=!!points.size};
  canvas.addEventListener('wheel',e=>{e.preventDefault();interact();zoom=bounded(zoom*Math.exp(-e.deltaY*.0011),.62,2.5)},{passive:false});
  window.addEventListener('keydown',e=>{
    if(document.querySelector('dialog[open]')||e.altKey||e.metaKey||e.ctrlKey||['INPUT','SELECT'].includes(e.target.tagName))return;
    if(e.key.toLowerCase()==='d'){openDiagnostics();return;}
    if(e.key.toLowerCase()==='l'&&!e.repeat){$('quickFlights').click();return}
    if(e.key.toLowerCase()==='r'&&e.shiftKey){
      if(!e.repeat&&!$('quickRecord').hidden)$('quickRecord').click();
      return;
    }
    if(e.key.toLowerCase()==='i'){instruments.open();return;}
    if(e.key.toLowerCase()==='a'&&!e.repeat){actionDeck.open();return;}
    if(e.key.toLowerCase()==='v'&&!e.repeat){mfdDisplay.open();return;}
    if(e.key.toLowerCase()==='c'&&!e.repeat){mfdDisplay.open('combat');return;}
    if(e.key.toLowerCase()==='m'&&!e.repeat&&flytime===null){starMap.open();return;}
    if(playback&&e.key==='Escape'){exitRecording();return;}
    if(playback&&e.key===' '&&e.target.tagName!=='BUTTON'){e.preventDefault();toggleRecording();return;}
    if(e.key===' '&&e.target.tagName!=='BUTTON'){e.preventDefault();toggleMotion();return}
    if(e.key==='Escape'){film(false);return}
    if(e.key==='f'||e.key==='F'){$('full').click();return}
    if(e.key==='r'||e.key==='R'){$('reset').click();return}
    if(/^[1-4]$/.test(e.key)){choose(catalog[Number(e.key)-1]);return}
    if(!['ArrowLeft','ArrowRight','ArrowDown','ArrowUp','+','=','-'].includes(e.key))return;
    e.preventDefault();interact();
    if(e.key==='ArrowLeft'||e.key==='ArrowRight')angle+=e.key==='ArrowRight'?.1:-.1;
    else if(e.key==='ArrowUp'||e.key==='ArrowDown')pitch=bounded(pitch+(e.key==='ArrowUp'?-.1:.1),-1.46,1.46);
    else zoom=bounded(zoom+(e.key==='-'?-.1:.1),.62,2.5);
  });
  window.addEventListener('resize',fit);
  document.addEventListener('visibilitychange',()=>{previous=performance.now();if(playback)playback.then=previous;dirty=true});
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();failure('Graphics paused. Refresh to reconnect to the GPU.')});
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
}

$('browse').onclick=()=>{
  $('library').showModal();browse();$('search').focus();$('search').select();
};
$('search').oninput=$('region').onchange=$('group').onchange=browse;
$('search').onkeydown=ev=>{if(ev.key==='Enter')$('results').querySelector('.entry')?.click();};
// Symmetric vector strokes keep the visual center independent of font metrics.
const closeIcon='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 5L19 19M19 5L5 19"/></svg>';
document.querySelectorAll('dialog').forEach(d=>{
  const close=d.querySelector('.close');
  if(!close)return; // The exit dialog has an explicit Cancel action.
  close.insertAdjacentHTML('afterbegin',closeIcon);
  close.onclick=()=>d.close();
  d.onclick=ev=>{
    const r=d.getBoundingClientRect();
    if(ev.target===d&&(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom))d.close();
  };
});
const hideFlightHelp=setupFlightHelp(),performanceNotice=setupPerformanceNotice();
const actionDeck=setupActionDeck();
const mfdDisplay=setupMfd({token:key,simulator:fixture,connect:()=>$('signal').click(),replaying:()=>!!playback,
  async drawHull(s,canvas,current){
    const row=shipIndex.resolve(s);
    if(!row)return false;
    const bytes=await getScan(row);
    return current()&&drawVessel(bytes,canvas,...(row.vehicle?row.angle:[0,Math.PI/2]),1,true);
  }
});
const flightPower=combatStrip($('combatStrip'),()=>mfdDisplay.open('combat'));
const systemsPower=combatStrip($('combatAccess'),()=>mfdDisplay.open('combat'));
setupCockpit();setupSettings();
const starMap=setupNavigation();
setupShare();
const flightFx=createFlightMotion(),recorderTrace=createRecorderTrace(),instruments=createInstruments();
body.addEventListener('animationend',event=>{
  if(event.animationName==='bootRail')body.classList.remove('instrumentBoot');
});
setupOperations();fit();bind();setupDeck();pause(!playing);
try{engine=makeRenderer(canvas);}
catch{failure('WebGL 2 is unavailable. Enable hardware acceleration to see the models.');}
const startName=location.hash.slice(1);
telemetryLabel();choose(catalog.find(e=>e.file==='Models/'+startName+'.glb')||selected);requestAnimationFrame(loop);
if(startName.startsWith('ship/')){
  const requested=fleet.find(row=>row.id===startName.slice(5)&&(!row.extra||['mauler','javelin'].includes(row.hull)));
  if(requested)openHangar(!!requested.extra,requested);
}
if(key)readStream();
