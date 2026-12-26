;
// Flight is a read-only instrument. It has no command transport or unlock ticket.
// The desktop director handles debounce, lift-off, contact and descent estimates.
// Only the lazy map renderer needs the location directory.
function mobileFlight(){
  const director=flightDirector({locate:()=>({}),destination:()=>({})});
  let last,stamp,decision;
  function reset(){director.reset();last=stamp=decision=null}
  function sample(frame,t){
    if(!frame||frame.status!=='online'||frame.game!==3||!frame.seated||
       frame.role!==1||frame.vehicleType!==1){
      reset();return null;
    }
    // The bridge sends the SDK's unsigned 64-bit counter as decimal text.
    // Normalize once so ordering and duplicate detection use the same value.
    const raw=frame.seq;
    const valid=typeof raw==='string' ? /^\d{1,20}$/.test(raw) : Number.isSafeInteger(raw);
    if(!valid){reset();return null}
    const seq=BigInt(raw);
    if(seq<0n||seq>0xffffffffffffffffn){reset();return null}
    if(last!=null&&(seq<last||t-stamp>1000||t<stamp))reset();
    if(decision&&last===seq)return decision;
    const jump=frame.route?.jump;
    const qt=jump?{...jump,dest:{name:jump.name}}:null;
    const d=director.step({...frame,qt},t);
    const page=['align','quantum'].includes(d.mode)?'quantum':
      d.mode==='approach'||d.phase==='touchdown'?'landing':'cruise';
    last=seq;stamp=t;
    return decision={...d,page,jump};
  }
  return {reset,sample};
}
function mobileWarning(d,f,prefs,issue=null){
  if(!d)return '';
  if(issue?.level==='danger'||!f)return issue?.text||'';
  if(d.phase==='approach'){
    const r=radarOf(f);
    if(prefs.gear&&(f.gear===1||f.gear===4)&&r!==null&&r<=500&&f.vsi<-.6)return 'Gear up on approach';
    if(prefs.sink&&r!==null&&r<=150&&Number.isFinite(f.vsi)&&f.vsi<=-prefs.sink)return 'High descent rate';
  }
  if(issue)return issue.text;
  if(prefs.fuel){
    const low=v=>Number.isFinite(v)&&v>=0&&v<=prefs.fuel/100;
    if(low(f.h2))return 'Low hydrogen fuel';
    if(low(f.qfuel))return 'Low quantum fuel';
  }
  return '';
}

// A released lock is never a promise that a platform will grant a new one.
function displayWake(provider,visible,report){
  let enabled=false,held=null,busy=false;
  const wanted=()=>enabled&&visible();
  function update(){
    if(!provider)return report('Screen wake lock is unavailable in this browser.');
    if(!wanted()){
      const old=held;held=null;
      if(old)old.release().catch(()=>{});
      report(enabled?'Paused while this page is hidden.':'Uses more battery. Applies to all tabs on this display.');
      return;
    }
    if(held||busy)return;
    busy=true;
    report('Requesting screen wake lock…');
    provider.request('screen').then(lock=>{
      busy=false;
      if(!wanted()){lock.release().catch(()=>{});return}
      held=lock;
      report('Screen stays awake while this page is visible.');
      lock.addEventListener('release',()=>{
        if(held!==lock)return;
        held=null;report('Your device released the screen. Toggle to try again.');
      },{once:true});
    }).catch(()=>{
      busy=false;
      if(wanted())report('Your device declined. Check power saving or toggle to retry.');
    });
  }
  return value=>{enabled=value;update()};
}

function setupMobileFlight({panel,el,set,loadAtlas,redraw}){
  const options=el('Options'),form=options.querySelector('form'),fields=form.elements;
  const storage='starlemetry.flight-display.v1';
  const phases={auto:'Auto',cruise:'Cruise',landing:'Landing',quantum:'Quantum'};
  const prefs={mode:'auto',minor:true,gear:true,sink:5,fuel:15,awake:false};
  try{
    const saved=JSON.parse(localStorage.getItem(storage));
    for(const k of ['gear','minor','awake'])if(typeof saved?.[k]==='boolean')prefs[k]=saved[k];
    if(Object.hasOwn(phases,saved?.mode))prefs.mode=saved.mode;
    for(const k of ['fuel','sink'])if([...fields[k].options].some(o=>+o.value===saved?.[k]))prefs[k]=saved[k];
  }catch{el('PrefsStatus').hidden=false}
  const fragment=el('Adaptive').content.cloneNode(true);
  el('Edit').after(fragment.querySelector('#mfMode'));
  el('Vehicle').before(fragment.querySelector('#mfAdvisory'));
  el('Flight').before(fragment);
  const mode=el('Mode'),vista=el('Vista'),warning=el('Advisory');
  const director=mobileFlight(),valid=Number.isFinite,dash='—';
  let key='',preview=null,page='',active=false;
  const wake=displayWake(navigator.wakeLock,()=>panel.open&&!document.hidden,
    message=>set(el('WakeStatus'),message));
  fields.awake.disabled=!navigator.wakeLock;
  function apply(){
    set(el('ModeLabel'),phases[prefs.mode]);
    mode.dataset.locked=String(prefs.mode!=='auto');
    mode.setAttribute('aria-label','Flight view and warnings · '+(prefs.mode==='auto'?'Automatic':'Locked to '+phases[prefs.mode]));
    wake(prefs.awake);
  }
  for(const [k,v] of Object.entries(prefs)){
    if(typeof v==='boolean')fields[k].checked=v;else fields[k].value=String(v);
  }
  mode.hidden=true;
  mode.onclick=()=>options.showModal();
  form.onchange=()=>{
    prefs.mode=fields.mode.value;
    for(const k of ['gear','minor','awake'])prefs[k]=fields[k].checked;
    for(const k of ['sink','fuel'])prefs[k]=+fields[k].value;
    try{localStorage.setItem(storage,JSON.stringify(prefs))}
    catch{el('PrefsStatus').hidden=false}
    apply();redraw();
  };
  function stopPreview(){
    key='';preview?.abort();preview=null;
    set(el('BodyName'),'');vista.removeAttribute('data-model');
  }
  function scene(s,jump){
    const target=jump?.name||'';
    if(!target||document.hidden){stopPreview();return}
    if(target===key)return;
    stopPreview();key=target;
    const {signal}=preview=new AbortController();
    loadAtlas().then(atlas=>{
      if(!signal.aborted)return atlas.preview(s,vista,signal);
    }).then(name=>{
      if(!signal.aborted&&name)set(el('BodyName'),name===target?'':name);
    }).catch(()=>{/* Keep flight instruments visible even without WebGL or a model. */});
  }
  function suspend(){
    stopPreview();director.reset();active=false;
    warning.hidden=true;mode.hidden=true;
    page='';el('Landing').hidden=el('Transit').hidden=true;
    el('Flight').hidden=panel.classList.contains('mfEditing');
  }
  function metric(id,value){set(el(id),value)}
  function speed(v){return valid(v)?v.toFixed(1)+' m/s':dash}
  function duration(value){
    if(!valid(value)||value<0)return dash;
    const seconds=Math.ceil(value);
    return String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
  }
  function render(s){
    if(!active){active=true;mode.hidden=false}
    const d=director.sample(s,performance.now()),f=d?s.flight:null,jump=d?.jump;
    const next=prefs.mode==='auto'?d?.page||'cruise':prefs.mode;
    const issue=d?vehicleWarning(s.systems?.alerts,prefs.minor):null;
    const alert=mobileWarning(d,f,prefs,issue);
    const tone=issue?.level==='danger'?'danger':'caution';
    if(warning.dataset.tone!==tone)warning.dataset.tone=tone;
    metric('Advisory',alert);warning.hidden=!alert;
    if(next!==page){
      page=next;
      el('Landing').hidden=page!=='landing';el('Transit').hidden=page!=='quantum';
      el('Flight').hidden=page!=='cruise';
      if(page!=='quantum')stopPreview();
      panel.scrollTop=0;
    }
    if(page==='landing'){
      const r=radarOf(f),touch=d?.phase==='touchdown',contact=touch?d.contact:null;
      const v=touch?contact.vsi:f?.vsi;
      metric('LandingPhase',!s?'Telemetry offline':!f?'Waiting for instruments':touch?'Touchdown':
        f.landed?'On pad':d.final?'Final approach':'Precision landing');
      metric('Altitude',r===null?dash:r.toLocaleString(undefined,{maximumFractionDigits:r<100?1:0})+' m');
      metric('VerticalTitle',touch?'Before contact':'Vertical speed');
      metric('Vertical',speed(v));
      metric('Velocity',speed(f?.speed));
      metric('Gear',['','Up','Deploying','Down','Retracting'][f?.gear]||dash);
      metric('TimeTitle',touch?'Sample age at contact':'To terrain · est.');
      metric('Terrain',touch?Math.round(contact.age)+' ms':duration(d?.estimate));
      const marker=el('SinkMarker');
      marker.hidden=!valid(v);
      if(valid(v))marker.style.left=(50+Math.min(10,Math.max(-10,v))*5)+'%';
      marker.classList.toggle('fast',!!prefs.sink&&v<=-prefs.sink);
    }else if(page==='quantum'){
      metric('DrivePhase',!s?'Telemetry offline':jump?.state===3?'Aligning':'Quantum travel');
      metric('Destination',jump?jump.name||'Unknown destination':'No active jump');
      metric('Eta',duration(jump?.eta));
      metric('Distance',valid(jump?.meters)&&jump.meters>=0?
        Math.round(jump.meters/1000).toLocaleString()+' km':dash);
      metric('Fuel',valid(f?.qfuel)?Math.round(f.qfuel*100)+'%':dash);
      scene(s,jump);
    }
    return page!=='cruise';
  }
  apply();
  panel.addEventListener('close',()=>{suspend();wake(false)});
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){stopPreview();director.reset()}
    wake(prefs.awake);
  });
  window.addEventListener('pagehide',()=>{stopPreview();wake(false)});
  window.addEventListener('pageshow',()=>wake(prefs.awake));
  return {render,suspend,start:()=>wake(prefs.awake)};
}
if(typeof module!=='undefined')module.exports={mobileFlight,mobileWarning,displayWake};
