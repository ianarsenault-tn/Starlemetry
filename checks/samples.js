// Loaded explicitly by the browser checks, never by the dashboard.
let demoShip=shipIndex.resolve({shipClass:'DRAK_Cutlass_Black'}),simTime=0;
const demoStages=[0,3,6,12,16,21,25,35,39,55,62,66];
function rehearsalSample(t){
  const target=selected,origin=catalog.find(e=>e.name===target.parent&&!e.style)||
    catalog.find(e=>e.system===target.system&&!e.style&&e!==target);
  const at=t<35?origin:target;
  const u=Math.max(0,66-t),spare=Math.max(0,35-t),out=t>=6&&t<12;
  const surfaceVehicle=!!demoShip.vehicle;
  const combat=!surfaceVehicle&&t>=16&&t<21,park=t<6||t>=66,final=t>=39&&t<66;
  const radar=park?0:out?8*(t-6)**2:final?1.2*u+.7*u*u:null;
  const v=out?16*(t-6):final?-1.2-1.4*u:0;
  const gear=t<8?3:t<10?4:t<39?1:t<41?2:3;
  const f={speed:park?0:out?18*(t-6):final?Math.hypot(v,.15*u*u):combat?235:t<35?375:140,
    heading:284.8,vsi:v,radar,msl:radar===null||at?.style?null:428+radar,
    density:!at?.cloudLayer||radar===null?0:at.atmosphere==='thin'?.14:.93,
    gear,vtol:gear,landed:park,coupled:true,boost:.92,qfuel:.74-.08*bounded((t-25)/10,0,1),h2:.86-.03*t/66};
  Object.assign(f,{g:park?1:out?2.6:combat?3.7+Math.sin(t*3):final?1.12:1.04,peak:t<6?1:t<16?2.8:5.2,
    cruise:t>=12&&t<16,limiter:!combat,safe:true,safeOverride:true,boosting:out,critical:combat&&t>=18&&t<20});
  if(combat)f.boost=f.critical?.024:t>=20?.21:.15;
  const q={state:t<21?2:t<25?3:t<35?4:t<37?5:2,dest:t>=21&&t<35?{name:target.name,id:target.alias.find(a=>a.includes(' Gateway ('))||target.name}:null,
    spool:bounded((t-21)/2.6,0,1),calibration:bounded((t-21)/4,0,1),
    eta:t>=25&&t<35?spare:null,meters:t>=25&&t<35?spare**1.4*387000000:null};
  const systems={master:combat?2:1,spooled:true,seat:combat?5:2,health:combat?.93:1,shield:combat?.71:1,
    faces:demoShip.quadrant?(combat?[.76,.9,.32,.86]:[1,1,1,1]):[combat?.71:1],alerts:combat?{missile:t>17?6:1,shields:3}:null,
    doors:park?1:2,locks:park?1:2,lights:t>=39,
    power:{plant:true,engines:true,weapons:combat,cooling:true,life:true,gravity:true,sensors:true,shields:true,emitters:true},
    weapons:{preset:'Primary group',ready:combat?4:0,total:4,decoys:36,noise:5}};
  systems.weapons.mounts=['Laser repeater','Laser repeater','Ballistic cannon','Ballistic cannon'].map(name=>({
    name,powered:combat,ready:combat,selected:true
  }));
  if(t>=17.8){systems.weapons.decoys=5;systems.weapons.noise=2;}
  if(combat&&t>=17.8){
    // One isolated loss and a subsequent recovery for both shield layouts.
    const recharge=bounded((t-19)/1.9,0,1);
    systems.faces[demoShip.quadrant?2:0]=.16+recharge*.56;
    systems.shield=systems.faces.reduce((sum,value)=>sum+value,0)/systems.faces.length;
  }
  const foot=t<3;
  const tool=demoShip.tool||(/prospector|mole|golem/i.test(demoShip.id)?7:/vulture|reclaimer|fortune/i.test(demoShip.id)?11:null);
  if(surfaceVehicle){
    const moving=t>5&&t<55&&!(tool&&t>=12&&t<45);
    Object.assign(f,{landed:demoShip.vehicle===2,radar:demoShip.vehicle===3?1.6:0,msl:458,
      speed:moving?8+4*Math.sin(t*.6):0,vsi:0,gear:null,vtol:null,qfuel:null,boost:null,
      boostState:null,critical:null,boosting:null,g:null,peak:null,cruise:null,coupled:null,limiter:null,
      safe:null,safeOverride:null,heading:(280+t*2)%360});
    Object.assign(systems,{master:null,seat:tool&&t>=12&&t<45?tool:2,alerts:null,weapons:null,
      shield:null,faces:[],health:1,doors:t<6?1:2,locks:t<6?1:2,lights:t>5});
  }else if(tool&&t>=12&&t<16)systems.seat=tool;
  const start=1800000000000;
  return {status:'online',game:3,ship:foot?null:demoShip.name,shipClass:foot?null:demoShip.id,vehicleType:foot?null:(demoShip.vehicle||1),
    gameTimeMs:start+Math.round(1000*t),
    mission:surfaceVehicle?null:{title:'Priority delivery',objective:(t<6?'Board the ship':t<35?'Deliver cargo to '+target.name:
      t<66?'Land at '+target.name:'Unload the cargo'),done:t<6?0:t<35?1:2,total:3,ends:start+555000},
    vitals:{oxygen:.98,health:.97,food:.71,water:.83,pulse:Math.round((combat?106:78)+2*Math.sin(t)),core:36.9,radiation:0},
    performance:{fps:92+4*Math.sin(t),server:28.4,ping:31+2*Math.cos(t),loss:.12,gpu:9.2+.4*Math.sin(t),used:7890,budget:12288},
    role:foot?0:1,seated:!foot,places:[{name:target.system},{name:(surfaceVehicle?target:at)?.name||target.system}],
    surroundings:foot?((surfaceVehicle?target:at)?.name==='Wala'?
      {air:false,gravity:.36,temp:-5.7,pressure:.03,eva:false}:{air:true,gravity:1,temp:20.5,pressure:1,eva:false}):null,
    systems:foot?null:systems,flight:foot?null:f,qt:foot||surfaceVehicle?null:q};
}
function sampleFrame(seek=false){
  const s=rehearsalSample(simTime),now=1000*simTime;
  s.seq=Math.round(now);
  observeFlight(s,dataFrame(s,now,null,seek),now);
}
function startSamples(animate=false){
  director.reset();flightFx.reset();resetFlightLog();
  simTime=0;pause(!animate);sampleFrame();
  if(!animate)return;
  // Follow the renderer clock so tests can pause and resume motion.
  let prev=clock;
  function tick(){
    if(clock>prev){
      simTime=Math.min(66,simTime+clock-prev);
      prev=clock;sampleFrame();
    }
    if(simTime<66)requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}
function advanceDemo(){
  const next=demoStages.find(t=>t>simTime+.001)??66;
  previousHeight=null;
  // Prime the real phase detector and trend before jumps in rehearsal time.
  for(let t=simTime+.1;t<next-.01;t+=.1){
    const s=rehearsalSample(t),d=director.step(s,t*1000);
    if(!s.flight||['quantum','align','landed'].includes(d.mode))historyV.length=0;
    else historyV.push([t*1000,s.flight.vsi]);
  }
  simTime=next;sampleFrame(true);
}
