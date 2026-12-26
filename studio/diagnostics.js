// Diagnostics are a separate low-rate view. Measurement and recording happen at
// the receiver, independent of tab visibility, rendering or client keepalives.
const diag=$('diagnostics');
let liveLog=flightEvents(index,300,true),logAt=null,lastObserved='',liveDecision=null;
let meter=null,meterVersion=0,recordBusy=false,libraryOpen=false,listVersion=0;
let renderedLog=null,renderedRevision=-1,onlyUnmatched=false,noticeTimer,loadingFlight=false;
let resumeAfterDialog=false;
const clockText=ms=>{
  const value=Math.floor(ms/1000),two=n=>String(n).padStart(2,'0');
  return (value>=3600?two(Math.floor(value/3600))+':':'')+two(Math.floor(value/60)%60)+':'+two(value%60);
};
const sizeText=n=>n>=1048576?measure(n/1048576,'MiB',1):measure(n/1024,'KiB',1);
function resetFlightLog(){
  liveLog=flightEvents(index,300,true);lastObserved='';logAt=liveDecision=null;
}
function observeFlight(s,d,now){
  liveDecision=d;
  if(logAt===null&&s.status!=='online')return;
  logAt??=now;
  const id=s.status+'|'+s.seq;
  if(id===lastObserved)return;
  lastObserved=id;
  liveLog.push(s,d,Math.round(now-logAt));
}
function message(text='',ok=false){
  visible('recStatus',!!text);write('recStatus',text);$('recStatus').classList.toggle('ok',ok);
}
function notifyFlight(text,warning=false){
  clearTimeout(noticeTimer);
  write('recNotice',text);$('recNotice').classList.toggle('warning',warning);
  visible('recNotice',true);
  noticeTimer=setTimeout(()=>visible('recNotice',false),warning?11000:4500);
}
function resultText(r){
  if(r?.reason==='budget')return 'Flight saved at the automatic recording budget.';
  if(r?.reason==='storage')return 'Recording stopped. Check free disk space and folder permissions. The last complete samples may be recoverable.';
  if(r?.reason==='limit')return 'Recording saved at the file limit. Start another recording to continue.';
  if(r?.reason==='oversize')return 'Recording saved. The next sample exceeded the file format limit.';
  return 'Flight saved · '+clockText(r.durationMs)+' · '+num(r.frames)+' frames';
}
async function apiRead(path,signal){
  const res=await fetch('/api/'+path,{headers:{'X-Starlemetry':key},cache:'no-store',signal});
  if(!res.ok)throw Error('Local bridge unavailable');
  return res;
}
async function refreshMeter(){
  const request=++meterVersion;
  if(key&&!playback){
    try{
      const data=await (await apiRead('diagnostics',AbortSignal.timeout(3500))).json();
      if(request!==meterVersion||playback)return;
      const was=meter?.recording,r=data.recording;
      meter=data;
      if(r.active&&r.automatic&&!was?.active)notifyFlight('Automatic recording started · Shift+R to save');
      if(r.autoIssue&&r.autoIssue!==was?.autoIssue&&!was?.active)
        notifyFlight(r.autoIssue==='budget'?'Recording budget reached. Review Saved flights.':'Cannot start automatic recording. Check storage.',true);
      if(was?.active&&!r.active&&!recordBusy){
        const warn=['storage','limit','oversize'].includes(r.reason);
        if(diag.open){
          message(resultText(r),!warn);
          if(libraryOpen)listFlights();
        }else notifyFlight(resultText(r),warn);
      }
      if(r.active&&r.limit>=90&&!(was?.limit>=90))notifyFlight('Recording is near its file limit. Save and start a new flight soon.',true);
    }catch{
      if(request!==meterVersion)return;
      meter=null;
    }
  }
  updateRecorder();
  if(diag.open)renderDiagnostics();
}
let marking=false;
$('quickBookmark').onclick=$('diagMark').onclick=async()=>{
  if(marking||!key||playback||recordBusy||loadingFlight||!meter?.recording?.active)return;
  const report=(text,ok)=>diag.open?message(text,ok):notifyFlight(text,!ok);
  marking=true;updateRecorder();
  try{
    await post('record/bookmark');
    report('Moment marked · Find it under Bookmarks in replay.',true);
    await refreshMeter();
  }catch{report('Bookmark unconfirmed. Check the signal and recording.',false)}
  finally{marking=false;updateRecorder()}
};
function updateRecorder(){
  if(libraryOpen&&diag.open)syncLibraryControls();
  const r=meter?.recording,active=!!r?.active&&!playback;
  recorderTrace.update(active,r);
  $('diagnose').classList.toggle('recording',active);
  write('diagnoseText',active?'REC '+clockText(r.durationMs):'Diagnostics');
  $('diagnose').title=active?'Recording · '+num(r.frames)+' frames. Open diagnostics to stop.':'Diagnostics and flight recorder (D)';
  for(const id of ['quickBookmark','diagMark']){
    visible(id,active);
    $(id).disabled=marking||recordBusy||!active||online!=='online'||r.bookmarks>=64;
    if(active)$(id).title=r.bookmarks>=64?'64 bookmarks in this recording':online!=='online'?
      'Waiting for live telemetry':'Add a replay bookmark (Shift+B) · '+(r.bookmarks||0)+' of 64';
  }
  visible('recordTimer',active);
  write('recordTimer',active?clockText(r.durationMs)+' · '+sizeText(r.bytes):'');
  const canRecord=!!key&&!playback&&(active||online==='online');
  visible('recordButton',canRecord);visible('quickRecord',canRecord);
  const quick=$('quickRecord');
  quick.disabled=recordBusy||!meter||loadingFlight;
  quick.classList.toggle('savingFlight',active);
  quick.title=active?'Stop and save this flight (Shift+R)':'Record flight data on this PC (Shift+R)';
  quick.setAttribute('aria-label',active?'Stop and save flight':'Start recording');
  write('quickRecText',active?'Stop & save':'Record');
  $('recordButton').classList.toggle('stop',active);
  write('recAction',active?'Stop & save':'Start recording');
  $('recordButton').disabled=recordBusy||!meter||loadingFlight;
  visible('diagConnect',!!key&&!playback&&!active&&online!=='online'&&online!=='closed'&&!libraryOpen);
  write('diagConnect',online==='off'?'Connect to game':'Connection settings');
  visible('recordPolicy',!playback);
  if(!playback)write('recordPolicy',active?
    'Recording on this PC · '+num(r.frames)+' frames · '+r.limit+'% of the file limit. Closing this panel keeps recording. Disconnecting saves the flight.':
    'Recordings stay on this PC until deleted. They can include your route, ship, weapons, character vitals, contract text, instruments and game performance. No passphrase is saved.');
}
function paintEvents(log){
  const count=log.unmatched.size;
  write('unmatchedOnly','Unmatched ('+count+')');
  $('unmatchedOnly').disabled=!count;
  if(!count)onlyUnmatched=false;
  $('unmatchedOnly').setAttribute('aria-pressed',String(onlyUnmatched));
  if(renderedLog===log&&renderedRevision===log.revision)return;
  renderedLog=log;renderedRevision=log.revision;
  const list=onlyUnmatched?[...log.unmatched.values()]:log.entries;
  const events=$('eventLog');
  const rows=list.slice().reverse().map(event=>{
    const row=document.createElement(playback?'button':'div');
    row.className='logEvent'+(event.warning?' warn':'');
    if(playback){
      row.title='Jump to '+clockText(event.t);
      row.onclick=()=>reviewMoment(event.t);
    }else row.setAttribute('role','listitem');
    for(const [tag,text] of [['time',clockText(event.t)],['span',event.label],['span',event.detail]]){
      const child=document.createElement(tag);child.textContent=text;row.append(child);
    }
    return row;
  });
  events.replaceChildren(...rows);
  if(!rows.length)events.textContent='Waiting for the first frame…';
}
function reviewMoment(t){
  if(!playback)return;
  resumeAfterDialog=false;
  setRunning(false);
  seekRecording(t);
  if(diag.open)diag.close();
}
function replayMoments(recording){
  const stats=recording.events.stats;
  const links=$('momentLinks'),marks=$('bookmarkLinks'),ticks=$('flightTicks');
  const moments=[];
  function add(key,name,value){
    const t=stats.at[key];
    if(!valid(t))return;
    const b=document.createElement('button');
    b.onclick=()=>reviewMoment(t);
    for(const text of [name,value,clockText(t)]){
      const item=document.createElement('span');item.textContent=text;b.append(item);
    }
    links.append(b);
    moments.push({label:name,t});
  }
  add('maxSpeed','Fastest flight',measure(stats.maxSpeed,'m/s',1));
  add('peak','Peak load',measure(stats.peak,'G',1));
  add('lowest','Lowest shields',percent(stats.lowest));
  add('steepest','Steepest touchdown',measure(stats.steepest,'m/s',1));
  for(const mark of recording.bookmarks){
    const b=document.createElement('button');
    b.textContent=mark.label+' · '+clockText(mark.t);
    b.onclick=()=>reviewMoment(mark.t);marks.append(b);
    const tick=document.createElement('i');
    tick.style.left=100*mark.t/Math.max(1,recording.duration)+'%';ticks.append(tick);
  }
  visible('flightMoments',!!(marks.childElementCount||moments.length));
  const jump=$('jumpEvent');
  jump.replaceChildren(new Option('Jump to event',''));
  for(const [label,events] of [['Bookmarks',recording.bookmarks],['Highlights',moments],['Flight log',recording.events.entries]]){
    if(!events.length)continue;
    const group=document.createElement('optgroup');group.label=label;
    for(const e of events)group.append(new Option(clockText(e.t)+' · '+e.label+(e.detail?' · '+e.detail:''),String(e.t)));
    jump.append(group);
  }
}
function renderDebrief(stats,replay){
  if(!$('debrief').open)return;
  write('debriefScope',(replay?'Whole recording':'Current session')+
    ' · Across vehicles. Fuel use and losses add up observed drops in percentage points. Repairs and recharges can take totals above 100. Gaps over one second are excluded.');
  const pts=n=>valid(n)?measure(n*100,'pts',1):'—';
  const facts=[['Airborne',clockText(stats.flying)],['Quantum',clockText(stats.quantum)],
    ['Combat mode',clockText(stats.combat)],['Combat shield loss',pts(stats.combatShields)],
    ['Combat health loss',pts(stats.combatHealth)],['Total health loss',pts(stats.loss)],['Lowest shields',percent(stats.lowest)],
    ['Hydrogen used',pts(stats.h2)],['QT fuel used',pts(stats.qfuel)],['Peak load',measure(stats.peak,'G',1)],
    ['Top speed outside QT',measure(stats.maxSpeed,'m/s',1)],['Landings',stats.landings],['Last touchdown',measure(stats.descent,'m/s',1)]];
  for(const [key,title] of [['driving','Driving'],['mining','Mining mode'],['salvage','Salvage mode']])
    if(stats[key])facts.push([title,clockText(stats[key])]);
  const list=$('debriefFacts');
  if(list.children.length!==facts.length){
    list.replaceChildren(...facts.map(([label])=>{
      const item=document.createElement('div');
      if(label==='Landings'||label==='Last touchdown'){
        item.tabIndex=0;
        item.dataset.help=label==='Landings'?'Returns to the ground observed after airborne flight. Starting on the pad does not count.':
          'Vertical speed in the last airborne reading before the most recent landing. A negative number means descent.';
      }
      item.append(document.createElement('dt'),document.createElement('dd'));return item;
    }));
  }
  facts.forEach(([name,value],i)=>{
    const item=list.children[i];
    if(item.firstChild.textContent!==name)item.firstChild.textContent=name;
    if(item.lastChild.textContent!==String(value))item.lastChild.textContent=value;
  });
}
$('debrief').ontoggle=()=>renderDiagnostics();
function renderDiagnostics(){
  if(!diag.open)return;
  const p=playback,source=p?p.meta.source:fixture?'simulator':'game';
  write('diagSource',(p?'Replay · ':'')+(source==='simulator'?'Simulator':'Star Citizen')+'  /  SDK sc-5.0.4');
  if(libraryOpen)return;
  const off=!p&&online==='off';
  visible('diagWelcome',off);visible('diagnosticData',!off);
  if(off){
    if(renderedLog){$('eventLog').replaceChildren();renderedLog=null;write('sample','');}
    write('welcomeTitle',key?'Ready for your first frame':'Open Starlemetry.exe to record a flight');
    write('welcomeText',key?
      'Connect to Star Citizen, then select Start recording. You can close this panel while flying. Reopen it with D to save your flight or review any missed destinations.':
      'The offline atlas can replay saved flights. Choose Saved flights and open a .ndjson file from this PC.');
    return;
  }
  const point=p?.points[p.cursor],s=recent||{},q=s.qt,f=s.flight,d=point?.d??liveDecision;
  const log=p?.events??liveLog;
  renderDebrief(log.stats,!!p);
  const sourceStatus=s.status==='online',inTransit=q?.state===3||q?.state===4;
  const match=inTransit?index.resolve(q.dest,d?.at?.system):null;
  const target=inTransit?placeName(q.dest):'';
  const metrics=p?replayMetrics(p,point):meter;
  const rate=metrics?.hz,age=metrics?.ageMs;
  const origin=p?'Replay':fixture?'Simulator':sourceStatus?'Live':'Game';
  write('meterStatus',origin+' · '+(sourceStatus?(p?'Recorded sample':'Receiving'):statusText[s.status]||'Waiting'));
  $('meterStatus').className='label'+(!sourceStatus||age>500?' warn':'');
  write('meterInfo',(p?clockText(p.position)+'  /  ':'')+'Sequence '+(s.seq??metrics?.seq??'—'));
  write('meterRate',measure(rate,'Hz',1));
  write('meterAge',age>=1000?measure(age/1000,'s',1):measure(age,'ms'));
  write('meterCount',num(metrics?.received));write('meterRepeats',num(metrics?.repeats));
  write('meterGaps',num(metrics?.gaps));write('meterLosses',num(metrics?.interruptions));
  for(const id of ['meterGaps','meterLosses'])$(id).classList.toggle('warn',!['—','0'].includes($(id).textContent));
  write('meterShip',s.ship||s.shipClass||'—');
  write('meterPlace',s.places?.map(placeName).filter(Boolean).join('  /  ')||'—');
  const stage={align:'Alignment',quantum:'Quantum travel',approach:'Approach · '+d?.reason}[d?.mode];
  const view={surface:s.surroundings?.eva?'EVA':'On foot',systems:'Ship systems',cruise:'Free flight'}[body.dataset.phase];
  write('meterMode',manual?'Manual approach':stage||view||d?.reason||'—');
  write('meterRadar',measure(radarOf(f),'m',1));
  write('meterSpeed',valid(f?.speed)||valid(f?.vsi)?num(f.speed,1)+'  /  '+num(f.vsi,1)+' m/s':'—');
  write('meterGear',gearName(f?.gear)+'  /  '+vtolName(f?.vtol));
  write('meterDrive',['—','Off','Idle','Aligning','Traveling','Cooldown'][q?.state]||'—');
  write('meterTarget',target||(inTransit?'Unnamed target':'—'));write('meterId',q?.dest?.id||'—');
  write('meterMatch',match?match.name+(match.system?' · '+match.system:'')+(d?.site?' · Surface':''):target?'No model found':'—');
  $('meterMatch').className=match?'ok':target?'warn':'';
  write('meterSpool',percent(q?.spool)+'  /  '+percent(q?.calibration));
  write('meterETA',eta(q?.eta)+'  /  '+(q?.meters>=1000?measure(q.meters/1000,'km',1):measure(q?.meters,'m')));
  const warning=!sourceStatus?(p?'Signal interruption in the recording.':guidance[s.status]):
    (!metrics?'Waiting for diagnostics.':point?.issue??log.issue);
  write('meterAlert',warning);visible('meterAlert',!!warning);
  paintEvents(log);
  if($('sampleDetails').open)write('sample',JSON.stringify(s,null,2));
}
function showPanel(library){
  libraryOpen=library;
  $('diagNow').setAttribute('aria-pressed',String(!library));
  $('diagLibrary').setAttribute('aria-pressed',String(library));
  visible('currentPanel',!library);visible('flightsPanel',library);
  if(library)listFlights();
  else {listVersion++;$('currentPanel').scrollTop=0;}
  updateRecorder();renderDiagnostics();
}
function openDiagnostics(library=false){
  if(diag.open)return;
  if(flytime!==null)film(false);
  resumeAfterDialog=!!playback?.running;
  if(playback)setRunning(false);
  renderedLog=null;onlyUnmatched=false;message();
  diag.showModal();showPanel(library||(!key&&!playback));
  if(playback&&!playback.complete)message('Recovered through the last complete sample. The flight has no closing summary.');
  refreshMeter();
}
$('diagnose').onclick=()=>openDiagnostics();
$('quickFlights').onclick=()=>openDiagnostics(true);
$('diagNow').onclick=()=>{message();showPanel(false);};
$('diagLibrary').onclick=()=>{message();showPanel(true);};
$('diagConnect').onclick=()=>{diag.close();$('signal').click();};
$('unmatchedOnly').onclick=()=>{onlyUnmatched=!onlyUnmatched;renderedLog=null;renderDiagnostics();};
$('sampleDetails').ontoggle=renderDiagnostics;
$('quickRecord').onclick=$('recordButton').onclick=async()=>{
  if(!key||recordBusy||playback||loadingFlight||!meter)return;
  const report=text=>diag.open?message(text):notifyFlight(text,true);
  const stopping=meter.recording.active;
  recordBusy=true;updateRecorder();message();
  try{
    await post(stopping?'record/stop':'record/start');
    await refreshMeter();
    const r=meter?.recording;
    if(!r)throw Error();
    if(stopping){
      if(r.reason==='storage')report(resultText(r));
      else{
        message(resultText(r),true);
        if(diag.open)showPanel(true);else notifyFlight(resultText(r)+' · Open Saved flights to replay');
      }
    }else if(r.active){
      if(diag.open){
        showPanel(false);
        message('Recording started. Close this panel to return to your flight.',true);
      }else notifyFlight('Recording flight data on this PC · Shift+R to stop and save');
    }else report('The recording stopped. Check the connection and available disk space.');
  }catch{
    await refreshMeter();
    report(stopping?'Unable to verify the save. Check Saved flights and the local bridge.':
       'Unable to start recording. Check for fresh frames, write access and free disk space.');
  }finally{recordBusy=false;updateRecorder();}
};

function stampFor(file){
  const time=file.split('-')[1];
  const date=new Date(time.replace(/^(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)(\d\d)(\d{3})Z$/,'$1-$2-$3T$4:$5:$6.$7Z'));
  return date.toLocaleString(undefined,{dateStyle:'medium',timeStyle:'medium'});
}
async function listFlights(){
  const request=++listVersion,list=$('flightList');
  companion.history([]);
  list.replaceChildren();
  write('folderHint',key?fixture?'Simulator only · %TEMP%\\Starlemetry-simulator\\Flights':'%LOCALAPPDATA%\\Starlemetry\\Flights':
        'Open a Starlemetry .ndjson flight file. Playback stays on this device.');
  write('flightCount',key?'Finding flights…':'Offline replay');
  visible('flightList',!!key);
  syncLibraryControls();
  if(!key)return;
  try{
    const {flights}=await (await apiRead('flights',AbortSignal.timeout(6000))).json();
    if(request!==listVersion||!diag.open)return;
    write('flightCount',num(flights.length)+(flights.length===1?' saved flight':' saved flights'));
    companion.history(flights);
    for(const file of flights){
      const row=document.createElement('div'),about=document.createElement('div'),date=document.createElement('strong'),
        stats=document.createElement('small'),name=document.createElement('small'),button=document.createElement('button');
      row.className='flightRow';
      date.textContent=stampFor(file.file);
      const fields=[file.active?'Recording now':file.finish?clockText(file.durationMs):'Interrupted',file.active?'In use':file.finish?num(file.frames)+' frames':'Recovery available',
        sizeText(file.bytes)];
      if(file.finish==='limit')fields.push('File limit');
      if(fixture)fields.push('Simulator');
      if(file.legacy)fields.push('Downlink archive');
      stats.textContent=fields.join('  ·  ');name.textContent=file.file;
      about.append(date,stats,name);
      button.onclick=()=>openFlight(file.legacy?'legacy-'+file.file:file.file,null,button.dataset.disconnect==='yes');
      row.append(about,button);list.append(row);
    }
    syncLibraryControls();
  }catch{
    if(request===listVersion){
      write('flightCount','Library unavailable');visible('flightList',false);
      message('The local flight folder could not be read. Open a saved file directly.');
    }
  }
}
function syncLibraryControls(){
  const connected=online!=='off'&&online!=='closed',active=meter?.recording?.active;
  for(const button of $('flightList').querySelectorAll('button')){
    const label=connected?'Disconnect & replay':'Replay';
    if(button.textContent!==label)button.textContent=label;
    button.dataset.disconnect=connected?'yes':'no';
    button.disabled=!!(active||recordBusy||loadingFlight);
  }
  $('loadFlight').disabled=!!(active||connected||recordBusy||loadingFlight);
  write('fileHint',active?'Stop and save your recording before replaying a flight.':
    connected?'Replay disconnects the game stream. To open a separate file, disconnect from the game first.':
    'Replays run locally. Use Manage flights to remove saved recordings. Downlink archives stay read-only. Recordings include your route and ship data. Keep them private.');
}
$('loadFlight').onclick=()=>$('flightFile').click();
$('flightFile').onchange=()=>{
  const file=$('flightFile').files[0];
  $('flightFile').value='';
  if(file)openFlight(null,file,false);
};
let fileRequest=null;
async function openFlight(id,file,disconnect){
  if(loadingFlight||recordBusy||meter?.recording?.active)return;
  const request=fileRequest=new AbortController();
  loadingFlight=true;syncLibraryControls();updateRecorder();
  message('Reading flight…',true);
  try{
    if(file?.size>flightMaxBytes)invalidFlight();
    const input=file?file.stream():(await apiRead('flights/'+encodeURIComponent(id),request.signal)).body;
    const flight=await readFlight(input,index,n=>{
      request.signal.throwIfAborted();
      message('Reading flight · '+num(n)+' frames',true);
    });
    request.signal.throwIfAborted();
    if(online!=='off'&&online!=='closed'){
      if(!disconnect||meter?.recording?.active)throw Error('Disconnect before replay.');
      await post('disconnect');
      receive({status:'off'});
    }
    request.signal.throwIfAborted();
    resumeAfterDialog=false;diag.close();
    startReplay(flight);
  }catch(e){
    if(!request.signal.aborted)message(e.message.startsWith('Choose a valid')?e.message:'Could not open this flight. Check the file and the local connection.');
  }finally{
    loadingFlight=false;fileRequest=null;syncLibraryControls();updateRecorder();
  }
}
diag.addEventListener('close',()=>{
  fileRequest?.abort();
  if(playback&&resumeAfterDialog)setRunning(true);
  resumeAfterDialog=false;
  $('sampleDetails').open=false;write('sample','');
});
function replayMetrics(p,point){
  const first=p.points[p.at(p.position-2000)];
  const elapsed=p.position-first.t;
  return {received:point.count,ageMs:point.s.status==='online'?Math.floor(p.position-point.t):null,
    hz:elapsed>0&&point.s.status==='online'?1000*(point.count-first.count)/elapsed:0,
    gaps:point.gaps,interruptions:point.interruptions};
}
function startReplay(flight){
  flightFx.reset();
  if(playback)exitRecording();
  if(flytime!==null)film(false);
  meterVersion++;meter=null;manual=false;
  playback={...flight,position:0,cursor:-1,then:performance.now(),running:true,wasPlaying:playing};
  body.classList.add('reviewing');telemetryLabel();
  $('flightSpeed').value='1';
  $('seekFlight').max=String(flight.duration);
  replayMoments(flight);
  write('lengthFlight',clockText(flight.duration));visible('transport',true);
  seekRecording(0);setRunning(flight.duration>0);
  if(!flight.complete)notifyFlight('Recovered recording. Replay ends at the last complete sample.',true);
  else notifyFlight((flight.meta.source==='simulator'?'Simulator replay':'Flight replay')+' · '+num(flight.count)+' frames');
}
function setRunning(on){
  if(!playback)return;
  playback.running=on;playback.then=performance.now();
  pause(!on||!playback.wasPlaying);
  $('playFlight').setAttribute('aria-label',on?'Pause replay':'Play replay');
  $('transportMark').setAttribute('d',on?'M8 5v14M16 5v14':'M7 4l12 8-12 8z');
}
function toggleRecording(){
  if(!playback)return;
  if(playback.position>=playback.duration)seekRecording(0);
  setRunning(!playback.running);
}
function seekRecording(ms){
  const p=playback;
  if(!p)return;
  p.position=bounded(ms,0,p.duration);
  p.then=performance.now();p.cursor=-1;
  paintPlayback(true);
}
function paintPlayback(seek){
  const p=playback,cur=p.at(p.position);
  $('seekFlight').value=String(Math.floor(p.position));
  const elapsed=clockText(p.position);
  write('elapsedFlight',elapsed);
  writeAttr($('seekFlight'),'aria-valuetext',elapsed+' of '+clockText(p.duration));
  if(cur===p.cursor)return;
  const point=p.points[cur];
  // Rebuild the preceding 20 seconds when seeking or skipping samples. The
  // recorded flight director decisions were computed in order during loading.
  const rebuild=seek||cur>p.cursor+1;
  if(rebuild){
    if(seek){historyV.length=0;lastFlight=null;}
    const end=point.d.phase==='touchdown'?point.d.contact.t:point.t;
    const start=Math.max(p.at(end-20000),p.cursor+1);
    for(let i=start;i<cur;i++){
      const {s,t,d}=p.points[i];
      if(s.ship!==lastFlight||['align','quantum','standby','parked'].includes(d.phase))historyV.length=0;
      if(d.mode==='flight'||d.mode==='approach'){
        if(!valid(s.flight?.vsi))historyV.length=0;
        else if(!historyV.length||t-historyV.at(-1)[0]>=100)historyV.push([t,s.flight.vsi]);
      }
      lastFlight=s.ship;
    }
  }
  p.cursor=cur;
  dataFrame(point.s,point.t,point.d,rebuild,seek);
}
function tickRecording(now){
  const p=playback;
  if(!p.running)return;
  p.position=Math.min(p.duration,p.position+Math.max(0,now-p.then)*Number($('flightSpeed').value));
  p.then=now;
  paintPlayback(false);
  if(p.position>=p.duration)setRunning(false);
}
function exitRecording(){
  if(!playback)return;
  const resume=playback.wasPlaying;
  playback=null;resumeAfterDialog=false;
  mfdDisplay.observe({status:'off'});
  visible('transport',false);visible('recNotice',false);body.classList.remove('reviewing');
  for(const id of ['jumpEvent','eventLog','momentLinks','bookmarkLinks','flightTicks'])$(id).replaceChildren();
  visible('flightMoments',false);renderedLog=null;
  director.reset();manual=false;recent=null;lastFlight=null;historyV.length=0;
  pause(!resume);telemetryLabel();
  if(online==='off')choose(selected);
  else dataFrame({status:online},performance.now());
  refreshMeter();
}
$('playFlight').onclick=toggleRecording;
$('exitFlight').onclick=exitRecording;
$('seekFlight').oninput=e=>seekRecording(Number(e.target.value));
$('jumpEvent').onchange=e=>{
  if(e.target.value==='')return;
  reviewMoment(Number(e.target.value));e.target.value='';
};
setInterval(()=>{
  if(diag.open||(!playback&&key&&(online!=='off'||meter?.recording?.active))){
    refreshMeter();
  }
},500);
