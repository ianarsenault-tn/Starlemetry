// Shared by the dashboard and the small paired-device page. No bridge or
// permission is inferred from a saved keycap, even if the action ID matches.
function setupMfd({token,controls=true,remote=false,navigation=false,plans=false,workspaces=!remote,simulator=false,connect,replaying=()=>false,drawHull,transport}){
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
  let layouts=Object.create(null),ready=false,edit=null,index=0,moving=null,saving=false;
  let revision='',presetsSaved=[],owner=null,reading=0,loadError=false;
  const memory=new Map();
  const baseline=()=>[{title:'Main',slots:defaults()}];
  const pagesOf=ship=>layouts[ship]??layouts[shared]??baseline();
  const position=ship=>Math.min(memory.get(ship)||0,pagesOf(ship).length-1);
  const scoped=()=>edit?.pages??pagesOf(model);
  let combat=false,savedMessage='';
  let flight=false,accessVersion,atlas,opening=false,mapNotice;
  const map=document.getElementById('starMap'),bars=instrumentBars(remote);
  const adaptive=remote&&navigation?setupMobileFlight({panel,el,set,loadAtlas,redraw:readings}):null;
  const api={observe,open,reconnect,bars,leave,
    get mapOpen(){return !!(remote&&navigation&&map?.open)},
    get wantsNavigation(){return api.mapOpen||!!(adaptive&&flight&&panel.open&&!document.hidden)}
  };
  const bar=bars.mount(panel.querySelector('.mfTop'),'vehicle',navigate,{map:!remote||navigation});
  if(remote&&navigation)bars.mount(map.querySelector('.mapBar'),'map',key=>{
    combat=key==='combat';flight=key==='flight';
    map.close();
  });
  if(remote&&!navigation){
    set(el('AccessPc'),'This PC is using an older version. Update Starlemetry on the PC to change permissions without pairing again.');
    set(el('Access').querySelector('p'),'The PC controls which devices can send commands.');
  }
  el('Help').onclick=()=>el('Access').showModal();
  function leave(){
    if(edit||pending||guarded||opening)return false;
    lock();return true;
  }
  let atlasLoading;
  function loadAtlas(){
    if(atlas)return Promise.resolve(atlas);
    // A quantum preview and a tap on Map can overlap while the bundle loads.
    // Both share one WebGL context, renderer and bounded model cache.
    if(!atlasLoading)atlasLoading=createAtlas().finally(()=>{atlasLoading=null});
    return atlasLoading;
  }
  async function createAtlas(){
    if(!window.createTouchMap&&!transport){
      // The offline viewer is an embedded resource on the paired PC.
      // Use the existing session header without putting a token in a URL.
      const result=await fetch('/atlas.js',{headers:{'X-Starlemetry':token},
        redirect:'error',signal:AbortSignal.timeout(9000)});
      if(!result.ok||!result.headers.get('Content-Type')?.startsWith('text/javascript'))throw Error();
      const script=document.createElement('script');
      script.textContent=await result.text();
      document.head.append(script);script.remove();
    }else if(!window.createTouchMap)await new Promise((resolve,reject)=>{
      const script=document.createElement('script');
      const timer=setTimeout(()=>finish(false),9000);
      function finish(ok){
        clearTimeout(timer);
        script.onload=script.onerror=null;
        script.remove();
        if(ok)resolve();else reject(Error('Map script unavailable'));
      }
      script.src='/atlas.js';script.onload=()=>finish(true);script.onerror=()=>finish(false);
      document.head.append(script);
    });
    atlas=createTouchMap(request,simulator,()=>{panel.scrollTop=0;sync(true)},plans);
    return atlas;
  }
  async function navigate(view){
    if(edit||pending||guarded||opening)return;
    if(view==='map'&&remote&&navigation){
      const status=el('MapStatus');
      clearTimeout(mapNotice);
      status.dataset.tone='';
      set(status,'Opening star map…');status.hidden=false;
      lock();opening=true;adaptive?.suspend();paint();
      try{
        await loadAtlas();
        const location=await request('navigation').catch(()=>frame||{});
        atlas.open(location);
        status.hidden=true;
      }catch{
        status.dataset.tone='error';
        set(status,'Map unavailable. Check your connection and try again.');
        mapNotice=setTimeout(()=>status.hidden=true,5000);
      }finally{
        opening=false;
        if(api.mapOpen)toolbar();else sync(true);
      }
      return;
    }
    if(view==='vehicle'||view==='combat'||remote&&view==='flight'){
      const changed=flight!==(view==='flight');
      flight=view==='flight';combat=view==='combat';
      if(changed)sync(true);else paint();
      panel.scrollTop=0;
    }else api.onNavigate?.(view);
  }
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
  const active=()=>edit?.slots??pagesOf(model)[position(model)].slots;
  const idOf=s=>/^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$/.test(s?.shipClass||'')?s.shipClass:shared;
  let waitingForDisplay=false;
  const freshFrame=()=>!waitingForDisplay&&frame?.status==='online'&&(replaying()||performance.now()-fresh<=2000);
  function state(){
    if(document.hidden||replaying()||!controls||!token||flight||api.mapOpen||opening)return 'locked';
    if(!freshFrame())return 'offline';
    if(frame.game!==3||frame.menuOpen||frame.role==null)return 'menu';
    return JSON.stringify([frame.shipClass,frame.role,frame.locomotion]);
  }
  const linked=()=>state().startsWith('[');
  const names=new Map();
  const info=item=>names.get(item.name)||presets.find(a=>a.name===item.name)||describeAction({name:item.name});
  const manager=mfdWorkspaces({el,set,slot,defaults,info,turn,apply(pages,page){
    if(!edit||saving)return;
    edit.pages=pages;edit.page=page;index=0;moving=null;fields();paint();
  }});
  el('Manage').onclick=()=>{if(edit&&!saving&&!moving)manager.open(edit)};
  function turn(step,target){
    if(pending||guarded||saving||!ready)return;
    const pages=scoped(),from=edit?.page??position(model);
    const to=target??(from+step+pages.length)%pages.length;
    if(!pages[to]||from===to)return;
    mfdIcons.cancel();clearTimeout(feedback);savedMessage='';
    if(edit){edit.page=to;index=0;fields()}
    else memory.set(model,to);
    paint();
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&
       document.body.dataset.motion!=='minimal'&&!document.body.classList.contains('motionPaused')){
      const shift=step||to-from;
      el('Grid').animate([{opacity:.55,transform:'translateX('+(shift<0?-6:6)+'px)'},{opacity:1,transform:'none'}],
        {duration:145,easing:'ease-out'});
    }
  }
  async function request(path,body,keepalive=false){
    if(transport)return transport(path,body,token);
    const result=await fetch('/api/'+path,{method:body?'POST':'GET',keepalive,
      headers:{'Content-Type':'application/json','X-Starlemetry':token},body:body?JSON.stringify(body):undefined,
      signal:AbortSignal.timeout(path==='actions/trigger'?15000:5500)});
    if(!result.ok)throw Object.assign(Error("Request failed"),{status:result.status});
    return result.status===204?null:result.json();
  }
  function forget(t){if(t)request('actions/lock',{ticket:t},true).catch(()=>{})}
  function dismiss(){clearTimeout(timeout);guarded=null;if(el('Guard').open)el('Guard').close()}
  function lock(){
    clearTimeout(feedback);
    mfdIcons.cancel();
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
    if(remote&&frame?.status==='lost')return frame.issue||'Link lost. Reconnecting to your PC…';
    if(edit)return moving?'Choose a page, then tap a destination to move or swap.':'Select a button to edit. Drag it or choose Move button.';
    if(loadError)return 'Layout unavailable. Select Retry layout to reload it.';
    if(ticket&&combat)return 'Power commands require confirmation.';
    if(ticket)return simulator?'Simulator linked. Tap once to send.':'Live controls. One tap sends one command.';
    if(remote&&!freshFrame())return 'Waiting for game telemetry on the PC.';
    if(!controls)return 'Tap View only for setup instructions.';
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
    panel.classList.toggle('flightOnly',flight);
    if(!flight||opening)adaptive?.suspend();
    bar.nav.hidden=!!edit;
    bar.update(flight?'flight':combat?'combat':'vehicle',pending||opening);
    // Keep the alternate panel shortcut reachable in either direction.
    const alternate=combat?bar.items.vehicle:bar.items.combat;
    if(alternate.id!=='mfSwitch'){
      (combat?bar.items.combat:bar.items.vehicle).removeAttribute('id');
      alternate.id='mfSwitch';
    }
    const help=remote&&!controls&&!lost&&!edit;
    el('Help').disabled=!help;
    el('Help').title=help?'How to enable game controls':'';
    if(!help&&el('Access').open)el('Access').close();
    set(el('Badge'),lost?'Offline':edit?'Editing':replaying()?'Replay':ticket?(simulator?'Simulator':'Live'):controls?'Locked':'View only');
    el('Badge').classList.toggle('mfLocked',!edit&&!ticket);
    show('Link',!edit&&!flight&&controls&&!replaying()&&!!token);
    show('Edit',!edit&&!flight&&!replaying());
    show('Expand',!edit);
    expand.disabled=pending;
    show('Vehicle',!combat);show('Combat',combat);
    set(el('Title'),flight?'Flight instruments':combat?'Combat & power':'Vehicle MFD');
    const messages=combat?document.getElementById('cpBar'):el('Save').parentNode;
    if(el('Message').parentNode!==messages)messages.prepend(el('Message'));
    if(combat)combatPanel.actions(rows,!!ticket&&!pending);
    show('Cancel',!!edit);show('Save',!!edit);if(!adaptive||!flight)show('Flight',!edit);show('Editor',!!edit);
    el('Link').disabled=loading||(!ready&&linked())||(remote&&!linked());
    el('Edit').disabled=lost||(!ready&&!loadError)||pending||loading||opening;
    el('Close').disabled=saving;
    show('Close',!remote&&!edit);
    set(el('Edit').lastChild,loadError?'Retry layout':'Edit layout');
    manager.pager(workspaces&&ready&&!combat&&!flight?scoped():null,edit?.page??position(model),!!edit,pending||saving||!!guarded);
    el('Manage').disabled=!!moving||saving;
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
  const buttons=Array.from({length:12},(_,i)=>{
    const b=document.createElement('button');
    b.className='mfKey';b.dataset.slot=i;
    b.innerHTML='<small>'+slotNo(i)+'</small><i></i><svg aria-hidden="true"></svg><strong></strong><span></span>';
    b.onclick=e=>{
      if(!e.isTrusted||e.detail>1||saving||!ready)return;
      if(e.detail&&e.pointerId===suppressClick){suppressClick=null;return}
      if(edit){
        selectButton(i);return;
      }
      if(!combat)activate(resolveKey(active()[i]),b);
    };
    el('Grid').append(b);return b;
  });
  // Mouse users can drag any assigned key. On touch, reserve only the
  // selected key for dragging so the rest of a short screen still scrolls.
  let drag=null,suppressClick=null;
  function finishDrag(e){
    if(!drag||e.pointerId!==drag.id)return;
    const {button,target,source,page,draft}=drag;
    drag=null;
    button.classList.remove('mfDragging');target?.classList.remove('mfDrop');
    if(e.type!=='pointerup'||!target||!edit||draft!==edit||page!==edit.page||moving||saving)return;
    const to=Number(target.dataset.slot);
    if(to===source)return;
    suppressClick=e.pointerId;
    moving={index:source,page};selectButton(to);
    target.focus({preventScroll:true});
  }
  for(const button of buttons){
    button.addEventListener('pointerdown',e=>{
      suppressClick=null;
      if(!e.isPrimary||e.button!==0||!edit||saving||moving||drag)return;
      const source=Number(button.dataset.slot);
      if(!edit.slots[source]||e.pointerType==='touch'&&source!==index)return;
      button.setPointerCapture(e.pointerId);
      drag={id:e.pointerId,source,page:edit.page,draft:edit,button,x:e.clientX,y:e.clientY};
    });
    button.addEventListener('pointermove',e=>{
      if(!drag||drag.id!==e.pointerId||drag.button!==button)return;
      if(!drag.active&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<8)return;
      drag.active=true;button.classList.add('mfDragging');
      const target=document.elementFromPoint(e.clientX,e.clientY)?.closest('.mfKey');
      if(target===drag.target)return;
      drag.target?.classList.remove('mfDrop');
      drag.target=buttons.includes(target)?target:null;
      drag.target?.classList.add('mfDrop');
    });
    for(const name of ['pointerup','pointercancel','lostpointercapture'])button.addEventListener(name,finishDrag);
  }
  function selectButton(i){
    if(moving){
      const from=edit.pages[moving.page].slots,to=edit.slots;
      [from[moving.index],to[i]]=[to[i],from[moving.index]];moving=null;
    }
    index=i;fields();paint();
  }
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
      b.classList.toggle('mfSelected',!!edit&&(moving?moving.page===edit.page&&moving.index===i:index===i));
      b.classList.toggle('mfDestination',!!moving);
      if(edit)b.setAttribute('aria-pressed',String(b.classList.contains('mfSelected')));
      else b.removeAttribute('aria-pressed');
      b.classList.toggle('mfRisk',!!a?.guarded);
      mfdIcons.bind(b,a);
      set(b.querySelector('strong'),k?(k.label||a.title):edit?'Assign':'Empty');
      b.title=k?a.title+' · '+a.name:'Empty';
      b.setAttribute('aria-label',slotNo(i)+' '+(k?.label||'')+' '+b.title);
    });
    readings();
  }
  let lastHeading=null;
  // Suggest, never move keys under a finger. Cache page matches by layout
  // identity and activity, independent of telemetry rate.
  let hintPages,hintContext,hintIndex=-1;
  function suggest(s){
    const hint=el('Suggest'),f=s?.flight,x=s?.systems;
    const pages=layouts[model]??layouts[shared];
    let context='';
    if(ready&&!edit&&!flight&&!combat&&!pending&&!guarded&&!opening&&!saving&&!replaying()&&
        s?.game===3&&s.seated&&!s.menuOpen&&!document.body.classList.contains('manualPages')){
      if([3,5].includes(x?.seat)||[3,4,5,6].includes(x?.alerts?.missile)||[3,4,5,6].includes(x?.alerts?.hit))context='Combat';
      else if(s.vehicleType===1&&f&&!f.landed&&([2,3].includes(f.gear)||
        Number.isFinite(f.radar)&&f.radar>0&&f.radar<450&&f.vsi<-1))context='Landing';
      else if((s.operatorMode??x?.seat)===7)context='Mining';
      else if((s.operatorMode??x?.seat)===11)context='Salvage';
    }
    if(hintPages!==pages||hintContext!==context){
      hintPages=pages;hintContext=context;hintIndex=-1;
      if(context&&pages?.length>1){
        const match={Mining:/mining|mine|industry/i,Salvage:/salvage|industry/i,
          Combat:/combat|weapons|defen[cs]e/i,Landing:/landing|approach|docking/i}[context];
        hintIndex=pages.findIndex(page=>match.test(page.title));
        if(hintIndex<0){
          const action={Mining:/mining/,Salvage:/salvage/,Combat:/countermeasure|weapon|shield/,Landing:/landing|docking/}[context];
          hintIndex=pages.findIndex(page=>page.title!=='Main'&&page.slots.some(k=>k&&action.test(k.name)));
        }
      }
    }
    const showHint=hintIndex>=0?hintIndex!==position(model):context==='Combat';
    if(hint.hidden===showHint)hint.hidden=!showHint;
    if(showHint){
      set(hint,context+' →');
      const title='Open '+(pages?.[hintIndex]?.title||'Combat & power');
      if(hint.title!==title)hint.title=title;
    }
  }
  el('Suggest').onclick=()=>{
    if(!freshFrame()||pending||guarded||edit||el('Suggest').hidden)return;
    if(hintIndex>=0)turn(0,hintIndex);else navigate('combat');
  };
  function readings(){
    suggest(freshFrame()?frame:null);
    const s=freshFrame()?frame:null,f=s?.flight||{},x=s?.systems||{};
    const ground=[2,3].includes(s?.vehicleType);
    const source=!s?'Telemetry offline':(replaying()?'Replay':simulator?'Simulator':'Telemetry')+' / '+(ground?'Ground':s.seated?'In vehicle':'On foot');
    if(adaptive&&flight&&!opening&&!api.mapOpen){
      if(adaptive.render(s))return;
    }
    if(combat){combatPanel.render(s,source);return}
    const values=mfdIcons.readings(f,x),gear=values[toggle];
    const slots=active();
    if(!flight)buttons.forEach((b,i)=>{
      const k=slots[i],a=k&&info(k);
      const state=k&&Object.hasOwn(values,k.name)?values[k.name]:'';
      if(!edit&&(!controls||replaying()||!freshFrame())){
        set(b.querySelector('span'),state||'');
        b.disabled=true;
      }else if(gearKey(k)&&!edit){
        const moving=f.gear===2||f.gear===4,ok=usable(resolveKey(k));
        b.disabled=saving||!ticket||pending||!ok;
        b.classList.toggle('mfUnavailable',!ok&&!moving);
        set(b.querySelector('span'),gear||(!ok?'Unavailable':'Flight'));
      }else set(b.querySelector('span'),!k?'':!edit&&!usable(k)?'Unavailable':a.guarded?'Confirm':k.label?a.title:k.holdMs?time(k.holdMs):state||a.group);
      mfdIcons.reflect(b,edit?'':state);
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
    // Command handling is complete even if this browser lacks SVG animation support.
    if(ok)mfdIcons.acknowledge(button);
  }
  el('Confirm').onclick=e=>{
    if(!guarded||!e.isTrusted||e.detail>1)return;
    const {item,action,button}=guarded;
    dismiss();send(item,action,button,true);
  };
  el('Reject').onclick=dismiss;el('Guard').oncancel=dismiss;
  let lastRevisionCheck=0,checkingRevision=false;
  function layoutChanged(value){
    if(!value||value===revision||!workspaces||!ready||!panel.open||edit||saving||pending||guarded||
       opening||api.mapOpen||document.hidden||replaying())return;
    // Never replace a live command surface without revoking the old ticket.
    owner=null;sync(true);
  }
  function checkLayout(){
    if(!token||!workspaces||!ready||edit||saving||pending||guarded||flight||combat||
       document.hidden||replaying()||!panel.open)return;
    if(remote){layoutChanged(frame?.layoutRevision);return}
    if(checkingRevision||performance.now()-lastRevisionCheck<3000)return;
    checkingRevision=true;lastRevisionCheck=performance.now();
    const call=reading;
    request('workspace/version').then(data=>{
      if(call===reading)layoutChanged(data?.revision);
    }).catch(()=>{}).finally(()=>{checkingRevision=false});
  }
  function sync(force=false){
    if(!panel.open||api.mapOpen||opening)return;
    const next=state(),ship=waitingForDisplay?model:freshFrame()?idOf(frame):shared;
    if(!force&&next===context&&ship===model)return;
    context=next;model=ship;lock();
    if(edit){paint('Editing the selected layout. Save or cancel before controlling the vehicle.');return}
    if(remote&&frame?.status==='lost'){
      // Invalidate in-flight reads. Only the next session can tell us which layout to load.
      reading++;owner=null;ready=loadError=false;catalog([]);paint();return;
    }
    if(owner!==model)loadLayouts();
    catalog([]);paint();
    if(linked())discover(false);
  }
  function observe(s){
    if(remote&&!document.hidden)waitingForDisplay=false;
    const changedAccess=remote&&typeof s.controls==='boolean'&&
      (s.controls!==controls||accessVersion!==undefined&&accessVersion!==s.accessVersion);
    if(remote&&typeof s.controls==='boolean'){
      controls=s.controls;accessVersion=s.accessVersion;
      if(changedAccess){lock();catalog([])}
    }
    if(remote&&s.suggestPages!==frame?.suggestPages)document.body.classList.toggle('manualPages',s.suggestPages===false);
    if(remote&&s.miningHints!==frame?.miningHints)document.body.classList.toggle('manualMining',s.miningHints===false);
    if(api.mapOpen)atlas.observe(s);
    const restart=s.status==='online'&&frame?.status==='online'&&Number(s.seq)<Number(frame.seq);
    const changed=s.status!==frame?.status||s.issue!==frame?.issue;
    if(s.seq!==frame?.seq||s.status!=='online')fresh=performance.now();
    frame=s;
    if(!panel.open)return;
    if(api.mapOpen||opening)return;
    sync(restart||changed||changedAccess);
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
    set(el('Move'),moving?'Cancel move':'Move button');
    el('Filter').value='';list();
    set(el('ActionId'),item?item.name:'Select an action above');
    el('Label').value=item?.label||'';
    el('Hue').value=item?.color||'cyan';
    el('Time').value=String(item?.holdMs||0);
    show('TimeWrap',!!(item&&(info(item).holdable||item.holdMs)));
    for(const id of ['Label','Hue','Clear','Time'])el(id).disabled=!item||!!moving;
    for(const id of ['Assign','Filter','Scope','Default'])el(id).disabled=!!moving;
    el('Move').disabled=!item&&!moving;
  }
  el('Time').replaceChildren(...Array.from({length:101},(_,i)=>new Option(time(i*100),String(i*100))));
  el('Filter').oninput=list;
  el('Assign').onchange=()=>{
    const name=el('Assign').value;
    edit.slots[index]=name?slot(name):null;moving=null;fields();paint();
  };
  el('Clear').onclick=()=>{el('Assign').value='';el('Assign').onchange()};
  el('Move').onclick=()=>{
    if(moving){edit.page=moving.page;index=moving.index;moving=null}
    else moving={page:edit.page,index};
    fields();paint();
  };
  el('Label').oninput=()=>{edit.slots[index].label=el('Label').value;paint()};
  el('Hue').onchange=()=>{edit.slots[index].color=el('Hue').value;paint()};
  el('Time').onchange=()=>{edit.slots[index].holdMs=Number(el('Time').value);paint()};
  function draft(ship,page=0){
    const pages=structuredClone(pagesOf(ship));
    edit={ship,pages,page:Math.min(page,pages.length-1),revision,
      get slots(){return this.pages[this.page].slots},
      set slots(slots){this.pages[this.page].slots=slots}};
    el('Scope').value=ship;moving=null;index=0;fields();paint();
  }
  function busy(value){
    saving=value;el('Editor').inert=value;
    el('Save').disabled=el('Cancel').disabled=value;
    toolbar();
    if(value)buttons.forEach(b=>b.disabled=true);
  }
  el('Scope').onchange=async()=>{
    const target=el('Scope').value,original=edit;
    if(!edit||target===edit.ship||saving)return;
    const changed=JSON.stringify(edit.pages)!==JSON.stringify(pagesOf(edit.ship));
    if(changed&&presetsSaved.includes(target)&&!confirm('Use your draft for '+target.replaceAll('_',' ')+'? Saving will replace its existing layout.')){
      el('Scope').value=edit.ship;return;
    }
    if(workspaces&&token&&target!==shared&&presetsSaved.includes(target)&&!layouts[target]){
      busy(true);
      try{
        const data=await request('workspace/read',{ship:target});
        if(edit!==original)return;
        if(data.revision!==edit.revision)throw Error();
        if(data.vehicle)layouts[target]=normalize(data.vehicle);
      }catch{
        if(edit===original){
          el('Scope').value=edit.ship;
          paint('Could not open that preset. Export your draft or cancel to refresh.','error');
        }
        return;
      }finally{busy(false);if(edit)paint(el('Message').textContent,el('Message').dataset.tone)}
    }
    if(!changed)draft(target);
    else {edit.ship=target;paint('Save these edits to the selected layout.')}
  };
  el('Edit').onclick=()=>{
    if(loadError){loadLayouts();paint();return}
    if(!ready||pending||loading)return;
    lock();combat=false;panel.scrollTop=0;
    const options=[new Option('All vehicles',shared)];
    if(model!==shared)options.push(new Option('Only '+model.replaceAll('_',' '),model));
    if(workspaces)for(const ship of presetsSaved)if(ship!==model)
      options.push(new Option(ship.replaceAll('_',' '),ship));
    el('Scope').replaceChildren(...options);
    draft(layouts[model]?model:shared,position(model));
    el('Scope').focus();
  };
  el('Default').onclick=()=>{
    edit.pages=structuredClone(edit.ship===shared?baseline():layouts[shared]??baseline());
    edit.page=0;moving=null;index=0;fields();paint(edit.ship===shared?'Defaults restored. Save to keep them.':'Save to follow the shared layout.');
  };
  async function save(){
    if(!edit||saving)return;
    if(moving){say('Choose a destination or cancel the move first.');return}
    const {ship,pages,page}=edit;
    const inherit=JSON.stringify(pages)===JSON.stringify(ship===shared?baseline():layouts[shared]??baseline());
    const next=Object.assign(Object.create(null),layouts);
    if(inherit)delete next[ship];else next[ship]=pages;
    const original=edit;
    busy(true);
    try{
      if(token&&workspaces){
        const result=await request('workspace/save',{ship,revision:edit.revision,pages:inherit?[]:pages});
        revision=result.revision;
      }else if(token)await request('mfd',{ship,slots:inherit?null:pages[0].slots});
      else localStorage.setItem('starlemetry.mfd.v2',JSON.stringify(next));
      if(original!==edit)return;
      layouts=next;edit=null;
      presetsSaved=Array.from(new Set([...presetsSaved,ship])).filter(s=>s!==shared&&(s!==ship||!inherit)).sort();
      if(ship===model||ship===shared&&!layouts[model])memory.set(model,page);
      sync(true);
      panel.focus();
      const message=inherit?'Layout reset.':'Layout saved · '+(ship===shared?'All vehicles':ship.replaceAll('_',' '));
      savedMessage=message;say(message,'accepted');
      feedback=setTimeout(()=>{
        savedMessage='';
        if(el('Message').textContent===message)say(explain());
      },3500);
    }catch(error){
      if(edit!==original)return;
      say(error.status===413?'Layout too large to save. Shorten the labels or remove a page.':
        error.status===409?'Layout changed on another display. Your draft was kept.':'Save failed. Your draft is still open.','error');
      if(workspaces&&error.status===409){
        try{
          const data=await request('workspace/read',{ship});
          if(edit===original&&panel.open){
            manager.conflict(ship,data.vehicle||data.shared||baseline(),()=>{
              if(edit!==original)return;
              installSnapshot(data,ship);owner=ship;draft(ship);
            });
          }
        }catch{/* The editable draft stays available even if the PC goes offline. */}
      }
    }finally{
      busy(false);paint(el('Message').textContent,el('Message').dataset.tone);
    }
  }
  el('Save').onclick=save;
  function cancel(){
    if(saving)return;
    edit=null;moving=null;owner=null;sync(true);
    panel.focus();
  }
  el('Cancel').onclick=cancel;
  panel.oncancel=e=>{
    if(remote||edit||panel.classList.contains('mfCockpit'))e.preventDefault();
    if(edit)cancel();
    else if(panel.classList.contains('mfCockpit'))cockpit(false);
  };
  panel.addEventListener('keydown',e=>{
    if(e.repeat&&['Enter',' '].includes(e.key)&&e.target.tagName==='BUTTON')e.preventDefault();
  });
  panel.addEventListener('close',()=>{
    if(panel.open)return;
    clearInterval(monitor);lock();cockpit(false);
    if(el('Pages').open)el('Pages').close();
    edit=null;moving=null;ready=false;owner=null;reading++;
  });
  document.addEventListener('visibilitychange',()=>{
    if(!panel.open)return;
    if(remote&&document.hidden)waitingForDisplay=true;
    sync(true);
  });
  window.addEventListener('pagehide',lock);
  if(remote)show('Close',false);
  async function open(view){
    if(panel.open||saving)return;
    combat=view==='combat';
    panel.showModal();adaptive?.start();ready=false;layouts=Object.create(null);context='';owner=null;
    sync(true);
    panel.scrollTop=0;
    clearInterval(monitor);
    monitor=setInterval(()=>{if(!document.hidden&&!api.mapOpen){sync();checkLayout();if(!freshFrame())readings()}},400);
    await readingTask;
  }
  let readingTask;
  function normalize(pages){
    for(const p of pages)upgrade([p.slots]);
    return pages;
  }
  function installSnapshot(data,ship){
    layouts=Object.create(null);
    if(data.shared)layouts[shared]=normalize(data.shared);
    if(data.vehicle)layouts[ship]=normalize(data.vehicle);
    revision=data.revision;presetsSaved=data.presets;
  }
  function loadLayouts(){
    const ship=owner=model,call=++reading;
    lastRevisionCheck=performance.now();
    ready=loadError=false;layouts=Object.create(null);
    readingTask=(async()=>{
      try{
        if(token&&workspaces){
          const data=await request('workspace/read',{ship});
          if(call!==reading||!panel.open)return;
          installSnapshot(data,ship);
        }else{
          const saved=!token&&localStorage.getItem('starlemetry.mfd.v2');
          const data=saved?null:token?await request('mfd'):JSON.parse(localStorage.getItem(local)||'{}');
          if(call!==reading||!panel.open)return;
          if(saved)Object.assign(layouts,JSON.parse(saved));
          else for(const [key,slots] of Object.entries(upgrade(data)))layouts[key]=[{title:'Main',slots}];
          presetsSaved=Object.keys(layouts).filter(k=>k!==shared).sort();
        }
        ready=true;paint();
      }catch{
        if(call!==reading||!panel.open)return;
        ready=false;loadError=true;lock();paint(explain(),'error');
      }
    })();
  }
  async function reconnect(session){
    if(!remote)return;
    lock();adaptive?.suspend();frame=null;owner=null;reading++;
    token=session.token;controls=session.controls;accessVersion=undefined;
    if(!edit)workspaces=!!session.workspaces;
    sync(true);
  }
  return api;
}
