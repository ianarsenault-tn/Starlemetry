// Presentation hints only. The live catalog and hold flags always come from the current game session.
const actionHints={
  v_invoke_ping:['Sensor ping','radar','Send a pulse to reveal nearby contacts. Choose a hold time to charge the ping.'],
  v_deploy_landing_system:['Landing gear','gear','Toggle the landing system. Check the reported gear position before touchdown.'],
  v_lights:['Exterior lights','light','Toggle the vehicle’s external lights.'],
  v_toggle_docking_request:['Request docking','radio','Send or cancel a docking request for your current target.'],
  v_lock_all_doors:['Lock doors','lock','Lock the vehicle’s doors to restrict entry.'],
  v_close_all_doors:['Close doors','door','Close the vehicle’s doors. Check that the entrances are clear.'],
  v_flightready:['Flight ready','flight','Prepare the vehicle’s systems for flight.'],
  v_ifcs_speed_limiter_toggle:['Speed limiter','speed','Toggle the flight computer’s speed limit.'],
  v_power_set_on:['Power on','power','Switch vehicle power on.'],
  v_power_set_off:['Power off','power','Turn off vehicle power. Check that you are safely parked first.'],
  v_lights_on:['Lights on','light','Turn on exterior lighting.'],
  v_lights_off:['Lights off','light','Turn off exterior lighting.'],
  v_unlock_all_doors:['Unlock doors','lock','Unlock the vehicle’s doors. Anyone nearby may be able to enter.'],
  v_open_all_doors:['Open doors','door','Open the vehicle’s doors. Check exterior conditions first.'],
  v_ifcs_cruise_mode_toggle:['Cruise mode','speed','Toggle cruise mode on the flight computer.'],
  v_ifcs_toggle_vector_decoupling:['Coupled flight','flight','Switch between coupled and decoupled flight.'],
  v_target_hail:['Hail target','radio','Open a comms request with the selected target.'],
  v_toggle_qdrive_engagement:['Quantum drive','drive','Toggle quantum drive engagement. Check your route first.'],
  v_toggle_mining_laser_type:['Mining mode','mining','Switch the active mining laser mode.'],
  v_salvage_toggle_gimbal_mode:['Salvage gimbal','salvage','Switch aiming modes for the salvage head.'],
  v_scanning_trigger_scan:['Scan target','scan','Scan the object in your sights.'],
  v_eject:['Eject','eject','Leave the vehicle by ejecting. This can cost you your ship.'],
  v_self_destruct:['Self-destruct','eject','This action can destroy the ship and endanger its crew.'],
  v_jettison_volatile_cargo:['Jettison cargo','eject','Release volatile cargo. Check your surroundings first.']
};
const practiceActions=[
  ['v_invoke_ping','Sensors',true],['v_deploy_landing_system','Flight'],['v_lights','Vehicle'],
  ['v_toggle_docking_request','Comms'],['v_lock_all_doors','Vehicle'],['v_close_all_doors','Vehicle'],
  ['v_flightready','Flight'],['v_ifcs_speed_limiter_toggle','Flight'],['v_power_set_on','Vehicle'],
  ['v_target_hail','Comms'],['v_toggle_mining_laser_type','Industry'],['v_salvage_toggle_gimbal_mode','Industry'],
  ['v_scanning_trigger_scan','Sensors'],['v_toggle_qdrive_engagement','Flight'],['v_eject','Flight',false,true]
].map(([name,category,holdable=false,guarded=false])=>({name,category,holdable,guarded}));

// All glyphs share a 24-unit grid, from the selection keys to the scope.
const actionPaths={
  radar:'M20 7a10 10 0 1 1-5-4.5M17 2l-5 10m5-3a6 6 0 1 1-8-2M11 12a1 1 0 1 0 2 0 1 1 0 1 0-2 0M7 17h.3M19 14h.3',
  gear:'M4 3h16M9 3v6l3 3 3-3V3M12 12v8M5 17a3 3 0 1 0 6 0 3 3 0 0 0-6 0M13 17a3 3 0 1 0 6 0 3 3 0 0 0-6 0',
  light:'M13 4q-4 8 0 16c12-1 12-15 0-16M9 5 2 8m6 2-6 3m6 2-6 3m7 1-4 2',
  lock:'M7 10V7a5 5 0 0 1 10 0v3M5 10h14v11H5zM12 14v3',
  door:'M3 21V6l3-3h12l3 3v15M12 4v16m-9 0h18M9 11v3m6-3v3',
  radio:'M9 18v-2a6 6 0 1 1 6 0v2M5 6a10 10 0 0 0 0 13M19 6a10 10 0 0 1 0 13M10 11a2 2 0 1 0 4 0 2 2 0 0 0-4 0m2 2v9',
  flight:'M12 2 2 19l10-4 10 4L12 2Zm-4 19 4-2 4 2M12 9v3',
  speed:'M3 18a10 10 0 1 1 18 0M6 18h12m-6-4 5-6M5 11l2 1m5-6v2m7 4-1 1',
  power:'M12 2v10M7 5a9 9 0 1 0 10 0',
  drive:'M12 2 3 15l9-4 9 4L12 2ZM5 18l7-3 7 3m-5 3-2-1-2 1',
  mining:'M2 17 8 9l7 3 5 9H5zM21 2l-9 9M18 2h4v4M7 2l1 4M2 6l3 2',
  salvage:'M5 3 2 9l6 8 4-2 4 2 6-8-3-6M8 6l4-3 4 3v5l-4 2-4-2zM9 19v3m6-3v3',
  scan:'M2 9V3h6m8 0h6v6M2 15v6h6m8 0h6v-6M3 12h18M7 9l5-3 5 3M7 15l5 3 5-3',
  eject:'M2 17h20v4H2zM3 14l9-11 9 11z',
  emote:'M9 5a3 3 0 1 0 6 0 3 3 0 1 0-6 0M3 7l9 5 9-5m-9 5v4l-5 6m5-6 5 6',
  generic:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5m-9 5v10'
};
function actionWords(value){
  return value.replace(/([a-z])([A-Z])/g,'$1 $2').replace(/[_./-]+/g,' ').trim()
    .replace(/^\w/,c=>c.toUpperCase()).replace(/\b(vtol|ifcs|eva|hud|scm|qt|atc|ui)\b/gi,c=>c.toUpperCase());
}
function describeAction(item){
  const id=item.name.toLowerCase(),group=actionWords(item.category||'Other')||'Other';
  const [title,kind,help]=Object.hasOwn(actionHints,id)?actionHints[id]:[];
  const icon=kind||Object.keys(actionPaths).find(word=>id.includes(word))||
    (/hail|comms/.test(id)?'radio':/ifcs|vtol/.test(id)?'flight':'generic');
  return {...item,group,icon,title:title||actionWords(item.name.replace(/^(v|vehicle|player)_/i,''))||item.name,
    help:help||'Available through the game’s '+group+' controls. Check the action ID and your current mode before sending.'};
}
function actionReading(name,s){
  const f=s?.flight||{},x=s?.systems||{},v=vehicleReadings(s,null,true);
  const on=b=>b==null?'—':b?'On':'Off';
  switch(name){
    case 'v_deploy_landing_system':return 'Gear · '+(['—','Up','Deploying','Down','Retracting'][f.gear]||'—');
    case 'v_lights':case 'v_lights_on':case 'v_lights_off':return 'Lights · '+v.lights;
    case 'v_lock_all_doors':case 'v_unlock_all_doors':return 'Locks · '+v.locks;
    case 'v_open_all_doors':case 'v_close_all_doors':return 'Doors · '+v.doors;
    case 'v_ifcs_speed_limiter_toggle':return 'Limiter · '+on(f.limiter);
    case 'v_ifcs_cruise_mode_toggle':return 'Cruise · '+on(f.cruise);
    case 'v_ifcs_toggle_vector_decoupling':return 'Coupled · '+on(f.coupled);
    case 'v_invoke_ping':case 'v_scanning_trigger_scan':return 'Mode · '+v.activity;
    case 'v_toggle_qdrive_engagement':return 'Spooled · '+on(x.spooled);
    default:return s?.seated?'In vehicle':'On foot / EVA';
  }
}

function setupActionDeck(){
  const panel=$('actionDeck'),grid=$('actionGrid'),search=$('actionSearch'),category=$('actionCategory');
  const press=$('actionPress'),hold=$('actionHold'),star=$('actionStar'),link=$('actionLink');
  const dial=$('actionDial'),guard=$('actionGuard'),progress=$('actionProgress');
  const setup='Check that Game Telemetry Actions is set to Yes. Return to play and check again.';
  const messages={
    disabled:setup,empty:'No actions available. '+setup,auth:'Reconnect with your current game passphrase.',
    unsupported:'This game build does not expose telemetry actions.',offline:'Connect locally and return to your character with the game menu closed.',
    locked:'Controls locked. Unlock again to load the current actions.',timeout:'No reply. Check your game before trying again.',
    hold:'The game does not allow that hold. Choose a tap.',
    limited:'Rate limited. Wait before pressing again.',inactive:'Unavailable in this seat or mode.',
    filtered:'Blocked by the game in your current state.',unknown:'Unknown action. Lock and unlock to refresh the list.',
    confirm:'This action requires confirmation.',failed:'The game could not perform this action.',
    unconfirmed:'No confirmation. Check the game before pressing again.',unavailable:'Game link unavailable. Check your connection.'
  };
  let ticket=null,rows=[],chosen=null,onlyPins=false,pins=[],pending=false,loading=false,revision=0;
  let practice=false,context=null;
  let seat=null,frame=null,freshAt=0,warnTimer,holdTimer,watch,pinBusy=false;
  const tickPath=Array.from({length:96},(_,i)=>{
    const a=Math.PI*i/48,point=r=>(r*Math.cos(a)).toFixed(2)+' '+(r*Math.sin(a)).toFixed(2);
    return 'M'+point(i%8===0?117:i%4===0?112:108)+'L'+point(103);
  }).join('');
  $('actionTicks').setAttribute('d',tickPath);
  const session=s=>s?.status==='online'&&s.game===3&&!s.menuOpen&&s.role!=null
    ?JSON.stringify([s.shipClass,s.role,s.locomotion]):null;
  const available=()=>key&&!playback&&online==='online'&&!document.hidden&&
    session(frame)&&performance.now()-freshAt<=2000;
  function currentContext(){
    if(playback)return 'replay';
    if(!key||online==='closed')return 'launcher';
    if(document.hidden)return 'hidden';
    if(online!=='online')return online;
    if(performance.now()-freshAt>2000)return 'stale';
    if(frame?.menuOpen)return 'menu';
    return session(frame)||'character';
  }
  const duration=()=>Number(hold.value);
  const timing=()=>duration()?(duration()/1000).toFixed(1)+' s':'Tap';
  function note(text=''){
    write('actionNotice',text);visible('actionNotice',!!text);
  }
  function feedback(text,error=false){
    $('actionResponse').classList.toggle('adError',error);
    write('actionResponse',text);
  }
  async function post(path,payload={}){
    const response=await fetch('/api/actions/'+path,{method:'POST',keepalive:path==='lock',
      headers:{'X-Starlemetry':key,'Content-Type':'application/json'},body:JSON.stringify(payload)});
    if(!response.ok)throw Error('Action service unavailable');
    return response.status===204?null:response.json();
  }
  function observe(s){
    const restarted=s.status==='online'&&frame?.status==='online'&&Number(s.seq)<Number(frame.seq);
    if(s.status!=='online'||s.seq!==frame?.seq)freshAt=performance.now();
    frame=s;
    if(!panel.open||practice)return;
    const current=session(s);
    if(restarted||!current||current!==context){
      // receive() updates the connection status immediately after observe().
      queueMicrotask(()=>syncContext(restarted));
    }else if(chosen)write('actionReading',actionReading(chosen.name,s));
  }
  function cancelGuard(){
    clearTimeout(warnTimer);
    guard.hidden=true;
    press.hidden=false;
    hold.disabled=false;
  }
  function setMode(){
    const ready=!practice&&rows.length>0&&!loading;
    const connect=!practice&&!ready&&!loading&&needsConnection();
    visible('actionControls',practice||ready);
    visible('actionSetup',!practice&&!ready);
    visible('actionPractice',!practice);
    panel.classList.toggle('adLinked',!!ticket);
    panel.classList.toggle('adReady',ready&&!ticket);
    write('actionMode',practice?'Practice':ticket?(fixture?'Simulator':'Live'):'Locked');
    write('actionLinkText',practice?'Live controls':loading?'Checking…':ticket?'Lock deck':connect?'Connect locally':
      ready?(fixture?'Link simulator':'Unlock live'):'Check again');
    link.disabled=loading||!!playback;
    link.title=ticket?'Stop sending game commands':link.textContent;
  }
  function needsConnection(){return ['off','auth','error','version','waiting'].includes(context);}
  function revoke(){
    revision++;
    if(ticket)post('lock',{ticket}).catch(()=>{});
    ticket=seat=null;
    pending=loading=false;
    clearTimeout(holdTimer);
    cancelGuard();
  }
  function rehearse(){
    revoke();practice=true;load(practiceActions);
    note(playback?'Only Practice is available during replay. Exit replay to use live controls.':'');
  }
  function showSetup(title,detail,reason=''){
    write('actionStage',title);write('actionDetail',detail);
    load([]);note(reason);
  }
  function blocked(reason){
    revoke();
    showSetup('Live controls locked','Check the steps below, then choose Check again.',reason);
  }
  function syncContext(force=false){
    if(!panel.open||practice)return;
    const next=currentContext();
    if(!force&&context===next)return;
    revoke();context=next;
    if(playback){rehearse();return}
    if(available()){discover(false);return}
    const steps={
      launcher:['Open Starlemetry.exe','Start the Windows launcher and use the tab it opens to connect to the game.'],
      off:['Connect to Star Citizen','Choose Connect locally to use the game’s action list.'],
      menu:['Close the game menu','Return to your character. The deck will check for controls automatically.'],
      character:['Waiting for your character','Enter the game and return to your character to see available controls.'],
      hidden:['Controls locked','Return to this tab to check the connection.']
    };
    const [title,detail]=steps[next]||[statusText[next]||'Waiting for telemetry',guidance[next]||messages.offline];
    showSetup(title,detail);
  }
  async function discover(unlock){
    const call=++revision;
    cancelGuard();
    seat=session(frame);loading=true;
    note();press.disabled=true;
    if(unlock){
      // Keep the existing grid still while rechecking the allowlist.
      link.disabled=true;write('actionLinkText','Unlocking…');
    }else showSetup('Checking available actions…','Reading the game’s controls for this session.');
    let result;
    try{result=await post(unlock?'list':'catalog')}catch{result={status:'unavailable'}}
    if(call!==revision||!panel.open||!available()||seat!==session(frame)){
      if(result.ticket)post('lock',{ticket:result.ticket}).catch(()=>{});
      if(call===revision&&panel.open)syncContext(true);
      return;
    }
    if((unlock&&!result.ticket)||!result.actions?.length||result.status!=='ready'){
      blocked(messages[result.status]||messages.unavailable);return;
    }
    loading=false;
    ticket=unlock?result.ticket:null;
    // Always require a new selection before a real command.
    load(result.actions,unlock);
  }
  function changeLink(event){
    if(!event.isTrusted||event.detail>1||loading)return;
    if(practice){practice=false;syncContext(true);return}
    if(ticket){
      revoke();
      seat=session(frame);
      setMode();select(null);note();
      return;
    }
    if(context!==currentContext()){syncContext(true);return}
    if(needsConnection()){$('signal').click();return}
    if(available()&&rows.length)discover(true);
    else syncContext(true);
  }
  async function restorePins(){
    const list=key?await (await fetch('/api/action-pins',{headers:{'X-Starlemetry':key}})).json()
                  :JSON.parse(localStorage.getItem('starlemetry-action-pins')||'[]');
    if(Array.isArray(list))pins=list.filter(v=>typeof v==='string').slice(0,9);
  }
  async function pin(name){
    if(pinBusy)return;
    const remove=pins.includes(name);
    if(!remove&&pins.length>=9){note('Nine favorites saved. Remove a star in Favorites to make room.');return}
    const updated=remove?pins.filter(v=>v!==name):[...pins,name];
    pinBusy=true;
    try{
      const body=JSON.stringify(updated);
      if(key){
        const response=await fetch('/api/action-pins',{method:'POST',headers:{'Content-Type':'application/json','X-Starlemetry':key},body});
        if(!response.ok)throw Error('Save failed');
      }else localStorage.setItem('starlemetry-action-pins',body);
      pins=updated;
      if(panel.open){note();render();starState()}
    }catch{note('Could not save favorites on this device.')}
    finally{pinBusy=false}
  }
  function starState(){
    const on=pins.includes(chosen?.name);
    star.setAttribute('aria-pressed',String(on));
    star.title=on?'Remove from favorites':'Add to favorites';
  }
  function filter(favorites){
    onlyPins=favorites;category.value='';search.value='';grid.scrollTop=0;render();
  }
  function load(items,requireChoice=false){
    rows=items.map(describeAction);
    const groups=[...new Set(rows.map(r=>r.group))].sort((a,b)=>a.localeCompare(b));
    category.replaceChildren(new Option('All categories',''),...groups.map(g=>new Option(g,g)));
    setMode();
    chosen=null;
    filter(false);
    if(requireChoice)select(null);
  }
  function makeTile(row){
    const b=document.createElement('button');
    b.className='adTile';b.dataset.action=row.name;
    b.setAttribute('aria-pressed',String(row===chosen));
    b.title=row.name;
    // Only local paths enter SVG markup. All game-provided strings are inserted as text.
    b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+actionPaths[row.icon]+'"/></svg><span></span><strong></strong><small></small>';
    b.querySelector('span').textContent=(pins.includes(row.name)?'★ ':'')+(row.guarded?'Confirm':row.holdable?'Hold / tap':'');
    b.querySelector('strong').textContent=row.title;
    b.querySelector('small').textContent=row.group;
    if(row.guarded)b.classList.add('adCaution');
    b.onclick=()=>select(row);
    return b;
  }
  function render(){
    cancelGuard();
    const query=search.value.toLowerCase().trim().split(/\s+/);
    const results=rows.filter(r=>(!onlyPins||pins.includes(r.name))&&(!category.value||category.value===r.group)&&
      query.every(word=>(r.title+' '+r.group+' '+r.name).toLowerCase().includes(word)));
    if(onlyPins)results.sort((a,b)=>pins.indexOf(a.name)-pins.indexOf(b.name));
    const missing=pins.filter(name=>!rows.some(r=>r.name===name));
    visible('actionMissing',onlyPins&&missing.length>0);
    $('actionMissing').querySelector('div').replaceChildren(...missing.map(name=>{
      const b=document.createElement('button');
      b.textContent='Remove · '+name;b.onclick=()=>pin(name);return b;
    }));
    $('actionAll').setAttribute('aria-pressed',String(!onlyPins));
    $('actionPinned').setAttribute('aria-pressed',String(onlyPins));
    write('actionTotal',rows.length);write('actionCount',pins.length);
    write('actionResults',results.length+' shown');
    grid.replaceChildren(...results.map(makeTile));
    visible('actionEmpty',!results.length);grid.hidden=!results.length;
    write('emptyActionsText',onlyPins&&!pins.length?'Select an action and use the star to save it here.':'No matching actions in this list.');
    if(!results.includes(chosen))select(ticket?null:results[0]);
  }
  function select(row){
    cancelGuard();
    chosen=row||null;
    for(const b of grid.children)b.setAttribute('aria-pressed',String(b.dataset.action===chosen?.name));
    hold.value='0';hold.hidden=!row?.holdable;
    star.hidden=!row;starState();
    write('actionGroup',row?.group||'Standby');
    write('actionName',row?.title||'Select an action');
    write('actionId',row?.name||'');
    const help=row?.name==='v_invoke_ping'&&!row.holdable?'Send a pulse to reveal nearby contacts.':row?.help;
    write('actionHelp',help||(practice?'Choose a tile to practice a command.':'Choose a control from the game’s list. Selecting a tile never sends a command.'));
    write('actionReading',practice?'Local only':row?actionReading(row.name,frame):'Connected');
    $('actionVector').setAttribute('d',actionPaths[row?.icon||'generic']);
    dial.classList.toggle('adDanger',!!row?.guarded);
    dial.classList.remove('adFlash','adEnter','adTimed');
    void dial.getBoundingClientRect();
    dial.classList.add('adEnter');
    updatePress();
    feedback(practice?'Practice only. Nothing is sent to the game.':ticket?'One press sends one request.':
      'These controls come from the game. Unlock to send a command.');
  }
  function updatePress(){
    write('actionDuration',!chosen?'':chosen.holdable?(duration()?'Hold · '+timing():'Tap / hold'):'Tap only');
    hold.setAttribute('aria-valuetext',timing());
    hold.style.setProperty('--hold',duration()/100+'%');
    progress.style.strokeDashoffset=String(100-duration()/100);
    press.disabled=(!practice&&!ticket)||!chosen||pending||loading;
    press.classList.toggle('adRisk',!!chosen?.guarded);
    write('actionPressText',pending?'In progress…':!practice&&!ticket?'Controls locked':!chosen?'Awaiting selection':chosen.guarded?'Review action':
      ticket?(fixture?'Send to simulator':'Send to game'):'Try action');
  }

  async function send(event,confirmed){
    if(!event.isTrusted||event.detail>1||!panel.open||pending||loading||!chosen||document.hidden)return;
    if(!practice&&!ticket)return;
    if(ticket&&(!available()||session(frame)!==seat)){syncContext(true);return}
    if(chosen.guarded&&!confirmed){
      guard.hidden=false;press.hidden=true;hold.disabled=true;
      write('actionWarning',(ticket&&!fixture?'Send to Star Citizen':'Simulate')+' · '+chosen.title+'?');
      $('actionCancel').focus();
      warnTimer=setTimeout(cancelGuard,8000);
      return;
    }
    if(confirmed&&(!chosen.guarded||guard.hidden))return;
    cancelGuard();
    const call=revision,item=chosen,ms=duration(),label=item.title+' · '+timing(),start=performance.now();
    pending=true;updatePress();
    dial.style.setProperty('--adTime',(ms||760)+'ms');
    dial.classList.remove('adFlash','adTimed');
    void dial.getBoundingClientRect();
    dial.classList.add('adFlash');
    dial.classList.toggle('adTimed',!!ms);
    let result='simulated';
    if(ticket){
      feedback('Sending · '+item.title);
      try{result=(await post('trigger',{ticket,name:item.name,holdMs:ms,confirmed})).status}
      catch{result='unconfirmed'}
    }
    if(revision!==call||!panel.open)return;
    if(['locked','offline','disabled','auth','unsupported','unavailable','timeout','unconfirmed'].includes(result)){
      blocked(messages[result]);return;
    }
    const ok=result==='accepted'||result==='simulated';
    if(!ok)dial.classList.remove('adFlash','adTimed');
    feedback(ok?(ticket?'Accepted · ':'Simulated · ')+label:messages[result]||messages.unconfirmed,!ok);
    holdTimer=setTimeout(()=>{
      pending=false;updatePress();
    },Math.max(0,(ok?Math.max(400,ms):400)-(performance.now()-start)));
  }
  function open(){
    if(panel.open)return;
    panel.showModal();practice=false;syncContext(true);
    if(!link.disabled)link.focus({preventScroll:true});
    panel.scrollTop=0;
    watch=setInterval(syncContext,400);
  }
  link.onclick=changeLink;
  $('actionPractice').onclick=rehearse;
  press.onclick=e=>send(e,false);
  $('actionConfirm').onclick=e=>send(e,true);
  $('actionCancel').onclick=()=>{cancelGuard();press.focus()};
  panel.addEventListener('keydown',e=>{
    if(e.repeat&&(e.key==='Enter'||e.key===' ' )&&e.target.tagName==='BUTTON')e.preventDefault();
  });
  panel.addEventListener('cancel',e=>{if(!guard.hidden){e.preventDefault();cancelGuard();press.focus()}});
  panel.addEventListener('close',()=>{clearInterval(watch);revoke()});
  function suspend(){
    if(panel.open&&!practice){revoke();context=null;showSetup('Controls locked','Return to this tab to check the connection.')}
    else cancelGuard();
  }
  document.addEventListener('visibilitychange',()=>{if(document.hidden)suspend()});
  window.addEventListener('pagehide',suspend);
  $('openActions').onclick=open;
  $('actionAll').onclick=$('resetActions').onclick=()=>filter(false);
  $('actionPinned').onclick=()=>filter(true);
  search.oninput=category.onchange=()=>{grid.scrollTop=0;render()};
  star.onclick=()=>{if(chosen)pin(chosen.name)};
  hold.oninput=()=>{cancelGuard();updatePress()};
  pinBusy=true;
  restorePins().catch(()=>{}).finally(()=>{pinBusy=false;if(panel.open){render();starState()}});
  return {open,observe};
}
