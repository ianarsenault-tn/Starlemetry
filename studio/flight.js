// One resolver and one state machine for live SDK samples and recorded flights.
function normalize(s){
  return String(s??'').normalize('NFKD').toLowerCase().replace(/&/g,'and').replace(/[^a-z0-9]/g,'');
}
function directory(catalog){
  const names=new Map(),sites=new Map();
  function register(table,value,entry){
    const key=normalize(value);
    if(!key)return;
    if(!table.has(key))table.set(key,new Set());
    table.get(key).add(entry);
  }
  for(const entry of catalog){
    const all=[entry.name,...entry.alias];
    if(entry.style){
      all.push(entry.name+' Station');
      if(entry.name.endsWith(' Station'))all.push(entry.name.slice(0,-8));
    }
    for(const value of all)register(names,value,entry);
  }
  for(const entry of catalog){
    for(const name of entry.surface?.sites||[]){
      const qualified=[entry.name+name,name+entry.name,entry.surface.tag+name];
      // Some orbital platforms are classified as outposts in the location data.
      const dedicated=find(names,{name},entry.system);
      if(dedicated?.style){
        for(const value of qualified)register(names,value,dedicated);
        continue;
      }
      const site={model:entry,system:entry.system,key:normalize(name)};
      for(const value of [name,...qualified])register(sites,value,site);
    }
  }
  function find(table,place,system,parent){
    if(!place)return null;
    for(const value of [place.id,place.name]){
      const key=normalize(value);
      if(!key)continue;
      const found=table.get(key);
      if(found?.size===1)return [...found][0];
      if(found){
        if(parent){
          const nearby=[...found].filter(e=>e.model===parent);
          if(nearby.length===1)return nearby[0];
        }
        const here=[...found].filter(e=>e.system===system);
        if(here.length===1)return here[0];
      }
    }
    return null;
  }
  function destination(place,system,parent){
    const exact=find(names,place,system);
    if(exact?.style)return {model:exact,site:null};
    const local=find(sites,place,system,parent);
    if(local&&(!exact||exact===local.model))return {model:local.model,site:local.key};
    return {model:exact,site:null};
  }
  function resolve(place,system){return destination(place,system).model;}
  function locate(places=[]){
    const list=(places||[]).filter(Boolean);
    const first=list[0];
    const system=['Stanton','Pyro','Nyx'].find(s=>[first?.id,first?.name].some(v=>
      [normalize(s),normalize(s+' system'),normalize(s+' star system')].includes(normalize(v))));
    let model=null,site=null;
    for(const item of list){
      // Only the location hierarchy can qualify a shared name this way.
      // A jump destination need not be on the body we're leaving.
      const match=destination(item,system,model);
      if(match.model){model=match.model;site=match.site;}
    }
    return {system:system||model?.system,model,site,place:list.at(-1)};
  }
  return {resolve,locate,destination};
}
const placeName=p=>p?.name?.trim()||p?.id?.trim()||'';
function radarOf(f){
  const r=f?.radar;
  return Number.isFinite(r)&&r>=0&&r<1e6&&(r>0||f.landed||Number.isFinite(f.msl))?r:null;
}
// Require a short, consistent descent over terrain. This estimates the time
// to zero radar height at the current rate, never distance to an assigned pad.
function descentWindow(){
  const readings=[];
  function clear(){readings.length=0;}
  function sample(f,t){
    const r=radarOf(f),v=f?.vsi;
    if(!r||f.landed||!Number.isFinite(v)||v>-.5||r>1500){clear();return null;}
    const prev=readings.at(-1);
    if(prev&&(t-prev.t>350||t<prev.t||r>prev.r+.1))clear();
    if(!readings.length||t-readings.at(-1).t>=40)readings.push({t,r,v});
    while(readings.length&&t-readings[0].t>1200)readings.shift();
    if(readings.length<5)return null;
    const first=readings[0],span=(t-first.t)/1000;
    if(span<.7||first.r<=r)return null;
    const closing=(first.r-r)/span;
    if(Math.abs(closing+v)>Math.max(.4,-v*.3)||readings.some(x=>Math.abs(x.v-v)>Math.max(.45,-v*.35)))return null;
    return r/-v<=180?r/-v:null;
  }
  return {sample,clear};
}
function hasAlert(value){return Number.isInteger(value)&&value>=3&&value<=6;}
// SDK 5.0.4 distinguishes flashing and steady annunciators within a severity.
// A steady indication never outranks a flashing one just because its enum is larger.
const flightWarnings=[
  ['missile','Incoming missile'],['proximity','Proximity alert'],['hit','Projectile hit'],
  ['plant','Power warning'],['engines','Thruster warning'],['shields','Shield warning'],
  ['cooling','Cooling warning'],['drive','Drive warning'],['weapons','Weapon warning'],['sensors','Sensor warning']
].map(([id,text],i)=>({id,text,threat:i<3}));
function vehicleWarning(alerts,showMinor=true){
  if(!alerts)return null;
  let lower=null;
  for(const item of flightWarnings){
    const value=alerts[item.id];
    if(!hasAlert(value))continue;
    if(item.id==='missile'||value>=5)return {...item,level:'danger'};
    if(!lower&&(item.threat||showMinor))lower=item;
  }
  return lower?{...lower,level:'caution'}:null;
}

// Run at input time, before rendering. Replay indexing goes through the same
// history, so seeks and playback speed cannot change an estimate.
function instrumentRates(){
  const fuel=[],shield=[],terrain=[];
  let last=null,game=null,layout=null;
  const valid=Number.isFinite;
  function clear(){
    fuel.length=shield.length=terrain.length=0;
    last=game=layout=null;
  }
  function rate(points,t,v,span,minimum,direction){
    if(!valid(v)){points.length=0;return null;}
    const prior=points.at(-1);
    // Restart a burn window after refueling, or a recharge window after a hit.
    if(prior&&(v-prior.v)*direction<0)points.length=0;
    while(points.length&&t-points[0].t>span)points.shift();
    if(!points.length||t-points.at(-1).t>=75)points.push({t,v});
    const first=points[0],elapsed=t-first.t;
    if(elapsed<minimum||points.length<5)return null;
    return (v-first.v)*1000/elapsed;
  }
  function sample(s,t,d){
    if(d.mode==='standby'||d.mode==='align'||d.mode==='quantum'){
      clear();return null;
    }
    const stamp=valid(s.gameTimeMs)&&s.gameTimeMs>0?s.gameTimeMs:t;
    if(last!==null&&(t<last||t-last>1000||stamp<game||stamp-game>1000))clear();
    last=t;game=stamp;
    const f=s.flight,sys=s.systems;
    const n=sys?.faces?.length??0;
    if(n!==layout)shield.length=0;
    layout=n;
    const h=f?.h2;
    const consumption=rate(fuel,stamp,f?.landed?null:h,30000,6000,-1);
    const burn=consumption===null?null:Math.max(0,-consumption);
    // Do not extrapolate imperceptible drops, a flat tank or a stopped recharge.
    const burning=burn>0&&fuel[0].v-h>=.0001&&h>0;
    const endurance=burning&&!fuel.some(p=>stamp-p.t>=6000&&p.v===h)?h/burn:null;
    const level=sys?.shield;
    let gain=rate(shield,stamp,level,2500,500,1);
    if(gain>0&&shield.some(p=>stamp-p.t>=600&&p.v===level))gain=0;
    const full=gain>.0001&&level<1?(1-level)/gain:null;
    const height=radarOf(f);
    const change=rate(terrain,stamp,f?.landed||!height?null:height,1000,500,0);
    const closure=change===null?null:Math.abs(change)<.05?0:-change;
    return {burn,endurance,gain,full,closure};
  }
  return {sample,clear};
}

function missionTimes(s){
  const end=s.mission?.ends,stamp=s.gameTimeMs,q=s.qt;
  const left=Number.isSafeInteger(end)&&Number.isSafeInteger(stamp)&&stamp>0?(end-stamp)/1000:null;
  const after=left!==null&&q?.state===4&&Number.isFinite(q.eta)&&q.eta>=0?left-q.eta:null;
  return {left,after};
}

function weakestShield(faces){
  if(![1,2,4].includes(faces?.length)||!faces.every(Number.isFinite))return null;
  const level=Math.min(...faces);
  const names=['Front','Rear','Left','Right'];
  const name=faces.length===1?'Bubble':faces.every(x=>x===level)?'All':
    faces.filter(x=>x===level).length>1?'Tied':names[faces.indexOf(level)];
  return {name,level};
}

// The SDK reports warning lamps and condition, never the incoming weapon.
// Use the same monotonic clock as the recorder. Never compare across a gap.
function conditionWindow(){
  let history=[],prior=null,missing={};
  function clear(){history=[];prior=null;missing={};}
  const fraction=n=>Number.isFinite(n)&&n>=0&&n<=1;
  function sample(s,t){
    const x=s.systems,layout=x?.faces?.length||0;
    if(!x){clear();return null;}
    if(prior&&(t<prior.t||t-prior.t>750||s.intervalMs>750||layout!==prior.layout))clear();
    const now={t,layout,shield:x.shield,health:x.health,faces:x.faces};
    // Retain missing readings even between the 50 ms history snapshots.
    if(!fraction(now.shield))missing.shield=t;
    if(!fraction(now.health))missing.health=t;
    now.faces?.forEach((v,i)=>{if(!fraction(v))missing[i]=t;});
    prior=now;
    while(history.length>1&&history[1].t<=t-2000)history.shift();
    if(!history.length||t-history.at(-1).t>=50)history.push(now);
    const first=history[0];
    if(t-first.t<2000||t-first.t>2200)return null;
    function delta(key,a,b){
      return missing[key]>=first.t||!fraction(a)||!fraction(b)?null:Math.round((b-a)*1000)/10;
    }
    const change=key=>delta(key,first[key],now[key]);
    const faces=[2,4].includes(layout)?now.faces.map((v,i)=>delta(i,first.faces[i],v)):[];
    return {shield:change('shield'),health:change('health'),faces};
  }
  return {sample,clear};
}
// A filter suggestion, never a claim that the active loadout can extract ore.
function miningEquipment(s){
  if(s?.status!=='online'||s.game!==3||!s.seated)return '';
  const id=(s.shipClass+' '+s.ship).toLowerCase().replaceAll('_',' ');
  const mining=operatorActivity(s)==='mining';
  if(s.vehicleType===1&&(mining||/\b(prospector|mole|golem)\b/.test(id)))return 'Ship';
  if([2,3].includes(s.vehicleType)&&(mining||/\b(roc|atls geo)\b/.test(id)))return 'Vehicle';
  return '';
}
function operatorActivity(s){
  const mode=s.operatorMode??s.systems?.seat;
  return mode===7?'mining':mode===11?'salvage':null;
}
function flightDirector(index){
  let approaching=false,fallSince=null,clearSince=null,identity='',reason='',previousGear=null;
  let last=null,contact=null,lift=null,travel=null,arrival=null,threatUntil=0;
  const window=descentWindow();
  const rates=instrumentRates();
  const condition=conditionWindow();
  let task='',started=0,prior=null,final=false;
  function clear(){
    approaching=false;fallSince=clearSince=previousGear=null;reason='';
  }
  function reset(){
    condition.clear();task='';prior=null;final=false;
    clear();identity='';last=contact=lift=travel=arrival=null;threatUntil=0;window.clear();rates.clear();
  }
  function step(s,t){
    if(prior!==null&&(t<prior||t-prior>1000||s.intervalMs>1000)){condition.clear();task='';final=false;}
    const d=classify(s,t);
    prior=t;
    if(d.mode!=='standby'){
      d.damage=condition.sample(s,t);
      const activity=operatorActivity(s);
      if(task!==activity){task=activity;started=t;}
      if(activity){d.activity=activity;d.workMs=t-started;}
    }
    const height=radarOf(s.flight);
    final=d.phase==='approach'&&height!==null&&height<=(final?115:100);
    d.final=final;
    d.rates=rates.sample(s,t,d);
    return d;
  }
  function classify(s,t){
    const at=index.locate(s.places);
    const seated=s.status==='online'&&s.game===3&&s.seated;
    const surface=[2,3].includes(s.vehicleType);
    const activity=seated&&operatorActivity(s);
    const pilot=seated&&s.role===1&&(s.vehicleType===1||surface);
    if(!pilot&&!activity){
      reset();
      const foot=s.status==='online'&&s.game===3&&!s.seated&&s.surroundings;
      return {mode:'standby',phase:foot?'surface':'standby',at,model:s.game===3?at.model:null,reason:s.status!=='online'?'Signal unavailable':
        s.game===2?'Loading game':s.game!==3?'Waiting for game':!s.seated?'On foot or EVA':
        s.vehicleType!==1?'Waiting for spacecraft':'Waiting for pilot seat'};
    }
    const id=[s.shipClass||s.ship,s.vehicleType,s.role].join('|');
    if(identity!==id){reset();identity=id;}
    const q=s.qt,f=s.flight,sys=s.systems;
    if(surface||!pilot){
      clear();window.clear();last=lift=contact=travel=arrival=null;
      const phase=activity||(s.vehicleType===3?'gravlev':'drive');
      return {mode:'operations',phase,at,model:at.model,reason:operationNames[phase]};
    }
    if(q?.state===3||q?.state===4){
      const {model,site}=index.destination(q.dest,at.system),target=placeName(q.dest);
      const same=travel?.target===target&&travel.model===model&&travel.site===site;
      const elsewhere=!!model&&!!at.model&&(at.model!==model||!!site&&at.site!==site);
      travel=q.state===4&&target&&model?{target,model,site,t,departed:elsewhere||(same&&travel.departed)}:null;
      clear();window.clear();last=contact=lift=arrival=null;threatUntil=0;
      const mode=q.state===3?'align':'quantum';
      return {mode,phase:mode,at,model,site,target,reason:'Quantum drive'};
    }
    // Drive cooldown alone also occurs after a cancelled jump. Wait for the
    // location hierarchy to confirm that the destination has actually changed.
    if(travel){
      if(t-travel.t>8000)travel=null;
      else if(travel.departed&&at.model===travel.model&&(!travel.site||travel.site===at.site)){
        arrival={model:travel.model,t};travel=null;
      }
    }
    if(arrival&&(t-arrival.t>=10000||at.model!==arrival.model))arrival=null;
    const base={at,model:at.model};
    if(sys&&(hasAlert(sys.alerts?.missile)||hasAlert(sys.alerts?.hit)))threatUntil=t+4000;
    const combat=!!sys&&(sys.seat===3||sys.seat===5||t<threatUntil);
    if(!f){
      clear();window.clear();last=contact=lift=null;
      if(activity&&!combat)return {...base,mode:'operations',phase:activity,reason:operationNames[activity]};
      return {...base,mode:'flight',phase:combat?'combat':'cruise',reason:'No instruments'};
    }
    const radar=radarOf(f),down=f.gear===2||f.gear===3;
    const descending=radar!==null&&radar>0&&radar<1500&&Number.isFinite(f.vsi)&&f.vsi<-.6;
    const recent=last&&t>=last.t&&t-last.t<=1000;
    const estimate=window.sample(f,t);
    // A brief loss of ground contact with the gear down is common on uneven
    // terrain. Keep the first sample and summary through a small bounce.
    // Bound the hold from first contact, never from the latest bounce.
    const settling=contact&&last?.landed===true&&t>=contact.t&&t-contact.t<2500&&
      f.landed===false&&f.gear!==1&&f.gear!==4&&
      !(Number.isFinite(f.vsi)&&f.vsi>8)&&!(radar!==null&&radar>(contact.radar??0)+15);
    const landed=settling?true:f.landed;
    if(landed===true){
      if(recent&&last.landed===false){
        contact={t,radar,vsi:last.vsi,speed:last.speed,gear:last.gear,age:t-last.t};
      }
      lift=arrival=travel=null;
      clear();threatUntil=0;
    }else if(landed===false&&recent&&last.landed===true){
      lift={t,gearUp:!down};contact=null;clear();
    }
    last={t,landed,vsi:f.vsi,speed:f.speed,gear:f.gear};
    if(landed){
      const touchdown=contact&&t-contact.t<12000;
      if(activity&&!touchdown)return {...base,mode:'operations',phase:activity,reason:operationNames[activity]};
      return {...base,mode:'landed',phase:touchdown?'touchdown':'parked',
        reason:touchdown?'Touchdown':'On pad',contact};
    }
    if(lift){
      if(descending||f.vsi<-.6||(lift.gearUp&&down))lift=null;
      else if(!down){
        lift.gearUp=true;
        if(t-lift.t>=10000||(t-lift.t>=5000&&Math.abs(f.vsi)<.6))lift=null;
      }
    }
    if(!descending)fallSince=null;
    else if(fallSince===null)fallSince=t;
    if(down&&!lift){
      approaching=true;clearSince=null;
      reason=f.gear===2?'Gear deploying':'Gear down';
    }else if(descending&&t-fallSince>=650){
      approaching=true;clearSince=null;reason='Low descent';
    }else if(approaching){
      const climbing=(f.vsi>2)||(radar!==null&&radar>2100);
      const retracted=f.gear===4||([2,3].includes(previousGear)&&f.gear===1);
      if(retracted)clear();
      else if(climbing||radar===null){
        clearSince??=t;
        if(t-clearSince>=1400)clear();
      }else clearSince=null;
    }
    previousGear=f.gear;
    if(approaching)arrival=travel=null;
    if(activity&&!approaching&&!combat)return {...base,mode:'operations',phase:activity,reason:operationNames[activity]};
    const phase=approaching?'approach':combat?'combat':lift&&t-lift.t<10000?'takeoff':arrival?'arrival':'cruise';
    const names={combat:'Combat',takeoff:'Takeoff',arrival:'Arrival'};
    return {...base,mode:approaching?'approach':'flight',phase,estimate,
      reason:approaching?reason:names[phase]||(q?.state===5?'Drive cooldown':'Free flight')};
  }
  return {step,reset};
}
const operationNames={drive:'Ground vehicle',gravlev:'Gravlev',mining:'Mining',salvage:'Salvage'};
if(typeof module!=='undefined')module.exports={vehicleWarning,normalize,directory,flightDirector,radarOf,descentWindow,instrumentRates,missionTimes,weakestShield,conditionWindow};
