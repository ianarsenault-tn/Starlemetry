// Quality controls the expensive 3D canvas. SDK sampling, replay and HTML stay independent.
const qualityPresets={
  eco:{pixels:1350000,scale:1,fps:20,fly:30,detail:0},
  balanced:{pixels:3200000,scale:1.7,fps:30,fly:60,detail:1},
  high:{pixels:8300000,scale:2,fps:45,fly:60,detail:2}
};
let quality=qualityPresets.balanced,detailPhase='';
function setupOperations(){
  const select=$('quality');
  function apply(){
    quality=qualityPresets[select.value]||qualityPresets.balanced;
    write('qualityHelp','3D view up to '+(quality.pixels/1e6).toFixed(1)+' megapixels at '+quality.fps+' fps. Telemetry stays at the game rate.');
    fit();
  }
  apply();
  setupDisplayPreferences(apply);
  $('adjustFinal').onclick=openFlightSettings;
  $('combatDetail').onclick=()=>{
    detailPhase=detailPhase===body.dataset.phase?'':body.dataset.phase;
    redrawDeck();
  };
}
const sceneProfiles={
  'Port Tressler':{yaw:1.08,pitch:.60,tilt:-.9,scale:1.47,sun:.84},
  Wala:{scale:1.09,sun:.19,terrain:1},
  microTech:{terrain:2},ArcCorp:{terrain:3},Crusader:{terrain:4},Hurston:{terrain:5}
};
function sceneProfile(e){return sceneProfiles[e?.name]||{};}
function deltaText(n){
  return valid(n)?n===0?'Steady':(n>0?'+':'−')+num(Math.abs(n),Number.isInteger(n)?0:1)+' pts':'—';
}
function vehicleReadings(s,d,active){
  const x=active&&s.systems||{},f=active&&s.flight||{};
  const mode=active?(s.operatorMode??x.seat):null;
  const modes=['—','Inactive','Flight','Gunnery','Turret','Missiles','Scanning','Mining','Quantum nav','Refueling',null,'Salvage'];
  return {
    road:valid(f.speed)?measure(f.speed*3.6,'km/h',1):'—',
    doors:['—','Open','Closed'][x.doors]||'—',locks:['—','Unlocked','Locked'][x.locks]||'—',
    lights:x.lights==null?'—':x.lights?'On':'Off',
    activity:modes[mode]||'—',work:valid(d?.workMs)?eta(Math.floor(d.workMs/1000)):'—',
    shieldDelta:deltaText(d?.damage?.shield),healthDelta:deltaText(d?.damage?.health)
  };
}
function conditionReadout(key,value,change){
  const name=key==='shield'?'Shield':'Health';
  const group=$(key+'Focus'),prev=valid(change)&&valid(value)?bounded(value-change/100,0,1):null;
  write('combat'+name,percent(value));
  group.classList.toggle('falling',change<0);
  group.classList.toggle('critical',valid(value)&&value<.2);
  group.querySelector('i').style.width=valid(prev)?prev*100+'%':'0';
  group.querySelector('b').style.width=valid(value)?bounded(value,0,1)*100+'%':'0';
  write('prior'+name,valid(prev)?percent(prev)+' two seconds ago':valid(value)?'2 s change':'Unavailable');
  write('delta'+name,deltaText(change));
}
function operationsDisplay(s,d,phase,issue){
  const x=s.systems||{},f=s.flight||{};
  const focus=phase==='combat'&&detailPhase!==phase;
  const parked=phase==='parked'&&detailPhase!==phase;
  const work=d.mode==='operations'&&phase!=='systems';
  if(!work){
    const master=['','Navigation','SCM','Stealth'][x.master],place=placeName(d.at.place);
    const tag=d.phase==='parked'?'On pad':d.phase==='combat'?'Combat systems':'Ship systems';
    const hit=hasAlert(x.alerts?.hit)&&!hasAlert(x.alerts?.missile);
    const status=master?master+(x.spooled===false?' · Spooling':''):place||'Flight deck';
    write('vessel',(!s.ship||s.ship===s.shipClass)&&instrumentShip?instrumentShip.name:s.ship||s.shipClass||'Ship systems');
    write('systemsTag',focus?(master?'Combat / '+(x.master===1?'NAV':master):'Combat'):tag);
    write('master',focus&&hit?'Weapon type unknown':focus&&master&&x.spooled!==false?'':status);
    write('alert',issue?.text||(d.phase==='combat'?x.seat===5?'Missile mode':x.seat===3?'Gunnery mode':'Defense watch':
      place&&master?place:'System overview'));
  }
  body.classList.toggle('damageView',focus);
  visible('powerSection',!focus&&!parked&&!work);visible('loadout',!focus&&!work);
  visible('shieldFocus',focus);visible('healthFocus',focus);
  visible('operation',work);visible('checks',parked||work);
  const guns=$('weaponDetails'),parent=focus?$('healthFocus'):$('weaponsReady').parentNode;
  if(guns.parentNode!==parent){
    if(focus)parent.append(guns);else parent.prepend(guns);
    guns.firstChild.textContent=focus?'Weapon details ':'Ready ';
  }
  if(focus){
    conditionReadout('shield',x.shield,d.damage?.shield);
    conditionReadout('health',x.health,d.damage?.health);
    const faces=d.damage?.faces||[];
    const losses=faces.map((n,i)=>n<0?['Front','Rear','Left','Right'][i]+' '+deltaText(n):'').filter(Boolean);
    write('faceLoss',losses.join('  ·  '));
    const fault=alertName({...x.alerts,hit:0,missile:0});
    write('systemIssue',fault?.text!==$('alert').textContent?fault?.text||'':'');
  }
  if(!parked&&!work)return;
  const v=vehicleReadings(s,d,true);
  const flag=n=>n==null?'—':n?'On':'Off';
  const check=(field,text,warning)=>{
    write(field,text);$(field).classList.toggle('caution',!!warning);
  };
  write('checkLabel',parked?'Preflight':'Vehicle systems');
  check('checkDoors',v.doors,x.doors===1);
  check('checkLocks',v.locks,x.locks===1);check('checkLights',v.lights);
  check('checkPower',flag(x.power?.plant),x.power?.plant===false);
  check('checkEngines',flag(x.power?.engines),x.power?.engines===false);
  visible('checkGearRow',s.vehicleType===1);
  check('checkGear',gearName(f.gear),parked&&f.gear===1);
  check('checkFuel',percent(f.h2),valid(f.h2)&&f.h2<.15);
  visible('checkQtRow',valid(f.qfuel)||parked);
  check('checkQt',percent(f.qfuel),valid(f.qfuel)&&f.qfuel<.15);
  if(!work)return;
  const task=!!d.activity;
  write('vessel',s.ship||s.shipClass||operationNames[phase]);
  write('systemsTag',operationNames[phase]);
  write('master',s.role===1?'Pilot / driver':s.role===2?'Gunner':'Operator');
  write('alert',issue?.text||(task?'Mode active':v.activity!=='—'?v.activity:'Driving'));
  write('workTitle',task?'Time in mode':'Travel speed');
  write('workValue',task?v.work:v.road);
  write('workLocation',placeName(d.at.place)||d.at.system||'');
  visible('workSpeedRow',task);
  write('workSpeed',s.vehicleType===1?measure(f.speed,'m/s',1):v.road);
  write('workHeading',valid(f.heading)?num(Math.round(f.heading)%360)+'°':'—');
  write('workShield',percent(x.shield));write('workHealth',percent(x.health));
}
