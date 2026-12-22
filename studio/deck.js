// Angular instruments use screen coordinates, zero degrees at the nose.
function polar(x,y,r,a){
  const n=a*Math.PI/180;
  return [x+r*Math.sin(n),y-r*Math.cos(n)].map(v=>v.toFixed(2));
}
function arc(x,y,r,start,end){
  return 'M'+polar(x,y,r,start)+'A'+r+','+r+' 0 '+(Math.abs(end-start)>180?1:0)+' '+(end>start?1:0)+' '+polar(x,y,r,end);
}
function svgNode(target,tag,attrs,text){
  const e=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,v] of Object.entries(attrs))e.setAttribute(key,v);
  if(text!==undefined)e.textContent=text;
  target.append(e);return e;
}
function scaleRing(target,x,y,start,end,increment,radius,major,minor){
  for(let i=start;i<=end;i++){
    const big=i%5===0,a=i*increment;
    svgNode(target,'path',{d:'M'+polar(x,y,radius,a)+'L'+polar(x,y,radius-(big?major:minor),a),
      class:big?'majorTick':'minorTick'});
  }
}
let scaleCeiling=10,descentLimit=4,systemsPinned=false;
const marks=[];
let tapeStep,tapeMid;
function buildFlightDial(){
  const dial=$('variometer');
  svgNode(dial,'path',{d:arc(180,180,164,-135,135),class:'fineRing'});
  svgNode(dial,'path',{d:arc(180,180,150,-135,135),class:'dialRail'});
  svgNode(dial,'path',{id:'warningBand',class:'warningBand'});
  svgNode(dial,'path',{id:'sinkArc',class:'dialStroke'});
  scaleRing(dial,180,180,-40,40,3.375,136,12,5);
  for(let i=-20;i<=20;i+=5){
    const [x,y]=polar(180,180,107,i*6.75);
    svgNode(dial,'text',{x,y,class:'tickText'},i>0?'+'+i:i);
  }
  svgNode(dial,'path',{d:'M180 13V41',class:'dialZero'});
  const needle=svgNode(dial,'g',{id:'sinkMarker'});
  svgNode(needle,'path',{d:'M173 12H187L180 23Z',class:'dialPointer'});
  svgNode(needle,'path',{d:'M180 25V38',class:'dialZero'});
  const tape=$('altTape');
  svgNode(tape,'path',{d:'M84 0V280',class:'fineRing'});
  const scale=svgNode(tape,'g',{id:'tapeScale'});
  for(let i=-12;i<=12;i++){
    const g=svgNode(scale,'g',{transform:'translate(0 '+(-14*i)+')'});
    const path=svgNode(g,'path',{});
    const label=svgNode(g,'text',{x:55,y:0,class:'tapeText'});
    marks.push({g,path,label,i});
  }
  svgNode(tape,'path',{d:'M86 140l12-6v12Z',class:'tapePointer'});
  scaleRing($('shieldBase'),210,178,-60,59,3,130,7,3);
}
function drawTape(height){
  const scale=$('tapeScale');
  scale.style.display=height==null?'none':'';
  if(height==null)return;
  const step=height<40?1:height<175?5:height<850?20:height<3500?100:height<10000?500:1000;
  const mid=Math.floor(height/step);
  // Slide the entire scale, changing labels only as a tick passes the pointer.
  writeAttr(scale,'transform','translate(0 '+(140+(height/step-mid)*14).toFixed(2)+')');
  if(step===tapeStep&&mid===tapeMid)return;
  tapeStep=step;tapeMid=mid;
  for(const {g,path,label,i} of marks){
    const n=mid+i,major=n%5===0;
    g.style.display=n<0?'none':'';
    if(g.dataset.big!==String(major)){
      g.dataset.big=String(major);
      path.setAttribute('d',major?'M63 0H84':'M76 0H84');
      path.setAttribute('class',major?'majorTick':'minorTick');
    }
    const value=major?String(n*step):'';
    if(label.textContent!==value)label.textContent=value;
  }
}
function signedRate(v){return valid(v)?(v>.049?'+':'')+num(v,1):'—';}
function paintVertical(v){
  const angle=bounded(v||0,-20,20)*6.75;
  $('sinkMarker').style.display=valid(v)?'':'none';
  writeAttr($('sinkMarker'),'transform','rotate('+angle+' 180 180)');
  writeAttr($('sinkArc'),'d',angle?arc(180,180,150,0,angle):'');
  $('vsi').classList.toggle('wide',Math.abs(v)>=100);
  write('vsi',signedRate(v));
}
function alertName(alerts){
  const labels={missile:'Incoming missile',hit:'Projectile hit',proximity:'Proximity alert',plant:'Power warning',
    engines:'Thruster warning',shields:'Shield warning',cooling:'Cooling warning',drive:'Drive warning',
    weapons:'Weapon warning',sensors:'Sensor warning'};
  const item=Object.keys(labels).filter(k=>hasAlert(alerts?.[k])).sort((a,b)=>alerts[b]-alerts[a])[0];
  return item?{text:labels[item],level:alerts[item]>=5?'danger':'caution'}:null;
}
function landingDisplay(s,d){
  const f=s.flight||{},r=radarOf(f),summary=d.phase==='touchdown'?d.contact:null;
  const v=summary?summary.vsi:f.vsi;
  const final=body.classList.contains('finalApproach');
  write('approachTag',final?'Final approach':summary?'Touchdown':'Approach');
  write('trigger',final?'Gear '+gearName(f.gear):summary?'Last airborne sample':manual?'Manual view':d.reason);
  write('local',placeName(d.at.place)||d.model?.name||'Local space');
  write('height',num(r,r<100?1:0));$('height').classList.toggle('wide',r>=10000);
  write('msl',valid(f.msl)?'MSL  '+num(f.msl)+' m':r==null?'No radar return':'MSL unavailable');
  drawTape(r);
  write('projectionLabel',final?'Est. to terrain':summary?'Sample before contact':'Est. to surface');
  write('projection',summary?measure(summary.age,'ms'):valid(d.estimate)?measure(d.estimate,'s',1):'—');
  write('dialType',summary?'Before contact':'Vertical speed');
  write('plotEnd',summary?'Contact':'Now');
  write('sense',!valid(v)?'Unavailable':summary?'Touchdown':v<-.15?'↓ Descent':v>.15?'↑ Climb':'Level');
  paintVertical(v);
  const speed=summary?summary.speed:f.speed;
  write('landGear',gearName(f.gear));writeAttr($('landGear'),'class',f.gear===3?'ok':f.gear?'warn':'');
  write('vtol',vtolName(f.vtol));write('speed',measure(speed,'m/s',1));
  write('speedLabel',summary?'Prior speed':'Speed');
  write('heading',valid(f.heading)?String(Math.round(f.heading)%360).padStart(3,'0')+'°':'—');
  write('coupled',f.coupled==null?'—':f.coupled?'Coupled':'Decoupled');write('boost',percent(f.boost));
  let alert=alertName(s.systems?.alerts),text='',level='';
  const fast=valid(v)&&v < -descentLimit;
  if(summary){
    text=!valid(v)?'Contact confirmed':fast?'Above descent limit':'Within descent limit';
    if(fast)level='caution';
  }else if(alert?.level==='danger'){({text,level}=alert);}
  else if((f.gear===1||f.gear===4)&&v<-.15&&r!==null&&r<200){
    text=f.gear===1?'Gear up':'Gear retracting';level=r<50?'danger':'caution';
  }else if(fast&&r!==null&&r<200){
    text='High descent rate';level=r<50?'danger':'caution';
  }else if(alert){({text,level}=alert);}
  else if(!valid(v)){text='Speed unavailable';level='muted';}
  else if(r===null){text='Radar unavailable';level='muted';}
  else if(v<-.15)text='Descending';
  else text=v>.15?'Climbing':'Level flight';
  writeAttr($('instruments'),'data-level',level);
  write('cue',text);
  // A separate margin already calls out a fast descent. Keep any other
  // warnings, including lost readings and critical alerts, above the dial.
  const ready=final&&f.gear===3&&!alert&&valid(v)&&level!=='danger';
  visible('gearReady',ready);
  visible('fieldAltitude',final);
  if(final){
    write('fieldMsl',measure(f.msl,'m'));
    write('sinkLabel',!valid(v)?'Descent alert':fast?'Above descent limit':v>0?'Climbing':'Within limit');
    write('sinkDelta',fast?measure(-v-descentLimit,'m/s',1):!valid(v)?'—':measure(descentLimit,'m/s',1));
    write('adjustFinal',fast?'Your alert is set to '+measure(descentLimit,'m/s',1):'Adjust descent alert');
    $('sinkAdvice').classList.toggle('over',fast);
  }
}
const powerChannels=[['plant','Power plants'],['engines','Engines'],['shields','Shield generators'],
  ['emitters','Shield emitters'],['cooling','Cooling'],['sensors','Sensors'],['weapons','Weapons'],
  ['life','Life support'],['gravity','Gravity']];
function buildPower(){
  for(const [id,name] of powerChannels){
    const row=document.createElement('div'),label=document.createElement('span'),value=document.createElement('b');
    label.textContent=name;value.id='power-'+id;
    row.append(label,value);$('powerList').append(row);
  }
}
function paintShield(sys){
  const faces=sys?.faces||[],n=faces.length;
  const total=valid(sys?.shield)?sys.shield:null;
  const shields=n===4||n===2||n===1?faces:[total];
  const angles=shields.length===4?[0,180,270,90]:shields.length===2?[0,180]:[0];
  const radius=shields.length===1?178:180/shields.length-3;
  const group=$('shieldArcs');
  const signature=n+':'+shields.map(percent).join('|');
  if(signature===group.dataset.levels)return;
  group.dataset.levels=signature;
  // Preserve the actual SVG arcs across frames so charge can move smoothly.
  if(group.dataset.faces!==String(shields.length)){
    group.dataset.faces=String(shields.length);group.replaceChildren();
    for(const a of angles){
      const d=arc(210,178,139,a-radius,a+radius);
      svgNode(group,'path',{class:'shieldRail',d});
      svgNode(group,'path',{class:'shieldGlow',d,pathLength:100,'stroke-dasharray':'100 100'});
      const [x,y]=polar(210,178,a===90||a===270?177:163,a);
      svgNode(group,'text',{class:'faceValue',x,y});
    }
    if(shields.length===1)svgNode(group,'text',{class:'shieldKind',x:210,y:340});
  }
  shields.forEach((v,i)=>{
    const glow=group.children[3*i+1];
    glow.style.display=valid(v)?'':'none';
    glow.style.strokeDashoffset=100-Math.round(bounded(v||0,0,1)*100);
    writeAttr(glow,'stroke',v<.2?'var(--critical)':v<.5?'var(--gold)':'var(--hud)');
    group.children[3*i+2].textContent=percent(v);
  });
  if(shields.length===1)group.lastChild.textContent=n===1?'BUBBLE':total===null?'NO SHIELD DATA':'OVERALL';
  $('shieldDial').setAttribute('aria-label',(n===4?'Front, back, left and right':n===2?'Front and back':'Shield')+' · '+shields.map(percent).join(', '));
}
function systemsDisplay(s,d,phase){
  const sys=s.systems||{},w=sys.weapons,issue=alertName(sys.alerts);
  showVessel(s);
  writeAttr($('systemsView'),'data-level',issue?.level||'');
  for(const [key] of powerChannels){
    const on=sys.power?.[key],fault=sys.alerts?.[key];
    const label=hasAlert(fault)?(fault>=5?'Major':'Minor'):on==null?'—':on?'On':'Off';
    write('power-'+key,label);writeAttr($('power-'+key),'data-state',label);
  }
  for(const key of ['health','shield']){
    const value=sys[key];
    write(key+'Value',percent(value));
    $(key+'Bar').style.width=valid(value)?percent(value):'0%';
    $(key+'Bar').style.background=value<.2?'var(--critical)':value<.5?'var(--gold)':key==='shield'?'var(--hud)':'var(--cyan)';
  }
  write('preset',w?.preset||'Weapons');
  write('weaponsReady',valid(w?.total)&&valid(w?.ready)?w.ready+' / '+w.total:'—');
  write('decoys',num(w?.decoys));write('noise',num(w?.noise));
  for(const id of ['decoys','noise'])writeAttr($(id),'data-tone',counterTone(id,w?.[id]));
  paintShield(sys);
  operationsDisplay(s,d,phase,issue);
}

// Local speech only. A browser with no installed English voice uses Web Audio.
// Each threshold rearms after a climb, with a margin for noisy radar readings.
let audioBus=null,localVoice=null,previousHeight=null,lastCueTime=-Infinity;
const thresholds=[500,200,100,50,20,10,5],spoken=new Set();
function updateVoices(){
  localVoice=window.speechSynthesis?.getVoices().find(v=>v.localService&&/^en[-_]/i.test(v.lang));
  write('callNote',$('voiceType').value==='speech'&&!localVoice?'No local English voice available. Using tones.':'');
}
function enableAudio(){
  try{
    if(!audioBus)audioBus=new AudioContext();
    if(audioBus.state==='suspended')audioBus.resume().catch(()=>write('callNote','Audio is paused by the browser.'));
  }catch{write('callNote','Audio could not start on this device.');}
}
function playCue(height){
  function tone(){
    if(!audioBus)return;
    const start=audioBus.currentTime;
    for(let i=0;i<(height<=20?2:1);i++){
      const t=start+.15*i,osc=audioBus.createOscillator(),gain=audioBus.createGain();
      osc.frequency.value=height<=20?880:height<=100?660:495;
      gain.gain.setValueAtTime(.001,t);gain.gain.exponentialRampToValueAtTime(.12,t+.012);
      gain.gain.exponentialRampToValueAtTime(.001,t+.125);
      osc.connect(gain).connect(audioBus.destination);osc.start(t);osc.stop(t+.14);
    }
  }
  if($('voiceType').value==='speech'&&localVoice){
    const text=new SpeechSynthesisUtterance(String(height));
    text.voice=localVoice;text.rate=1.1;text.volume=.86;
    text.onerror=e=>{if(!['canceled','interrupted'].includes(e.error))tone();};
    speechSynthesis.cancel();speechSynthesis.speak(text);
  }else tone();
}
function checkCallouts(approach,r,now,f){
  if(!approach||playback||!$('calls').checked||!valid(r)||!valid(f?.vsi)){
    previousHeight=null;spoken.clear();return;
  }
  for(const h of thresholds)if(r>h+Math.max(3,h*.1))spoken.delete(h);
  const crossings=thresholds.filter(h=>previousHeight>h&&r<=h&&!spoken.has(h));
  if(crossings.length&&f.vsi<-.1&&now>=lastCueTime&&now-lastCueTime<=400){
    crossings.forEach(h=>spoken.add(h));playCue(crossings.at(-1));
  }
  previousHeight=r;lastCueTime=now;
}
function renderTouchdowns(){
  const rows=playback?playback.events.touchdowns.filter(e=>e.t<=playback.position):liveLog.touchdowns;
  write('historyTitle',(playback?'Replay':'Session')+' · Recent touchdowns');
  const list=$('touchHistory');
  list.replaceChildren();
  if(!rows.length){
    list.textContent='The last airborne vertical speed will appear here after landing.';
    list.dataset.help='A landing needs an airborne reading followed by ground contact. Starting on the pad does not count.';
  }else delete list.dataset.help;
  for(const row of rows.slice(-5).reverse()){
    const item=document.createElement('div'),rate=document.createElement('b'),site=document.createElement('span');
    item.tabIndex=0;
    item.dataset.help=valid(row.contact.vsi)?touchdownRateHelp:'The game confirmed a landing but did not report vertical speed before contact.';
    site.textContent=row.loc||'Local space';
    rate.textContent=signedRate(row.contact.vsi)+' m/s';
    rate.className=!valid(row.contact.vsi)?'':row.contact.vsi < -descentLimit?'warn':'ok';
    item.append(site,rate);list.append(item);
  }
}
function openFlightSettings(){
  renderTouchdowns();
  $('preferences').showModal();
}
function setLimit(){
  descentLimit=Number($('sinkLimit').value);
  write('limitOutput',measure(descentLimit,'m/s',1));write('limitValue',measure(descentLimit,'m/s',1));
  $('warningBand').setAttribute('d',arc(180,180,159,-135,-descentLimit*6.75));
  const y=65+61*descentLimit/scaleCeiling;
  $('limitLine').setAttribute('d','M0 '+y+'H400');
  if(lastDecision&&recent&&body.classList.contains('landing'))landingDisplay(recent,lastDecision);
  if($('preferences').open)renderTouchdowns();
}
function setupDeck(){
  buildFlightDial();buildPower();setLimit();setupHangar();
  $('flightSettings').onclick=$('adjustLimit').onclick=openFlightSettings;
  $('sinkLimit').oninput=setLimit;
  $('voiceType').onchange=updateVoices;
  $('calls').onchange=()=>{
    if($('calls').checked)enableAudio();
    else window.speechSynthesis?.cancel();
    previousHeight=null;spoken.clear();
  };
  $('tryCall').onclick=()=>{enableAudio();playCue(50);};
  window.speechSynthesis?.addEventListener('voiceschanged',updateVoices);updateVoices();
  $('autoCombat').onchange=redrawDeck;
  $('panelToggle').onclick=()=>{systemsPinned=!systemsPinned;manual=false;redrawDeck();};
}
function redrawDeck(){
  if(recent&&lastDecision)dataFrame(recent,lastSampleTime,lastDecision);
}
function flightFacts(label1,a,label2,b){
  visible('deckFacts',true);
  write('cruiseLabelA',label1);write('cruiseA',a);
  write('cruiseLabelB',label2);write('cruiseB',b);
}
