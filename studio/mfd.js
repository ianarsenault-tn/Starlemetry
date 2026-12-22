// Shared by the dashboard and the small paired-device page. No bridge or
// permission is inferred from a saved keycap, even if the action ID matches.
function setupMfd({token,controls=true,remote=false,simulator=false,connect,replaying=()=>false,drawHull}){
  const el=id=>document.getElementById('mf'+id),panel=document.getElementById('mfd');
  const set=(node,value)=>{if(node.textContent!==value)node.textContent=value};
  const show=(id,value)=>{el(id).hidden=!value};
  function say(text,tone=''){
    set(el('Message'),text);
    el('Message').dataset.tone=tone;
  }
  const num=Number.isFinite,dash='—';
  const time=ms=>ms?(ms/1000).toFixed(1)+' s':'Tap';
  const slotNo=i=>String(i+1).padStart(2,'0');
  const presets=layoutActions.map(describeAction);
  const toggle='v_toggle_landing_system',down='v_deploy_landing_system',up='v_retract_landing_system';
  const gearKey=k=>k&&(k.name===toggle||k.name===down||k.name===up);
  const slot=name=>({name,label:'',color:'cyan',holdMs:0,directional:name===down||name===up});
  // Older MFDs presented the deploy ID as a toggle. Preserve explicitly
  // labeled one-way controls and all new directional assignments.
  function upgrade(data){
    for(const slots of Object.values(data))for(const k of slots){
      if(k?.name===down&&!k.directional&&!k.holdMs&&(!k.label||/^(landing )?gear$/i.test(k.label.trim())))k.name=toggle;
    }
    return data;
  }
  function resolveKey(k){
    if(!gearKey(k))return k;
    const gear=freshFrame()?frame.flight?.gear:null;
    if(gear===2||gear===4)return null;
    if(k.name!==toggle||names.has(toggle))return k;
    // Never guess direction. A seat can offer just the two one-way controls.
    return gear===1?{...k,name:down}:gear===3?{...k,name:up}:null;
  }
  const defaults=()=>presets.slice(0,12).map(x=>slot(x.name));
  const shared='shared',local='starlemetry.mfd.v1';
  let frame,model=shared,fresh=0,lastRender=0,monitor;
  let ticket=null,serial=0,rows=[],loading=false,pending=false,context='',guarded,timeout,feedback;
  let layouts={},ready=false,edit=null,index=0,moving=false,saving=false;
  let combat=false,savedMessage='';
  const expand=el('Expand');
  let ownsScreen=false;
  function cockpit(on){
    panel.classList.toggle('mfCockpit',on);
    expand.setAttribute('aria-pressed',String(on));
    expand.title=on?'Exit cockpit mode':'Cockpit mode';
    expand.firstElementChild.firstElementChild.setAttribute('d',on?
      'M3 9h6V3m6 0v6h6M3 15h6v6m6 0v-6h6':'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6');
    panel.scrollTop=0;
    if(!on&&ownsScreen){
      ownsScreen=false;
      if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});
    }
  }
  expand.onclick=async()=>{
    if(edit||guarded||pending)return;
    const enter=!panel.classList.contains('mfCockpit');
    cockpit(enter);
    // A compact layout is still usable in browsers without the Fullscreen API.
    if(!enter||document.fullscreenElement||!document.fullscreenEnabled)return;
    try{
      await document.documentElement.requestFullscreen();
      ownsScreen=true;
      if(!panel.open||!panel.classList.contains('mfCockpit'))cockpit(false);
    }catch{/* Keep the in-page cockpit. */}
  };
  document.addEventListener('fullscreenchange',()=>{
    if(ownsScreen&&!document.fullscreenElement)cockpit(false);
  });
  if(remote){
    let brightness=100;
    show('Dim',true);
    el('Dim').onclick=()=>{
      brightness=brightness===100?70:brightness===70?50:100;
      document.body.classList.toggle('night',brightness<100);
      document.body.style.setProperty('--shade-level',(100-brightness)/100);
      el('Dim').title='Display brightness '+brightness+'%';
      el('Dim').setAttribute('aria-label',el('Dim').title);
    };
  }
  const active=()=>edit?.slots??layouts[model]??layouts[shared]??defaults();
  const idOf=s=>/^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$/.test(s?.shipClass||'')?s.shipClass:shared;
  const freshFrame=()=>frame?.status==='online'&&(replaying()||performance.now()-fresh<=2000);
  function state(){
    if(document.hidden||replaying()||!controls||!token)return 'locked';
    if(!freshFrame())return 'offline';
    if(frame.game!==3||frame.menuOpen||frame.role==null)return 'menu';
    return JSON.stringify([frame.shipClass,frame.role,frame.locomotion]);
  }
  const linked=()=>state().startsWith('[');
  const names=new Map();
  const info=item=>names.get(item.name)||presets.find(a=>a.name===item.name)||describeAction({name:item.name});
  async function request(path,body,keepalive=false){
    const result=await fetch('/api/'+path,{method:body?'POST':'GET',keepalive,
      headers:{'Content-Type':'application/json','X-Starlemetry':token},body:body?JSON.stringify(body):undefined,
      signal:AbortSignal.timeout(path==='actions/trigger'?15000:5500)});
    if(!result.ok)throw Error();
    return result.status===204?null:result.json();
  }
  function forget(t){if(t)request('actions/lock',{ticket:t},true).catch(()=>{})}
  function dismiss(){clearTimeout(timeout);guarded=null;if(el('Guard').open)el('Guard').close()}
  function lock(){
    clearTimeout(feedback);
    savedMessage='';
    panel.querySelectorAll('.mfPulse').forEach(b=>b.classList.remove('mfPulse'));
    serial++;forget(ticket);ticket=null;pending=loading=false;dismiss();
    panel.classList.remove('mfHot');
  }
  function catalog(items){
    rows=items;names.clear();
    for(const a of rows)names.set(a.name,a);
  }
  const failure={limited:'Rate limited. Wait a moment.',empty:'No actions reported.',disabled:'Enable Game Telemetry Actions in Star Citizen.',
    inactive:'Action unavailable in this seat.',filtered:'Action blocked by the game.',offline:'Return to your character to use controls.',
    unknown:'Action unavailable. Refresh the list.',hold:'Hold unavailable. Edit the button to use a tap.',
    locked:'Controls locked. Unlock again.',auth:'Reconnect on the PC.',unsupported:'This game version does not offer controls.'};
  function explain(){
    if(edit)return moving?'Tap a destination to move or swap.':'Choose a button to edit. Controls are locked.';
    if(ticket&&combat)return 'Power commands require confirmation.';
    if(ticket)return simulator?'Simulator linked. Tap once to send.':'Live controls. One tap sends one command.';
    if(remote&&frame?.status==='lost')return frame.issue||'Link lost. Reconnecting to your PC…';
    if(remote&&!freshFrame())return 'Waiting for game telemetry on the PC.';
    if(!controls)return 'View only. Enable controls on the PC to use buttons.';
    if(replaying())return 'Replay is read-only. Exit replay to use live controls.';
    if(!token)return 'Run Starlemetry.exe to connect to the game.';
    if(loading)return 'Checking available controls…';
    if(!linked())return remote?'Connect on the PC and return to the game.':'Connect to Star Citizen and return to your character.';
    if(combat&&rows.length&&!document.querySelector('#cpActions button'))return 'No power commands for this seat.';
    return rows.length?'Unlock to send a command.':'Check Game Telemetry Actions and refresh.';
  }
  function toolbar(){
    panel.classList.toggle('mfEditing',!!edit);
    panel.classList.toggle('mfHot',!!ticket);
    const lost=remote&&frame?.status==='lost';
    set(el('Badge'),lost?'Offline':edit?'Editing':replaying()?'Replay':ticket?(simulator?'Simulator':'Live'):controls?'Locked':'View only');
    el('Badge').classList.toggle('mfLocked',!edit&&!ticket);
    show('Link',!edit&&controls&&!replaying()&&!!token);
    show('Edit',!edit&&!combat&&!replaying());
    show('Expand',!edit);
    expand.disabled=pending;
    show('Switch',!edit);
    el('Switch').disabled=pending;
    show('Vehicle',!combat);show('Combat',combat);
    set(el('Title'),combat?'Combat & power':'Vehicle MFD');
    set(el('SwitchText'),combat?'Vehicle MFD':'Combat & power');
    el('Switch').title=el('SwitchText').textContent;
    el('Switch').setAttribute('aria-label',el('Switch').title);
    el('SwitchIcon').setAttribute('d',combat?'M3 4h18v13H3zM7 21h10M12 17v4M6 11h3l2-4 3 7 2-3h2':
      'm12 2 9 4v6q0 5-9 10-9-5-9-10V6zM7 12h3l2-4 2 8 1-4h2');
    const bar=combat?document.getElementById('cpBar'):el('Save').parentNode;
    if(el('Message').parentNode!==bar)bar.prepend(el('Message'));
    if(combat)combatPanel.actions(rows,!!ticket&&!pending);
    show('Cancel',!!edit);show('Save',!!edit);show('Flight',!edit);show('Editor',!!edit);
    el('Link').disabled=loading||(remote&&!linked());
    el('Edit').disabled=lost||!ready||pending||loading;
    set(el('Link'),ticket?'Lock':!linked()&&!remote&&!freshFrame()?'Connect':
      !rows.length?'Refresh':simulator?'Link simulator':'Unlock live');
    set(el('Board'),edit?'Edit controls':'Vehicle controls');
    set(el('Layout'),edit?(edit.ship===shared?'Shared layout':edit.ship.replaceAll('_',' ')):
      model!==shared&&Object.hasOwn(layouts,model)?'Vehicle layout':'Shared layout');
  }
  function activate(item,button,confirmPower=false){
    if(!usable(item)||pending||guarded||edit||!ticket||document.hidden)return;
    const action=names.get(item.name);
    if(action.guarded||confirmPower){
      guarded={item,action,button};
      set(el('Question'),(simulator?'Send to simulator · ':'Send to game · ')+action.title+'?');
      set(el('Warning'),action.name+' · '+time(item.holdMs)+' — '+action.help);
      el('Guard').showModal();timeout=setTimeout(dismiss,8000);
    }else send(item,action,button,false);
  }
  const combatPanel=setupCombat({request,drawHull,invoke:(action,button)=>{
    if(combat&&names.get(action.name)===action)activate(slot(action.name),button,true);
  }});
  el('Switch').onclick=()=>{
    if(edit||pending||guarded)return;
    combat=!combat;paint();panel.scrollTop=0;
  };
  const buttons=Array.from({length:12},(_,i)=>{
    const b=document.createElement('button');
    b.className='mfKey';b.dataset.slot=i;
    b.innerHTML='<small>'+slotNo(i)+'</small><i></i><svg viewBox="0 0 24 24" aria-hidden="true"><path/></svg><strong></strong><span></span>';
    b.onclick=e=>{
      if(!e.isTrusted||e.detail>1||saving)return;
      if(edit){
        if(moving){const s=edit.slots;[s[index],s[i]]=[s[i],s[index]];moving=false}
        index=i;fields();paint();return;
      }
      if(!combat)activate(resolveKey(active()[i]),b);
    };
    el('Grid').append(b);return b;
  });
  const usable=k=>k&&names.has(k.name)&&(!k.holdMs||names.get(k.name).holdable);
  function paint(text,tone){
    if(text==null&&savedMessage){text=savedMessage;tone='accepted'}
    toolbar();say(text??explain(),tone);
    if(combat){readings();return}
    const slots=active();
    buttons.forEach((b,i)=>{
      const k=slots[i],a=k&&info(k),ok=usable(resolveKey(k));
      b.disabled=saving||(!edit&&(!ok||!ticket||pending));
      b.dataset.color=k?.color||'cyan';
      b.classList.toggle('mfUnavailable',!edit&&!ok);
      b.classList.toggle('mfSelected',!!edit&&index===i);
      b.classList.toggle('mfRisk',!!a?.guarded);
      b.querySelector('path').setAttribute('d',a?actionPaths[a.icon]:'M5 12h14M12 5v14');
      set(b.querySelector('strong'),k?(k.label||a.title):edit?'Assign':'Empty');
      b.title=k?a.title+' · '+a.name:'Empty';
      b.setAttribute('aria-label',slotNo(i)+' '+(k?.label||'')+' '+b.title);
    });
    readings();
  }
  let lastHeading=null;
  function readings(){
    const s=freshFrame()?frame:null,f=s?.flight||{},x=s?.systems||{};
    const ground=[2,3].includes(s?.vehicleType);
    const source=!s?'Telemetry offline':(replaying()?'Replay':simulator?'Simulator':'Telemetry')+' / '+(ground?'Ground':s.seated?'In vehicle':'On foot');
    if(combat){combatPanel.render(s,source);return}
    const gear=['','Up','Deploying','Down','Retracting'][f.gear];
    const stateText=(v,a='On',b='Off')=>v==null?'':v?a:b;
    const values={v_lights:stateText(x.lights),[toggle]:gear,[up]:gear,[down]:gear,
      v_lock_all_doors:['','Unlocked','Locked'][x.locks],v_close_all_doors:['','Open','Closed'][x.doors],
      v_ifcs_speed_limiter_toggle:stateText(f.limiter),v_ifcs_cruise_mode_toggle:stateText(f.cruise),
      v_ifcs_toggle_vector_decoupling:stateText(f.coupled),v_toggle_qdrive_engagement:stateText(x.spooled,'Spooled','Idle')};
    const slots=active();
    buttons.forEach((b,i)=>{
      const k=slots[i],a=k&&info(k);
      const state=k?values[k.name]:'';
      if(!edit&&(!controls||replaying()||!freshFrame())){
        set(b.querySelector('span'),state||'');
        b.disabled=true;
      }else if(gearKey(k)&&!edit){
        const moving=f.gear===2||f.gear===4,ok=usable(resolveKey(k));
        b.disabled=saving||!ticket||pending||!ok;
        b.classList.toggle('mfUnavailable',!ok&&!moving);
        set(b.querySelector('span'),gear||(!ok?'Unavailable':'Flight'));
      }else set(b.querySelector('span'),!k?'':!edit&&!usable(k)?'Unavailable':a.guarded?'Confirm':k.label?a.title:k.holdMs?time(k.holdMs):state||a.group);
      b.classList.toggle('mfLit',!!state&&['On','Locked','Closed','Down','Spooled'].includes(state));
    });
    if(edit)return;
    set(el('Source'),source);
    set(el('Ship'),s?.ship||s?.shipClass?.replaceAll('_',' ')||'No vehicle');
    set(el('Speed'),num(f.speed)?String(Math.round(f.speed*(ground?3.6:1))):dash);
    set(el('Units'),ground?'km/h':'m/s');
    const degrees=num(f.heading)?(Math.round(f.heading)%360+360)%360:null;
    set(el('Heading'),'HDG '+(degrees===null?dash:String(degrees).padStart(3,'0')+'°'));
    el('Needle').style.display=degrees===null?'none':'';
    // Travel across north by the shorter arc. Reset on stale or missing data.
    if(degrees===null)lastHeading=null;
    else{
      const needle=el('Needle');
      needle.style.transitionDuration=lastHeading===null?'0s':'';
      lastHeading=lastHeading===null?degrees:lastHeading+((degrees-lastHeading%360+540)%360-180);
      needle.style.transform='rotate('+lastHeading+'deg)';
    }
    set(el('HeightLabel'),ground?'Doors':'Radar altitude');set(el('RateLabel'),ground?'Locks':'Vertical speed');
    set(el('Height'),ground?(values.v_close_all_doors||dash):num(f.radar)?Math.round(f.radar).toLocaleString()+' m':dash);
    set(el('Rate'),ground?(values.v_lock_all_doors||dash):num(f.vsi)?f.vsi.toFixed(1)+' m/s':dash);
    [x.shield,x.health,f.h2,ground?f.boost:f.qfuel].forEach((v,i)=>{
      const g=gauges[i];
      if(i===3)set(g.firstChild,ground?'Boost':'Quantum');
      set(g.children[1],num(v)?Math.round(v*100)+'%':dash);
      g.classList.toggle('low',num(v)&&v<.2);
      g.lastChild.firstChild.style.transform='scaleX('+(num(v)?Math.max(0,Math.min(1,v)):0)+')';
    });
  }
  const gauges=['Shields','Hull','Hydrogen','Quantum'].map(label=>{
    const g=document.createElement('div');
    g.innerHTML='<small></small><b></b><i><em></em></i>';g.firstChild.textContent=label;
    el('Gauges').append(g);return g;
  });
  el('Ticks').setAttribute('d',Array.from({length:72},(_,i)=>{
    const a=i*Math.PI/36,p=r=>(r*Math.cos(a)).toFixed(2)+' '+(r*Math.sin(a)).toFixed(2);
    return 'M'+p(i%9?100:96)+'L'+p(i%9?105:112);
  }).join(''));
  async function discover(unlock){
    if(!linked()||edit||loading)return;
    const call=++serial;loading=true;paint();
    let reply;
    try{reply=await request('actions/'+(unlock?'list':'catalog'),{})}catch{reply={}}
    if(call!==serial||!panel.open||context!==state()){
      forget(reply.ticket);if(call===serial)sync(true);return;
    }
    loading=false;
    if(reply.status!=='ready'||!reply.actions?.length||(unlock&&!reply.ticket)){
      catalog([]);paint(failure[reply.status]||'Controls unavailable. Check the PC connection.');return;
    }
    ticket=unlock?reply.ticket:null;catalog(reply.actions.map(describeAction));paint();
  }
  async function send(item,action,button,confirmed){
    if(!panel.open||document.hidden||edit||pending||!usable(item)||!ticket)return;
    if(!linked()||context!==state()){sync(true);return}
    const call=serial;
    clearTimeout(feedback);
    savedMessage='';
    pending=true;paint('Sending · '+action.title,'sending');
    button.classList.add('mfPulse');
    const start=performance.now();
    let status;
    try{status=(await request('actions/trigger',{ticket,name:item.name,holdMs:item.holdMs,confirmed})).status}
    catch{status='uncertain'}
    if(call!==serial)return;
    const ok=status==='accepted';
    if(!ok&&!['inactive','limited','filtered','hold','failed'].includes(status)){
      lock();paint(failure[status]||'Response uncertain. Check the game before trying again.','error');return;
    }
    const result=ok?'Accepted · '+action.title+(item.holdMs?' / '+time(item.holdMs):''):
      failure[status]||'Game declined this action.';
    const tone=ok?'accepted':'error';
    say(result,tone);
    setTimeout(()=>{
      if(call!==serial)return;
      button.classList.remove('mfPulse');pending=false;paint(result,tone);
      feedback=setTimeout(()=>{
        if(call===serial&&el('Message').textContent===result)say(explain());
      },3500);
    },Math.max(0,Math.max(400,ok?item.holdMs:0)-(performance.now()-start)));
  }
  el('Confirm').onclick=e=>{
    if(!guarded||!e.isTrusted||e.detail>1)return;
    const {item,action,button}=guarded;
    dismiss();send(item,action,button,true);
  };
  el('Reject').onclick=dismiss;el('Guard').oncancel=dismiss;
  function sync(force=false){
    if(!panel.open)return;
    const next=state(),ship=freshFrame()?idOf(frame):shared;
    if(!force&&next===context&&ship===model)return;
    context=next;model=ship;lock();
    if(edit){paint('Editing the selected layout. Save or cancel before controlling the vehicle.');return}
    catalog([]);paint();
    if(linked())discover(false);
  }
  function observe(s){
    const restart=s.status==='online'&&frame?.status==='online'&&Number(s.seq)<Number(frame.seq);
    const changed=s.status!==frame?.status||s.issue!==frame?.issue;
    if(s.seq!==frame?.seq||s.status!=='online')fresh=performance.now();
    frame=s;
    if(!panel.open)return;
    sync(restart||changed);
    if(performance.now()-lastRender>=80){lastRender=performance.now();readings()}
  }
  el('Link').onclick=e=>{
    if(!e.isTrusted||e.detail>1||edit||loading)return;
    if(ticket){lock();paint()}
    else if(!freshFrame()&&connect)connect();
    else if(!rows.length)sync(true);
    else discover(true);
  };

  // A draft captures its target class. A seat change never changes where Save writes.
  function list(){
    const current=edit.slots[index]?.name;
    const filter=el('Filter').value.toLowerCase().trim();
    const options=[new Option('Empty button','')];
    const choices=rows.length?rows:presets;
    for(const a of choices){
      if(!filter||(a.title+' '+a.name+' '+a.group).toLowerCase().includes(filter))
        options.push(new Option(a.title+' · '+a.group,a.name));
    }
    if(current&&!options.some(o=>o.value===current))options.push(new Option(info({name:current}).title+' · Assigned',current));
    el('Assign').replaceChildren(...options);el('Assign').value=current||'';
  }
  function fields(){
    const item=edit.slots[index];
    set(el('SlotName'),'Button '+slotNo(index));
    set(el('Move'),moving?'Choose destination':'Move button');
    el('Filter').value='';list();
    set(el('ActionId'),item?item.name:'Select an action above');
    el('Label').value=item?.label||'';
    el('Hue').value=item?.color||'cyan';
    el('Time').value=String(item?.holdMs||0);
    show('TimeWrap',!!(item&&(info(item).holdable||item.holdMs)));
    for(const id of ['Label','Hue','Clear','Move'])el(id).disabled=!item;
  }
  el('Time').replaceChildren(...Array.from({length:101},(_,i)=>new Option(time(i*100),String(i*100))));
  el('Filter').oninput=list;
  el('Assign').onchange=()=>{
    const name=el('Assign').value;
    edit.slots[index]=name?slot(name):null;moving=false;fields();paint();
  };
  el('Clear').onclick=()=>{el('Assign').value='';el('Assign').onchange()};
  el('Move').onclick=()=>{moving=!moving;fields();paint()};
  el('Label').oninput=()=>{edit.slots[index].label=el('Label').value;paint()};
  el('Hue').onchange=()=>{edit.slots[index].color=el('Hue').value;paint()};
  el('Time').onchange=()=>{edit.slots[index].holdMs=Number(el('Time').value);paint()};
  function draft(ship){
    edit={ship,slots:structuredClone(layouts[ship]??layouts[shared]??defaults())};
    moving=false;index=0;fields();paint();
  }
  el('Scope').onchange=()=>{
    const target=el('Scope').value;
    if(JSON.stringify(edit.slots)===JSON.stringify(layouts[edit.ship]??layouts[shared]??defaults()))draft(target);
    else {edit.ship=target;paint('Save these edits to the selected layout.')}
  };
  el('Edit').onclick=()=>{
    if(!ready||pending||loading)return;
    lock();
    const options=[new Option('All vehicles',shared)];
    if(model!==shared)options.push(new Option('Only '+model.replaceAll('_',' '),model));
    el('Scope').replaceChildren(...options);
    el('Scope').value=Object.hasOwn(layouts,model)?model:shared;
    draft(el('Scope').value);
  };
  el('Default').onclick=()=>{
    edit.slots=structuredClone(edit.ship===shared?defaults():layouts[shared]??defaults());
    moving=false;fields();paint(edit.ship===shared?'Defaults restored. Save to keep them.':'Save to follow the shared layout.');
  };
  async function save(){
    if(!edit||saving)return;
    saving=true;el('Editor').inert=true;
    el('Save').disabled=el('Cancel').disabled=true;
    const ship=edit.ship;
    const inherit=JSON.stringify(edit.slots)===JSON.stringify(ship===shared?defaults():layouts[shared]??defaults());
    const slots=inherit?null:edit.slots;
    const next={...layouts};
    if(slots)next[ship]=slots;else delete next[ship];
    try{
      if(token)await request('mfd',{ship,slots});
      else localStorage.setItem(local,JSON.stringify(next));
      layouts=next;edit=null;sync(true);
      const message=inherit?'Layout reset.':'Layout saved · '+(ship===shared?'All vehicles':ship.replaceAll('_',' '));
      savedMessage=message;say(message,'accepted');
      feedback=setTimeout(()=>{
        savedMessage='';
        if(el('Message').textContent===message)say(explain());
      },3500);
    }catch{say('Save failed. Your draft is still open.')}
    finally{
      saving=false;el('Editor').inert=false;el('Save').disabled=el('Cancel').disabled=false;
      if(!edit)paint(el('Message').textContent,el('Message').dataset.tone);
    }
  }
  el('Save').onclick=save;
  function cancel(){if(!saving){edit=null;sync(true)}}
  el('Cancel').onclick=cancel;
  panel.oncancel=e=>{
    if(remote||edit||panel.classList.contains('mfCockpit'))e.preventDefault();
    if(edit)cancel();
    else if(panel.classList.contains('mfCockpit'))cockpit(false);
  };
  panel.addEventListener('keydown',e=>{
    if(e.repeat&&['Enter',' '].includes(e.key)&&e.target.tagName==='BUTTON')e.preventDefault();
  });
  panel.addEventListener('close',()=>{clearInterval(monitor);lock();cockpit(false);edit=null;ready=false});
  document.addEventListener('visibilitychange',()=>{if(panel.open)sync(true)});
  window.addEventListener('pagehide',lock);
  if(remote)show('Close',false);
  async function open(view){
    if(panel.open||saving)return;
    combat=view==='combat';
    panel.showModal();ready=false;layouts={};context='';
    sync(true);
    panel.scrollTop=0;
    monitor=setInterval(()=>{sync();if(!freshFrame())readings()},400);
    await loadLayouts();
  }
  async function loadLayouts(){
    try{
      const data=token?await request('mfd'):JSON.parse(localStorage.getItem(local)||'{}');
      if(!panel.open)return;
      layouts=upgrade(data);ready=true;paint();
    }catch{say('Could not load layouts. Editing disabled.')}
  }
  async function reconnect(session){
    if(!remote)return;
    lock();
    token=session.token;controls=session.controls;
    if(!edit)await loadLayouts();
    sync(true);
  }
  return {observe,open,reconnect};
}
