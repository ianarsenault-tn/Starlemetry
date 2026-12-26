// Shared by live diagnostics and the offline flight reader. Times are monotonic
// milliseconds since the start of the session, independent of the game clock.
// Sum observed changes within continuous segments. Never bridge a seat change,
// a refuel, a missing channel or a stream outage with an inferred reading.
function flightSummary(){
  const stats={h2:null,qfuel:null,loss:null,lowest:null,peak:null,landings:0,descent:null,
    maxSpeed:null,steepest:null,at:{},flying:0,quantum:0,combat:0,combatHealth:null,combatShields:null,mining:0,salvage:0,driving:0};
  let prior=null,lastContact=null;
  const finite=Number.isFinite;
  function push(s,d,t){
    if(s.status!=='online'||d.mode==='standby'){prior=null;return;}
    const f=s.flight||{},x=s.systems||{},id=[s.shipClass||s.ship,s.vehicleType,s.role].join('|');
    const now={id,t,seq:s.seq,h2:f.h2,qfuel:f.qfuel,loss:x.health,shield:x.shield,activity:d.activity,
      flying:s.vehicleType===1&&f.landed===false,quantum:d.mode==='quantum',combat:d.phase==='combat',
      driving:[2,3].includes(s.vehicleType)&&f.speed>.1};
    if(finite(x.shield)&&x.shield>=0&&x.shield<=1&&(stats.lowest===null||x.shield<stats.lowest)){
      stats.lowest=x.shield;stats.at.lowest=t;
    }
    if(finite(f.g)&&(stats.peak===null||Math.abs(f.g)>stats.peak)){
      stats.peak=Math.abs(f.g);stats.at.peak=t;
    }
    if(now.flying&&!now.quantum&&d.mode!=='align'&&finite(f.speed)&&f.speed>=0&&
        (stats.maxSpeed===null||f.speed>stats.maxSpeed)){
      stats.maxSpeed=f.speed;stats.at.maxSpeed=t;
    }
    if(d.phase==='touchdown'&&d.contact&&lastContact!==d.contact){
      lastContact=d.contact;stats.landings++;
      stats.descent=d.contact.vsi;
      stats.at.descent=t;
      if(finite(stats.descent)&&stats.descent<0&&(stats.steepest===null||stats.descent<stats.steepest)){
        stats.steepest=stats.descent;stats.at.steepest=t;
      }
    }
    const restart=prior?.seq!=null&&s.seq!=null&&BigInt(s.seq)<BigInt(prior.seq);
    if(!restart&&prior&&id===prior.id&&t>=prior.t&&t-prior.t<=1000&&!(s.intervalMs>1000)){
      const ms=t-prior.t;
      for(const key of ['flying','quantum','combat','driving'])if(prior[key])stats[key]+=ms;
      if(prior.activity)stats[prior.activity]+=ms;
      function accumulate(key,metric=key){
        if(finite(prior[key])&&finite(now[key])&&Math.min(prior[key],now[key])>=0&&Math.max(prior[key],now[key])<=1)
          stats[metric]=(stats[metric]??0)+Math.max(0,prior[key]-now[key]);
      }
      for(const key of ['h2','qfuel','loss'])accumulate(key);
      if(prior.combat||now.combat){
        accumulate('loss','combatHealth');
        accumulate('shield','combatShields');
      }
    }
    prior=now;
  }
  return {stats,push};
}
function flightEvents(index,limit=300,fromViewer=false){
  const summary=flightSummary();
  const entries=[],unmatched=new Map(),touchdowns=[];
  let previous='',lastSequence=null,lastFrame=null,lastTime=null,lost=false,issue='';
  let gaps=0,interruptions=0,revision=0,lastAlert='';
  function add(t,label,detail='',warning=false){
    entries.push({t,label,detail,warning});
    if(entries.length>limit)entries.shift();
    revision++;
  }
  function push(s,d,t){
    summary.push(s,d,t);
    if(s.status!=='online'){
      if(!lost){
        interruptions++;lost=true;
        add(t,'Signal lost',s.status==='stale'?'No new frames for 2 seconds':'Stream interrupted',true);
      }
      previous=issue=lastAlert='';lastFrame=lastTime=null;return;
    }
    if(lost){lost=false;add(t,'Signal restored');}
    if(lastSequence!==null&&s.seq!==lastSequence){
      const restarted=BigInt(s.seq)<BigInt(lastSequence);
      if(restarted){lastAlert=previous='';add(t,'Sequence restarted',s.seq);}
      else if(lastTime!==null){
        // A bridge frame is a distinct delivery, not a frame built by the game.
        // Old flight files have only their monotonic recording timestamps.
        const interval=s.intervalMs===undefined?t-lastTime:s.intervalMs;
        if(interval>=250&&interval<=2000){
          gaps++;add(t,'Stream gap',interval+' ms between updates',true);
        }
        if(fromViewer&&lastFrame!==null&&s.streamFrame>lastFrame+1){
          add(t,'Viewer gap',(s.streamFrame-lastFrame-1)+' missed in this tab',true);
        }
      }
    }
    lastSequence=s.seq;lastFrame=s.streamFrame??null;lastTime=t;
    const loc=placeName(d.at.place),q=s.qt,qt=q?.state===3||q?.state===4;
    const target=qt?placeName(q.dest):'';
    const tag=[d.mode,d.phase,d.reason,loc,target,s.ship].join('|');
    if(tag!==previous){
      const title={align:'Alignment',quantum:'Quantum travel',flight:d.reason,landed:d.reason,
        approach:'Approach · '+d.reason,standby:d.reason,operations:d.reason}[d.mode];
      if(d.phase==='touchdown'&&d.contact){
        if(touchdowns.at(-1)?.contact!==d.contact){
          touchdowns.push({t,loc,contact:d.contact});
          if(touchdowns.length>20)touchdowns.shift();
          const v=d.contact.vsi;
          add(t,title,[loc,Number.isFinite(v)?v.toFixed(1)+' m/s':''].filter(Boolean).join(' · '));
        }
      }else add(t,title,qt?target:loc);
      previous=tag;
    }
    // Record changes to the leading alert, never a count of projectiles or damage.
    const alarm=vehicleWarning(s.systems?.alerts,false);
    const key=alarm?alarm.id+'|'+alarm.level:'';
    if(key&&key!==lastAlert)add(t,alarm.text,s.ship||loc,true);
    lastAlert=key;
    const warnings=[];
    if(qt&&!target)warnings.push('No named target');
    else if(qt&&!index.resolve(q.dest,d.at.system)){
      const key=JSON.stringify([d.at.system,q.dest.id,target]);
      if(!unmatched.has(key)&&unmatched.size<1000){
        const details=[d.at.system,target,q.dest.id].filter(Boolean).join('  /  ');
        unmatched.set(key,{t,label:'Unmatched target',detail:details,warning:true});
        add(t,'Unmatched target',details,true);
      }
    }
    if(q?.state===4){
      if(q.eta==null)warnings.push('ETA absent');
      if(q.meters==null)warnings.push('Distance absent');
    }
    if(d.mode==='approach'&&radarOf(s.flight)===null)warnings.push('No radar return');
    if(d.reason==='No instruments'||(s.flight&&s.flight.vsi==null&&s.flight.speed==null))warnings.push('Flight instruments absent');
    const next=warnings.join(' · ');
    if(next&&next!==issue)add(t,'Missing readings',next,true);
    issue=next;
  }
  return {push,entries,unmatched,touchdowns,stats:summary.stats,get revision(){return revision;},get gaps(){return gaps;},
    get interruptions(){return interruptions;},get issue(){return issue;}};
}

const flightMaxBytes=128*1024*1024;
function invalidFlight(){throw Error('Choose a valid Starlemetry flight file, up to 128 MiB.');}
function validateSample(s){
  const record=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
  const str=v=>v==null||typeof v==='string'&&v.length<=512;
  const number=v=>v==null||Number.isFinite(v);
  const bool=v=>v==null||typeof v==='boolean';
  const place=v=>record(v)&&str(v.id)&&str(v.name);
  if(!record(s))invalidFlight();
  if(s.status!=='online'){
    if(!['stale','waiting','auth','version','error'].includes(s.status))invalidFlight();
    return {status:s.status};
  }
  const q=s.qt,f=s.flight,sys=s.systems,env=s.surroundings;
  const mapOf=(obj,test)=>obj==null||record(obj)&&Object.values(obj).every(test);
  if(!mapOf(s.vitals,number)||!mapOf(s.performance,number))invalidFlight();
  const m=s.mission;
  if(m!=null&&(!record(m)||!str(m.title)||!str(m.objective)||![m.done,m.total,m.ends].every(number)))invalidFlight();
  if(env!=null&&(!record(env)||!bool(env.eva)||!bool(env.air)||![env.temp,env.pressure,env.gravity].every(number)))invalidFlight();
  if(sys!=null){
    if(!record(sys)||![sys.seat,sys.master,sys.health,sys.shield,sys.doors,sys.locks].every(number)||!bool(sys.spooled)||!bool(sys.lights)||
      !mapOf(sys.power,bool)||!mapOf(sys.alerts,number)||
      (sys.faces!=null&&(!Array.isArray(sys.faces)||sys.faces.length>16||!sys.faces.every(number))))invalidFlight();
    const w=sys.weapons;
    if(w!=null&&(!record(w)||!str(w.preset)||![w.ready,w.total,w.decoys,w.noise].every(number)))invalidFlight();
    if(!mapOf(w?.aim,bool))invalidFlight();
    if(w?.mounts!=null&&(!Array.isArray(w.mounts)||w.mounts.length>512||
      !w.mounts.every(g=>record(g)&&str(g.name)&&[g.ready,g.powered,g.selected].every(bool))))invalidFlight();
  }
  if(s.streamFrame!=null&&(!Number.isSafeInteger(s.streamFrame)||s.streamFrame<1)||
    s.intervalMs!=null&&(!Number.isSafeInteger(s.intervalMs)||s.intervalMs<0))invalidFlight();
  if(typeof s.seq!=='string'||!/^\d{1,20}$/.test(s.seq)||!str(s.ship)||!str(s.shipClass)||
    ![s.game,s.gameTimeMs,s.role,s.vehicleType,s.operatorMode].every(number)||!bool(s.seated)||
    (s.places!=null&&(!Array.isArray(s.places)||s.places.length>64||!s.places.every(place)))||
    (q!=null&&(!record(q)||![q.state,q.eta,q.meters,q.spool,q.calibration].every(number)||(q.dest!=null&&!place(q.dest))))||
    (f!=null&&(!record(f)||![f.radar,f.msl,f.vsi,f.speed,f.heading,f.density,f.gear,f.vtol,f.boost,f.h2,f.qfuel].every(number)||
                ![f.g,f.peak].every(number)||
                ![f.coupled,f.landed,f.cruise,f.limiter,f.safe,f.safeOverride,f.boosting,f.critical].every(bool))))invalidFlight();
  return s;
}
async function readFlight(stream,index,progress=()=>{},summaryOnly=false){
  const reader=stream.getReader(), decoder=new TextDecoder('utf-8',{fatal:true});
  const events=flightEvents(index,2000),logic=flightDirector(index),points=[],bookmarks=[];
  let meta=null,end=null,bytes=0,buffer='',count=0,rows=0,then=performance.now();
  function line(raw){
    if(!raw.trim())return;
    if(raw.length>32768||end)invalidFlight();
    const row=JSON.parse(raw);
    if(!row||typeof row!=='object')invalidFlight();
    if(!meta){
      if(!['starlemetry-flight','downlink-flight'].includes(row.format)||row.version!==1||!['game','simulator'].includes(row.source)
         ||typeof row.startedUtc!=='string'||!Number.isFinite(Date.parse(row.startedUtc)))invalidFlight();
      meta=row;return;
    }
    const t=row.t;
    if(!Number.isSafeInteger(t)||t<0||t>86400000||t<(points.at(-1)?.t??0))invalidFlight();
    if(row.bookmark!==undefined){
      const mark=row.bookmark;
      if(!points.length||!Number.isSafeInteger(mark)||mark<points.at(-1).t||mark>t||bookmarks.length>=64)invalidFlight();
      bookmarks.push({t:mark,label:'Bookmark '+(bookmarks.length+1)});
    }
    if(row.finish){
      if(typeof row.finish!=='string'||row.frames!==count)invalidFlight();
      end=row;return;
    }
    if(++rows>200000)invalidFlight();
    const s=validateSample(row.sample),prior=points.at(-1)?.s;
    if(s.seq!=null&&prior?.seq!=null&&BigInt(s.seq)<BigInt(prior.seq))logic.reset();
    const d=logic.step(s,t);
    events.push(s,d,t);
    if(s.status==='online')count++;
    if(summaryOnly&&points.length>1)points.pop();
    points.push({t,s,d,count,gaps:events.gaps,interruptions:events.interruptions,issue:events.issue});
  }
  try{
    for(;;){
      const {value,done}=await reader.read();
      if(done)break;
      bytes+=value.byteLength;
      if(bytes>flightMaxBytes)invalidFlight();
      const lines=(buffer+decoder.decode(value,{stream:true})).split('\n');
      buffer=lines.pop();
      if(buffer.length>32768)invalidFlight();
      for(const raw of lines){
        line(raw);
        if(summaryOnly&&performance.now()-then>5){
          progress(count);
          await new Promise(resolve=>setTimeout(resolve,6));then=performance.now();
        }
      }
      if(performance.now()-then>45){
        progress(count);
        await new Promise(resolve=>setTimeout(resolve,0));
        then=performance.now();
      }
    }
    // A process or power failure can leave an incomplete final line. Never
    // accept a broken line inside the file, or silently fill in missing frames.
    if(buffer.trim()){
      try{line(buffer+decoder.decode());}catch(err){if(!(err instanceof SyntaxError||err instanceof TypeError))throw err;}
    }
    if(!meta||!count||points[0].t!==0)invalidFlight();
  }catch(e){await reader.cancel().catch(()=>{});invalidFlight();}
  const duration=end?.t??points.at(-1).t;
  function at(ms){
    let lo=0,hi=points.length;
    while(lo+1<hi){
      const mid=(lo+hi)>>1;
      if(points[mid].t<=ms)lo=mid;else hi=mid;
    }
    return lo;
  }
  return {points,events,bookmarks,meta,duration,count,at,complete:!!end};
}
