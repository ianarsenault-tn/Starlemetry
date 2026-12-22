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
  let resultTimer;
  function feedback(text,error=false,success=false){
    clearTimeout(resultTimer);
    $('actionResponse').dataset.tone=success?'accepted':'';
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
    clearTimeout(resultTimer);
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
    instructions();
  }
  function instructions(){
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
    feedback(ok?(ticket?'Accepted · ':'Simulated · ')+label:messages[result]||messages.unconfirmed,!ok,ok);
    if(ok)resultTimer=setTimeout(instructions,Math.max(ms,400)+3000);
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
