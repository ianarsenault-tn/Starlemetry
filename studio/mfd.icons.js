// Shared by the dashboard and the paired browser.
// Only authored geometry is inserted here. Catalog labels stay in textContent.
const mfdIcons=(()=>{
  const path=(d,cls='')=>'<path class="'+cls+'" d="'+d+'"/>';
  const circle=(x,y,r,cls='')=>'<circle class="'+cls+'" cx="'+x+'" cy="'+y+'" r="'+r+'"/>';
  const group=(cls,contents)=>'<g class="'+cls+'">'+contents+'</g>';
  const arrow=up=>path(up?'M3 20V11m-2.5 3 2.5-3 2.5 3':'M3 11v9m-2.5-3 2.5 3 2.5-3','mfArrow');
  // Strut and tire rotate as one assembly around the trunnion. The small
  // outer bay door can still move independently of the reported position.
  const gear=path('M3 9V5h26v4M6 5l4 5 4-5')+
    path('M29 9v7','mfHatch')+
    group('mfStrut',path('M10 11v7.5m3-6.5 3.5 4-3.5 4')+
      circle(10,23.5,5)+circle(10,23.5,1.7,'mfSolid'))+
    circle(10,10,1.8,'mfJoint')+path('M19 8h5','mfTick');
  const lamp=path('M18 6q-5 10 0 20c7 0 12-4 12-10S25 6 18 6Z','mfLens')+
    path('M22 10q-3 6 0 12','mfFilament')+path('M12 8 3 5m8 8L2 12m9 7-9 1m10 4-9 3','mfBeams');
  const lock=path('M10 14V9a6 6 0 0 1 12 0v5','mfShackle')+
    path('M7 14h18v14H7z','mfPane')+circle(16,20,1.5,'mfSolid')+path('M16 21v3');
  const door=path('M3 27V9l5-5h16l5 5v18M3 27h26M13 8h6')+
    path('M15 11H9v13h6ZM12 16v3','mfLeft mfPane')+
    path('M17 11h6v13h-6Zm3 5v3','mfRight mfPane');
  const power=path('M16 3v12','mfStem')+path('M9 7a12 12 0 1 0 14 0','mfCircuit');
  const orbit=path('M3 11V6h6m14 0h6v5M3 21v5h6m14 0h6v-5');
  const art={
    ping:circle(16,16,12)+circle(16,16,7,'mfFine')+circle(16,16,1.5,'mfSolid')+
      group('mfRotor',path('M16 16 22 5')+path('M16 16V4a12 12 0 0 1 6 1.6Z','mfShade'))+
      circle(9,21,1.5,'mfSolid mfContact')+circle(23,17,1.3,'mfSolid mfContact'),
    gear,deploy:gear+arrow(false),retract:gear+arrow(true),
    lights:lamp,lightsOn:lamp+path('M24 3h6m-3-3v6','mfSign'),lightsOff:lamp+path('M24 3h6','mfSign'),
    dock:group('mfLeft',path('M2 10h4l4-4h2v20h-2l-4-4H2m4-12v12'))+
      group('mfRight',path('M30 10h-4l-4-4h-2v20h2l4-4h4m-4-12v12'))+
      path('M16 4v4m0 5v6m0 5v4','mfFine'),
    lock,unlock:lock+path('M2 6h5m-3-3-3 3 3 3','mfSign'),
    close:door,open:door+path('M10 8h12','mfSign'),
    ready:group('mfCraft',path('M16 3 4 22l12-5 12 5Z','mfPane')+path('M16 10v4'))+
      path('M10 23v3m6-5v8m6-6v3','mfExhaust'),
    limit:path('M4 23a14 14 0 1 1 24 0M5 14l3 1m1-7 2 3m5-5v3m7-1-2 3m6 3-3 1M10 27h12')+
      path('M16 19v-7','mfNeedle')+circle(16,19,2,'mfSolid'),
    power,powerOn:power+path('M13 22l3-3 3 3','mfSign'),powerOff:power+path('M13 19l3 3 3-3','mfSign'),
    hail:path('M6 6q-6 10 0 20M26 6q6 10 0 20')+
      path('M9 13v6','mfWave1')+path('M13.5 8v16','mfWave2')+
      path('M18.5 11v10','mfWave3')+path('M23 14v4','mfWave4'),
    mining:path('M3 26l4-10 7-3 6 6 5 8H8ZM7 16l6 6 7-3m-7 3-2 5','mfPane')+
      path('M20 4h8v8M23 4l5 5')+path('M25 7 16 16','mfLaser')+path('M10 5l2 4m4-6v4M4 10l4 1','mfSpark'),
    salvage:group('mfHead',path('M12 6l4-2 5 3v6l-5 3-5-3V7Z','mfPane')+circle(16,10,1,'mfSolid'))+
      path('M5 6 3 13l8 9 5-3 5 3 8-9-2-7M11 22v5m10-5v5','mfFork')+path('M8 28h16'),
    scan:orbit+path('M9 13l7-4 7 4v7l-7 4-7-4ZM9 13l7 4 7-4m-7 4v7','mfFine')+
      path('M4 16h24','mfScan'),
    drive:circle(16,16,13,'mfFine')+path('M7 17l9-10 9 10-9-4Z','mfWarp')+
      path('M9 22l7-4 7 4m-10 3 3-2 3 2','mfWake'),
    cruise:path('M3 7h26M3 25h26M3 16h5m16 0h5')+path('M11 11l5 5-5 5m6-10 5 5-5 5','mfCourse'),
    coupled:group('mfLeft',path('M13 10H9a6 6 0 1 0 0 12h4'))+
      group('mfRight',path('M19 10h4a6 6 0 1 1 0 12h-4'))+path('M10 16h12','mfBridge'),
    eject:path('M4 26v3h24v-3M9 24h14')+path('M9 11l7-7 7 7m-7-6v14m-6-4 3 4h6l3-4','mfSeat'),
    destruct:path('M16 3 2 27h28Z')+path('M16 11v7m0 4v.5','mfAlert'),
    cargo:path('M3 10V4h26v6M4 24h5m14 0h5')+
      path('M9 12l7-4 7 4v8l-7 4-7-4ZM9 12l7 4 7-4m-7 4v8','mfCrate'),
    empty:path('M7 16h18M16 7v18')
  };
  const symbols={
    v_invoke_ping:'ping',v_toggle_landing_system:'gear',v_deploy_landing_system:'deploy',
    v_retract_landing_system:'retract',v_lights:'lights',v_lights_on:'lightsOn',v_lights_off:'lightsOff',
    v_toggle_docking_request:'dock',v_lock_all_doors:'lock',v_unlock_all_doors:'unlock',
    v_close_all_doors:'close',v_open_all_doors:'open',v_flightready:'ready',
    v_ifcs_speed_limiter_toggle:'limit',v_ifcs_cruise_mode_toggle:'cruise',
    v_ifcs_toggle_vector_decoupling:'coupled',v_power_set_on:'powerOn',v_power_set_off:'powerOff',
    v_target_hail:'hail',v_toggle_qdrive_engagement:'drive',v_toggle_mining_laser_type:'mining',
    v_salvage_toggle_gimbal_mode:'salvage',v_scanning_trigger_scan:'scan',v_eject:'eject',
    v_self_destruct:'destruct',v_jettison_volatile_cargo:'cargo'
  };
  // An unknown SDK action can borrow an instrument by family, but never its
  // reported state. Only the explicit bindings below may latch an indicator.
  const families={radar:'ping',light:'lights',radio:'hail',door:'close',flight:'ready',
    gear:'gear',speed:'limit',eject:'eject',scan:'scan',drive:'drive',power:'power',
    mining:'mining',salvage:'salvage',lock:'lock'};
  function bind(button,action){
    const name=action?.name.toLowerCase()||'';
    let glyph='empty';
    if(action)glyph=Object.hasOwn(symbols,name)?symbols[name]:
      families[action.icon]||(/power/i.test(action.category)?'power':'other');
    const icon=button.querySelector('svg');
    if(icon.dataset.key===name&&button.dataset.glyph===glyph)return;
    icon.dataset.key=name;
    button.dataset.glyph=glyph;
    button.classList.remove('mfLit','mfTravel');
    delete button.dataset.reading;
    icon.setAttribute('viewBox','0 0 32 32');
    // No live SDK string is interpolated into SVG.
    icon.innerHTML=art[glyph]||'<g transform="translate(4 4)">'+
      path(actionPaths[action.icon]||actionPaths.generic,'mfOther')+'</g>';
  }
  function readings(f,x){
    const gear=['','Up','Deploying','Down','Retracting'][f.gear];
    const lock=['','Unlocked','Locked'][x.locks],door=['','Open','Closed'][x.doors];
    const flag=(v,on='On',off='Off')=>v===true?on:v===false?off:'';
    const lights=flag(x.lights);
    return {v_lights:lights,v_lights_on:lights,v_lights_off:lights,
      v_toggle_landing_system:gear,v_deploy_landing_system:gear,v_retract_landing_system:gear,
      v_lock_all_doors:lock,v_unlock_all_doors:lock,v_close_all_doors:door,v_open_all_doors:door,
      v_ifcs_speed_limiter_toggle:flag(f.limiter),v_ifcs_cruise_mode_toggle:flag(f.cruise),
      v_ifcs_toggle_vector_decoupling:flag(f.coupled),v_toggle_qdrive_engagement:flag(x.spooled,'Spooled','Idle')};
  }
  function reflect(button,reading){
    const old=button.dataset.reading;
    if(old===(reading||undefined))return;
    // Do not play a deployment on first contact or when a signal disappears.
    button.classList.toggle('mfTravel',!!(old&&reading));
    if(reading)button.dataset.reading=reading;
    else delete button.dataset.reading;
    button.classList.toggle('mfLit',['On','Down','Closed','Locked','Spooled'].includes(reading));
  }

  // Finite, interruptible cues acknowledge RPC acceptance only. Never change the
  // switch, wheel, lamp, door or lock position in anticipation of telemetry.
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const running=new Set();
  function cancel(){
    for(const animation of running)animation.cancel();
    running.clear();
  }
  reduced.addEventListener('change',cancel);
  function acknowledge(button){
    if(reduced.matches||document.hidden||document.body.matches('[data-motion=minimal],.motionPaused'))return;
    const icon=button.querySelector('svg');
    if(!icon?.animate)return;
    const scale=document.body.dataset.motion==='cinematic'?1.25:1;
    const cue=(selector,frames,ms=550,delay=0)=>{
      for(const part of icon.querySelectorAll(selector)){
        const animation=part.animate(frames,{duration:ms*scale,delay:delay*scale,easing:'cubic-bezier(.3,.04,.23,1)'});
        running.add(animation);
        animation.onfinish=animation.oncancel=()=>running.delete(animation);
      }
    };
    const move=(part,values,ms,delay)=>cue(part,{transform:values},ms,delay);
    const flash=(part,ms,delay)=>cue(part,{opacity:[.2,1,.4,1]},ms,delay);
    const slide=(part,x,ms)=>move(part,['none','translateX('+x+'px)','none'],ms);
    const glyph=button.dataset.glyph;
    switch(glyph){
      case 'ping':
        move('.mfRotor',['rotate(0deg)','rotate(360deg)'],810);
        cue('.mfContact',{opacity:[.25,1,.35,1],transform:['scale(.7)','scale(1.7)','scale(1)']},620,150);break;
      case 'gear':case 'deploy':case 'retract':
        cue('.mfTick',{strokeWidth:[2,4,2],opacity:[.45,1,.52]},480);
        move('.mfArrow',['none','translateY('+(glyph==='deploy'?3:-3)+'px)','none'],380);break;
      case 'lights':case 'lightsOn':case 'lightsOff':
        // Only the rim responds to the command. Light spill is exclusively state driven.
        cue('.mfLens',{strokeDasharray:['1 64','58 64']},360);break;
      case 'dock':
        slide('.mfLeft',2.8,740);slide('.mfRight',-2.8,740);flash('.mfFine',400,180);break;
      case 'lock':case 'unlock':
        move('.mfSolid',['none','scale(1.7)','none'],330);break;
      case 'close':case 'open':
        cue('.mfPane',{fillOpacity:[.08,.55,.08]},390);break;
      case 'ready':
        move('.mfCraft',['none','translateY(1px)','translateY(-2px)','none'],630);
        cue('.mfExhaust',{transform:['scaleY(.25)','scaleY(1.35)','scaleY(1)'],opacity:[.3,1,.6]},560,60);break;
      case 'limit':flash('path:first-child',460);break;
      case 'power':case 'powerOn':case 'powerOff':
        cue('.mfCircuit',{strokeDasharray:['0 80','68 80'],strokeDashoffset:glyph==='powerOff'?[0,68]:[0,0]},640);
        flash('.mfStem',340,100);break;
      case 'hail':
        for(let i=1;i<=4;i++)move('.mfWave'+i,['scaleY(.4)','scaleY(1.2)','scaleY(.3)','scaleY(1)'],510,i*70);break;
      case 'mining':
        cue('.mfLaser',{strokeDasharray:['0 15','14 15'],strokeWidth:[1,3.6,2]},380);
        cue('.mfSpark',{opacity:[0,1,0,1],transform:['scale(.55)','scale(1.2)','scale(1)']},420,150);break;
      case 'salvage':
        move('.mfHead',['rotate(0deg)','rotate(-34deg)','rotate(26deg)','rotate(0deg)'],860);
        move('.mfFork',['none','scaleX(.78)','none'],540,95);break;
      case 'scan':
        move('.mfScan',['translateY(-9px)','translateY(9px)','none'],720);flash('.mfFine',430,220);break;
      case 'drive':move('.mfWake',['none','translateY(3px)','none'],520);break;
      case 'cruise':slide('.mfCourse',4,470);break;
      case 'coupled':flash('.mfBridge',450);break;
      case 'eject':move('.mfSeat',['none','translateY(-6px)','none'],440);break;
      case 'cargo':move('.mfCrate',['none','translateY(6px)','none'],560);break;
      case 'destruct':flash('.mfAlert',500);break;
      default:cue('.mfOther',{strokeDasharray:['2 6','12 1','48 0']},500);
    }
  }
  return {bind,readings,reflect,acknowledge,cancel};
})();
