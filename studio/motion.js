// Drive effects from the same validated frames as the instruments. The display
// clock advances only while motion plays. It never controls the SDK or recorder.
function createFlightMotion(){
  const art=flightArtwork(),reduce=matchMedia('(prefers-reduced-motion: reduce)');
  const help={
    minimal:'Static instruments and alerts. The model moves only when you control it or start a flyby.',
    immersive:'Responsive shields, instrument sweeps and a smooth quantum arrival.',
    cinematic:'Longer hologram scans, denser trails and a wider camera move on arrival.'
  };
  const levels=$('motionLevel');
  let cinema=false,enabled=false,phase='',start=0,jump=0,previous=null,stamp=null;
  let hits=[],charge=[],scan=null,assembled=null,pendingScan=false,air=false;
  const pings=[-Infinity,-Infinity,-Infinity];
  const controls=levels.querySelectorAll('input');
  function clearArt(){
    hits=[];charge=[];scan=null;pendingScan=false;air=false;pings.fill(-Infinity);
    $('shieldFX').removeAttribute('data-scan');
    for(const id of ['shieldFX','sceneFX','approachFX'])visible(id,false);
    delete body.dataset.atmospheric;
    body.classList.remove('instrumentBoot','phaseChange');
  }
  function reset(){
    clearArt();phase='';previous=stamp=null;assembled=null;
    visible('missileFrame',false);visible('missileText',false);
  }
  function setLevel(){
    const level=reduce.matches?'minimal':levels.querySelector(':checked').value;
    levels.disabled=reduce.matches;
    if(reduce.matches)controls[0].checked=true;
    body.dataset.motion=level;
    write('motionHelp',reduce.matches?'Reduced motion is on in your system settings. Decorative effects are disabled.':help[level]);
    enabled=level!=='minimal';cinema=level==='cinematic';
    clearArt();
    start=clock-6;
    if(recent&&phase)air=entry(recent,phase,lastDecision?.model);
    dirty=true;
  }
  let preferred=levels.querySelector(':checked').value;
  levels.addEventListener('change',()=>{preferred=levels.querySelector(':checked').value;setLevel()});
  reduce.addEventListener('change',()=>{
    for(const input of controls)input.checked=input.value===preferred;
    setLevel();
  });
  setLevel();
  function canAnimate(){
    return enabled&&!document.hidden&&playing;
  }
  function entry(s,phase,e){
    const f=s.flight;
    // Density is local to the vessel. It says nothing about a remote target
    // during a jump. Missing data or vacuum must never produce entry streaks.
    return enabled&&['cruise','approach','arrival'].includes(phase)&&!!e?.cloudLayer&&
      valid(f?.density)&&f.density>0&&valid(f.speed)&&f.speed>25&&valid(f.vsi)&&f.vsi<-.6&&f.landed===false;
  }
  function shieldChanges(before,after){
    if(!before||!after)return;
    const faces=sys=>[1,2,4].includes(sys.faces?.length)?sys.faces:[sys.shield];
    const a=faces(before),b=faces(after);
    if(a.length!==b.length||before.faces?.length!==after.faces?.length)return;
    b.forEach((v,i)=>{
      if(!valid(a[i])||!valid(v))return;
      const angle=b.length===1?null:[0,180,270,90][i];
      if(v>a[i]){
        const half=angle===null?178:180/b.length-3;
        const edge=(angle??0)+half*(bounded(v,0,1)*2-1);
        charge[i]={angle:(edge-90)*Math.PI/180,time:clock};
      }
      if(a[i]-v<.008)return;
      charge[i]=null;
      if(hits.some(h=>h.angle===angle&&clock-h.time<.26))return;
      hits=hits.filter(h=>h.angle!==angle);
      hits.push({angle,time:clock,color:v<.2?'#ff796d':v<.5?'#ffb152':'#29deff'});
    });
  }
  function observe(s,d,next,now,seeking){
    const pilot=d.mode!=='standby',online=s.status==='online';
    const id=pilot?s.shipClass||s.ship||'':'';
    const same=previous&&id===(previous.shipClass||previous.ship||'')&&previous.status==='online';
    const continuous=same&&now>=stamp&&now-stamp<=1000&&!seeking;
    const animated=canAnimate()&&!seeking;
    const missile=pilot&&hasAlert(s.systems?.alerts?.missile);
    visible('missileFrame',missile);
    const warningInView=['combat','systems','parked','approach'].includes(next)&&
      ($(next==='approach'?'cue':'alert').textContent==='Incoming missile');
    visible('missileText',missile&&!warningInView);
    if(!online){
      reset();previous=s;stamp=now;return;
    }
    if(animated&&previous?.status!=='online')body.classList.add('instrumentBoot');
    if(!same||seeking){
      hits=[];charge=[];assembled=null;scan=null;pendingScan=false;
    }
    if(phase!==next||seeking){
      const from=phase;
      phase=next;
      start=animated?clock:clock-6;
      if(next==='quantum')jump=start;
      if(next==='arrival'&&from!=='quantum')jump=clock-5;
      pings.fill(-Infinity);
      scan=null;pendingScan=false;hits=[];charge=[];
      if(animated)body.classList.toggle('phaseChange');
      dirty=true;
    }
    const systems=!$('systemsView').hidden;
    if(systems){
      if(continuous&&animated)shieldChanges(previous.systems,s.systems);
      // Do not obscure a combat readout while the display changes to defense.
      if(missile||hits.length||phase==='combat'){scan=null;pendingScan=false;}
      else if(assembled!==id){
        assembled=id;
        pendingScan=enabled&&!seeking&&!document.hidden;
        if(pendingScan&&instrumentShip&&$('shipPlan').dataset.ship===instrumentShip.id)
          ready(recentScans.get(instrumentShip.scan));
      }
    }
    if(phase==='approach'&&continuous&&animated&&s.flight?.vsi<-.1){
      const a=radarOf(previous.flight),b=radarOf(s.flight);
      if(valid(a)&&valid(b))for(const [i,h] of [20,10,5].entries())
        if(a>h&&b<=h&&clock-pings[i]>1)pings[i]=clock;
    }
    const active=entry(s,next,d.model);
    if(active!==air){air=active;dirty=true;}
    previous=s;stamp=now;
  }
  function ready(bytes){
    if(!pendingScan||!bytes||!canAnimate()||$('systemsView').hidden)return;
    pendingScan=false;
    art.survey(bytes,cinema);scan=clock;
    dirty=true;
  }
  function cameraMove(view){
    if(!enabled||!['align','quantum','arrival'].includes(phase))return;
    const t=clock-start,scale=cinema?1:.58;
    const transit=.81-.05*scale;
    if(phase==='arrival'){
      // Start at the jump framing, arc around the target and settle at the atlas view.
      const progress=bounded(t/(cinema?2.45:1.65),0,1);
      const ease=progress*progress*(3-2*progress);
      const arc=scale*Math.sin(Math.PI*ease);
      view.radius*=transit+(1-transit)*ease;
      view.angle+=.17*arc;
      view.pitch+=.1*arc;
    }else{
      view.radius*=phase==='align'?.81:.81+(transit-.81)*bounded(t/.54,0,1);
    }
  }
  function draw(view){
    const age=clock-start;
    if(!enabled||!previous)return;
    if(!playing&&!playback){clearArt();return;}
    if(playing&&pendingScan&&instrumentShip&&$('shipPlan').dataset.ship===instrumentShip.id)
      ready(recentScans.get(instrumentShip.scan));
    const drive=phase==='align'||phase==='quantum'||phase==='arrival'&&age<(cinema?3.6:2.2);
    const needsScene=drive||air;
    if(needsScene&&view){
      body.toggleAttribute('data-atmospheric',air);
      art.scene(view,phase,age,clock-jump,previous,cinema,!!wanted&&!!model,air);
    }else{
      visible('sceneFX',false);delete body.dataset.atmospheric;
    }
    const scanDuration=cinema?2.9:1.94;
    if(scan!==null&&clock-scan>=scanDuration)scan=null;
    hits=hits.filter(h=>clock-h.time<(cinema?1.48:1.1));
    if(!$('systemsView').hidden&&(scan!==null||hits.length||charge.some(c=>c&&clock-c.time<.38))){
      art.defense(hits,charge,scan===null?null:(clock-scan)/scanDuration,clock,cinema);
    }else{
      visible('shieldFX',false);$('shieldFX').removeAttribute('data-scan');
    }
    const height=radarOf(previous.flight);
    if(phase==='touchdown'||phase==='approach'&&valid(height)&&height<=200)
      art.landing(height,phase==='touchdown',age,pings,clock,cinema,$('instruments').dataset.level);
    else visible('approachFX',false);
  }
  function restore(level){
    if(!Object.hasOwn(help,level))return;
    preferred=level;
    for(const input of controls)input.checked=input.value===preferred;
    setLevel();
  }
  return {observe,reset,ready,cameraMove,draw,restore,get choice(){return preferred},get moving(){return enabled}};
}
