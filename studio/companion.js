// Dashboard-only tools. Keep file and device queries off the frame path.
function setupCompanion(){
  const panel=$('assistPanel'),prefs=$('preferences'),options=$('assistOptions');
  let settings={},busy=false,watch,serial=0,phone=null,storage=null;
  const fields=['autoRecord','budgetMiB','fuel','shields','gear','hull','streamer','suggestPages','miningHints'];
  const state=(id,label,good)=>{
    const node=$(id);
    node.querySelector('b').textContent=label;
    node.dataset.status=good?'ok':'idle';
  };
  function readiness(){
    const rec=meter?.recording,live=!playback&&online==='online'&&meter?.ageMs!=null&&meter.ageMs<2000;
    const paired=phone?.session?.device,allowed=phone?.session?.controls;
    state('checkGame',playback?'Replay':live?(meter.hz+' Hz · Live'):online==='online'?'Waiting for data':'Connect to game',live);
    state('checkPhone',paired?'Connected':phone?.session?'Waiting for device':phone?.remembered?'Resume sharing':phone?'Pair a device':'Checking…',!!paired);
    state('checkControls',!paired?'Device offline':allowed?'Allowed on PC':'View only',paired&&allowed);
    const full=storage&&storage.used>=settings.budgetMiB*1048576-33280;
    const issue=rec?.reason==='storage'||storage?.used===-1||(storage?.free!=null&&storage.free<1048576);
    state('checkRecorder',rec?.active?(rec.automatic?'Auto · Recording':'Recording'):issue?'Check storage':
      settings.autoRecord&&full?'Budget reached':!live?'Waiting for data':settings.autoRecord?'Auto enabled':'Ready · Manual',!issue&&live&&!full);
    write('assistHint',issue?'Check free space and access to your Flights folder.':settings.autoRecord&&full?
      'Raise the budget or use Saved flights to remove older recordings.':playback?'Exit replay to resume live instruments.':
      !live?'Enable Game Telemetry with Local Only access, then connect on this PC.':
      paired&&allowed?'For live buttons, enable Game Telemetry Actions in game and unlock on your display.':
      paired?'Select Phone controls to manage permissions.':'Ready to fly. A paired display is optional.');
  }
  async function check(){
    const call=++serial;
    try{
      const device=await (await apiRead('touch',AbortSignal.timeout(3000))).json();
      if(call!==serial||!panel.open)return;
      // Discard invitation and transport details.
      phone={remembered:device.remembered,session:device.session&&{
        device:!!device.session.device,controls:device.session.controls}};
    }catch{if(call===serial)phone=null}
    if(panel.open&&call===serial){readiness();watch=setTimeout(check,2000)}
  }
  function apply(value){
    settings=value;
    for(const id of fields){
      if(id==='budgetMiB')$(id).value=String(value[id]);
      else $(id).checked=value[id];
    }
    body.classList.toggle('streamer',value.streamer);
    for(const button of document.querySelectorAll('.viewBar [data-screen=map]')){
      button.setAttribute('aria-disabled',String(value.streamer));
      button.title=value.streamer?'Turn off streamer mode in Flight assistant to use the star map':'Star map (M)';
    }
    body.classList.toggle('manualPages',!value.suggestPages);
    body.classList.toggle('manualMining',!value.miningHints);
    write('assistSummary',value.streamer?'Streamer mode on':value.autoRecord?'Auto recording · '+value.budgetMiB+' MiB':'Readiness, recording, voice & privacy');

  }
  async function load(){
    try{
      const result=await mapRequest('companion');
      apply(result);options.disabled=false;
    }catch{write('assistResult','Could not load preferences. Reopen to try again.')}
  }
  visible('openAssist',!!key);
  if(key)load();
  $('openAssist').onclick=()=>{
    panel.showModal();panel.scrollTop=0;write('assistResult','');readiness();check();updateVoices();
    if(options.disabled&&!busy)load()
    write('assistVoice',localVoice?'Local English voice · Gear warning below 150 m during descent.':
      'No local English voice available. A warning tone will play instead.');
    apiRead('record/storage',AbortSignal.timeout(4000)).then(r=>r.json()).then(x=>{
      storage=x;if(panel.open)readiness();
    }).catch(()=>{storage=null});
  };
  panel.querySelector('.close').onclick=()=>panel.close();
  panel.onclose=()=>{clearTimeout(watch);serial++;phone=null;storage=null};
  function openNext(action){
    panel.close();prefs.close();action();
  }
  $('checkGame').onclick=()=>openNext(()=>$('signal').click());
  $('checkRecorder').onclick=()=>openNext(()=>openDiagnostics(true));
  $('checkControls').onclick=$('checkPhone').onclick=()=>{
    if(settings.streamer){write('assistResult','Turn off streamer mode before managing pairing.');return;}
    openNext(()=>$('openTouch').click());
  };
  options.onchange=async e=>{
    const field=e.target.id;
    if(busy||!fields.includes(field))return;
    const value=field==='budgetMiB'?Number(e.target.value):e.target.checked;
    if(value&&['gear','fuel','shields','hull'].includes(field))enableAudio();
    busy=true;options.disabled=true;
    try{
      apply(await mapRequest('companion',{...settings,[field]:value}));
      write('assistResult','Saved on this PC.');readiness();
    }catch{apply(settings);write('assistResult','Could not save changes. Check this PC and try again.')}
    finally{options.disabled=false;busy=false}
  };

  function say(text){
    if(!localVoice||!window.speechSynthesis){
      if(!audioBus)enableAudio();playCue(10);return;
    }
    if(speechSynthesis.speaking)return;
    const speech=new SpeechSynthesisUtterance(text);
    speech.voice=localVoice;speech.rate=1.06;speech.volume=.86;
    speechSynthesis.speak(speech);
  }
  $('assistTest').onclick=()=>{enableAudio();say('Landing gear up')};
  let craft=null,last=-Infinity;
  const latched=new Set();
  function warn(id,low,clear,text,now){
    if(clear)latched.delete(id);
    if(!settings[id]||!low||latched.has(id)||now-last<5000||window.speechSynthesis?.speaking)return;
    latched.add(id);last=now;say(text);
  }
  function observe(s,d,now){
    if(!settings.gear&&!settings.hull&&!settings.fuel&&!settings.shields){craft=null;return}
    if(s.status!=='online'||s.game!==3||!s.seated||s.role!==1||playback){craft=null;return}
    if(s.menuOpen)return;
    const f=s.flight||{},x=s.systems||{},id=s.shipClass||s.ship;
    if(craft!==id){latched.clear();craft=id}
    const height=radarOf(f);
    warn('gear',s.vehicleType===1&&d.mode==='approach'&&f.landed===false&&[1,4].includes(f.gear)&&
      valid(height)&&height>=0&&height<150&&f.vsi<-.5,f.gear===3||f.landed||height>210,'Landing gear up',now);
    warn('hull',valid(x.health)&&x.health<.5,x.health>.57,'Hull below fifty percent',now);
    warn('shields',valid(x.shield)&&x.shield<.25&&x.power?.shields!==false&&!f.landed,x.shield>.35,'Shields low',now);
    const lowH=valid(f.h2)&&f.h2<.15,lowQ=valid(f.qfuel)&&f.qfuel<.15;
    warn('fuel',lowH||lowQ,(f.h2>.2||!valid(f.h2))&&(f.qfuel>.2||!valid(f.qfuel)),lowH?'Hydrogen fuel low':'Quantum fuel low',now);
  }
  return {observe,journal:setupJournal(),history:setupHistory()};
}

function setupJournal(){
  const panel=$('journalPanel'),note=$('journalNote'),save=$('noteSave'),clear=$('noteClear');
  let entries=[],place,dir,go,current,busy=false,version=0;
  const changed=()=>note.value!==(current?.note||'');
  function update(){
    write('noteLength',note.value.length+' / 1200');
    save.disabled=busy||!changed()||!note.value.trim();
    clear.hidden=!current;clear.disabled=busy;
    note.disabled=busy;clear.textContent='Delete note';
  }
  function select(n){
    place=n;current=entries.find(e=>e.id===n.id);
    write('journalPlace',n.name+' · '+n.context);note.value=current?.note||'';
    write('noteResult','');update();
  }
  function list(){
    const query=$('noteSearch').value.toLowerCase().trim(),rows=[];
    for(const entry of entries){
      const n=dir.byId.get(entry.id);
      if(!n||!(n.name+' '+n.context+' '+entry.note).toLowerCase().includes(query))continue;
      const row=document.createElement('button'),name=document.createElement('b'),text=document.createElement('small');
      name.textContent=n.name+' · '+new Date(entry.updated).toLocaleDateString();
      text.textContent=entry.note;row.append(name,text);
      row.onclick=()=>{
        if(busy)return;
        if(changed()){write('noteResult','Save or discard your edits before switching places.');return;}
        go(n);select(n);panel.scrollTop=0;note.focus();
      };
      rows.push(row);
    }
    $('noteList').replaceChildren(...(rows.length?rows:[query?'No matching discoveries.':'Your saved notes will appear here.']));
  }
  async function persist(remove){
    if(busy)return;
    if(remove&&clear.textContent!=='Confirm delete'){clear.textContent='Confirm delete';return;}
    busy=true;update();
    try{
      entries=await mapRequest('journal',{id:place.id,note:remove?'':note.value.trim(),expected:current?.updated??null});
      select(place);list();write('noteResult',remove?'Deleted.':'Saved on this PC.');
    }catch(e){
      write('noteResult',e.status===409?'Note changed elsewhere. Copy your draft and reopen.':
        e.status===422?'Journal full. Remove a note to add another.':'Could not save. Your draft is still here.');
    }finally{busy=false;update()}
  }
  save.onclick=()=>persist(false);clear.onclick=()=>persist(true);
  note.oninput=()=>{update();write('noteResult','')};
  $('noteSearch').oninput=list;
  function close(){
    if(busy)return;
    if(changed()&&!confirm('Discard unsaved edits to this note?'))return;
    version++;panel.close();
  }
  panel.oncancel=e=>{e.preventDefault();close()};
  panel.querySelector('.close').onclick=close;
  panel.onkeydown=e=>e.stopPropagation();
  return async(directory,pick,visit)=>{
    if(!pick.canPlan||panel.open)return;
    const call=++version;
    dir=directory;go=visit;entries=[];$('noteSearch').value='';
    select(pick);note.disabled=true;$('noteList').replaceChildren();
    panel.showModal();panel.scrollTop=0;
    try{
      const data=await mapRequest('journal');
      if(version!==call)return;
      entries=data;select(pick);list();note.focus();
    }catch{write('noteResult','Cannot load journal. Reopen to try again.')}
  };
}

function setupHistory(){
  const popup=$('historyPanel'),start=$('historyOpen'),compare=$('compareFlights'),choices=$('historyChoices');
  let files=[],controller;
  popup.querySelector('.close').onclick=()=>popup.close();
  popup.onclose=()=>{controller?.abort();controller=null;choices.replaceChildren();$('historyTable').replaceChildren()};
  function chosen(){return [...choices.querySelectorAll('input:checked')].map(el=>files[el.value])}
  choices.onchange=()=>{
    const n=chosen().length;
    for(const el of choices.querySelectorAll('input'))el.disabled=!el.checked&&n>=6;
    compare.disabled=!n;
    compare.textContent='Compare selected · '+n;
  };
  function table(flights){
    const table=document.createElement('table');
    const row=(header,values)=>{
      const tr=table.insertRow();
      for(const value of values){
        const c=document.createElement(header?'th':'td');c.textContent=value;tr.append(c);
      }
    };
    row(true,['Flight','Duration','Landings','H₂ used','QT used','Shield loss in combat','Hull loss in combat']);
    const pts=v=>Number.isFinite(v)?(100*v).toFixed(1):'—';
    for(const {file,time,stats} of flights)row(false,[stampFor(file.file),clockText(time),stats.landings,
      pts(stats.h2),pts(stats.qfuel),pts(stats.combatShields),pts(stats.combatHealth)]);
    $('historyTable').replaceChildren(table);
  }
  compare.onclick=async()=>{
    controller?.abort();
    const request=controller=new AbortController(),selected=chosen(),rows=[];
    compare.disabled=true;choices.inert=true;popup.scrollTop=0;
    $('historyTable').replaceChildren();
    for(const [i,file] of selected.entries()){
      if(request.signal.aborted)return;
      write('historyStatus','Reviewing flight '+(i+1)+' of '+selected.length+'…');
      try{
        const response=await apiRead('flights/'+(file.legacy?'legacy-':'')+file.file,request.signal);
        const f=await readFlight(response.body,index,()=>request.signal.throwIfAborted(),true);
        if(f.complete)rows.push({file,time:f.duration,stats:f.events.stats});
      }catch{ /* A removed or damaged recording must not invalidate the rest. */ }
    }
    if(request.signal.aborted)return;
    if(rows.length)table(rows);
    write('historyStatus',rows.length+' of '+selected.length+' flights compared'+(rows.length<selected.length?' · Some recordings could not be read.':''));
    choices.inert=false;compare.disabled=false;
  };
  start.onclick=()=>{
    choices.inert=false;
    choices.replaceChildren(...files.map((file,i)=>{
      const label=document.createElement('label'),input=document.createElement('input');
      input.type='checkbox';input.value=i;input.checked=i<3;
      label.append(stampFor(file.file)+' · '+clockText(file.durationMs),input);
      return label;
    }));
    choices.onchange();popup.showModal();compare.click();
  };
  const manage=setupFlightCleanup();
  return rows=>{
    manage(rows);
    files=rows.filter(f=>f.finish&&f.frames>0);
    start.hidden=!files.length;
  };
}

function setupFlightCleanup(){
  const panel=$('cleanupPanel'),ask=$('confirmCleanup'),open=$('manageFlights'),list=$('cleanupList'),
    selected=$('removeSelected'),all=$('removeAll'),confirmButton=$('confirmRemove');
  let available=[],snapshot=[],pending=[],busy=false;
  const sum=items=>sizeText(items.reduce((n,f)=>n+f.bytes,0));
  const chosen=()=>Array.from(list.querySelectorAll('input:checked'),input=>snapshot[input.value]);
  const update=()=>{
    const items=chosen();
    selected.disabled=!items.length||busy;
    all.disabled=busy||!snapshot.length;
    write('cleanupStatus',items.length?items.length+' selected · '+sum(items):snapshot.length+' saved · '+sum(snapshot));
  };
  function render(){
    list.replaceChildren(...snapshot.map((f,i)=>{
      const label=document.createElement('label'),description=document.createElement('div'),
        text=document.createElement('small'),input=document.createElement('input');
      input.type='checkbox';input.value=i;
      text.textContent=(f.finish?clockText(f.durationMs):'Interrupted')+' · '+sizeText(f.bytes);
      description.append(stampFor(f.file),text);label.append(description,input);return label;
    }));
    update();
  }
  open.onclick=()=>{snapshot=available.slice();render();panel.showModal();list.scrollTop=0};
  list.onchange=update;
  panel.querySelector('.close').onclick=()=>{if(!busy)panel.close()};
  panel.oncancel=e=>{if(busy)e.preventDefault()};
  panel.onclose=()=>{list.replaceChildren();snapshot=[];pending=[]};
  function review(every){
    if(busy)return;
    pending=every?snapshot.slice():chosen();
    if(!pending.length)return;
    write('removalTitle',every?'Delete all saved flights?':'Delete selected flights?');
    write('removalDetail',pending.length+(pending.length===1?' recording':' recordings')+' · '+sum(pending));
    ask.showModal();$('keepFlights').focus();
  }
  selected.onclick=()=>review(false);all.onclick=()=>review(true);
  $('keepFlights').onclick=()=>ask.close();
  confirmButton.onclick=async()=>{
    if(busy||!ask.open||!pending.length)return;
    busy=true;ask.close();list.inert=true;update();
    let count=0,failed=false;
    write('cleanupStatus','Removing saved recordings…');
    try{
      for(let i=0;i<pending.length;i+=128){
        const batch=pending.slice(i,i+128).map(({file,bytes,revision})=>({file,bytes,revision}));
        count+=(await mapRequest('flights/remove',batch)).removed;
      }
    }catch{failed=true}
    available=[];await listFlights();
    snapshot=available.slice();list.inert=false;busy=false;render();
    write('cleanupStatus',failed?'Could not verify removal. Refresh Saved flights.':
      count+' of '+pending.length+' deleted.'+(count<pending.length?' Busy, changed or missing files were skipped.':''));
    pending=[];
  };
  return rows=>{
    available=rows.filter(f=>!f.legacy&&!f.active&&f.revision);
    open.hidden=!available.length;
  };
}
