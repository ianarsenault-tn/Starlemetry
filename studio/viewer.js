const worlds=[
  {name:'Hurston',numeral:'I',kind:'Super-Earth',city:'Lorville',moons:'Arial, Aberdeen, Magda, Ita',haze:[1,.59,.3],yaw:.12,tilt:.22,pitch:-.11,sun:.29,
    desc:'A veil of industrial haze hangs over the dry plains and mining districts around Lorville.',eta:116,km:15400000},
  {name:'Crusader',numeral:'II',kind:'Gas giant',city:'Orison',moons:'Cellin, Daymar, Yela',haze:[1,.65,.72],yaw:.05,tilt:-.24,pitch:-.17,sun:.41,
    desc:'The floating platforms of Orison sit high in a layer of breathable air above the storms.',eta:135,km:19200000},
  {name:'ArcCorp',numeral:'III',kind:'Super-Earth',city:'Area18',moons:'Lyria, Wala',haze:[.34,.58,1],yaw:-.64,tilt:-.27,pitch:-.14,sun:-.19,
    desc:'City lights trace a network of industrial districts across a planet almost entirely built over.',eta:95,km:13700000},
  {name:'microTech',numeral:'IV',kind:'Super-Earth',city:'New Babbage',moons:'Calliope, Clio, Euterpe',haze:[.23,.6,1],yaw:-.13,tilt:-.27,pitch:-.16,sun:.34,
    desc:'Dense storms sweep over frozen oceans and mountain ranges. New Babbage is home to microTech’s headquarters.',eta:160,km:21600000}
];
const $=id=>document.getElementById(id);
const body=document.body,canvas=$('space'),buttons=[...document.querySelectorAll('.world')];
const bounded=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
let engine,model,index=3,waiting=null,busy=false,playing=!matchMedia('(prefers-reduced-motion: reduce)').matches;
let angle,pitch,shift,zoom,light,clock=0,clouds=true,quantum=false,flytime=null;
let dragging=false,previous=0,dirty=true,then=0;
const small=()=>matchMedia('(max-width:820px), (max-aspect-ratio:6/5)').matches;
const fit=()=>{
  const factor=Math.min(devicePixelRatio||1,1.7,Math.sqrt(3550000/(innerWidth*innerHeight)));
  canvas.width=Math.round(innerWidth*factor);
  canvas.height=Math.round(innerHeight*factor);
  dirty=true;
};
function error(message){
  $('loader').textContent=message;
  $('loader').classList.add('failure');
  $('loader').hidden=false;
  body.classList.remove('loading');
}
function reset(){
  const w=worlds[index];
  angle=w.yaw;pitch=w.pitch;shift=.05;zoom=1;light=w.sun;
  $('light').value=light*100;
  dirty=true;
}
function pause(flag){
  playing=!flag;
  $('playmark').setAttribute('d',playing?'M8 5v14M16 5v14':'M7 4l12 8-12 8z');
  const msg=playing?'Pause motion':'Play motion';
  $('pause').setAttribute('aria-label',msg);
  $('pause').title=msg+' (Space)';
  previous=performance.now();
  dirty=true;
}
function info(){
  const w=worlds[index];
  $('title').textContent=w.name;
  $('type').textContent='Stanton '+w.numeral+'   /   '+(quantum?'Quantum travel':w.kind);
  $('desc').textContent=w.desc;
  $('city').textContent=w.city;
  $('moons').textContent=w.moons;
  $('mode').textContent=quantum?'Simulated jump':'Simulation';
  $('atlas').hidden=quantum;
  $('trip').hidden=!quantum;
  $('tabname').textContent=quantum?'Planet details':'Quantum view';
  $('filmname').textContent=w.name+'   /   Stanton '+w.numeral;
  buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
  trip();
}
function trip(){
  if(!quantum)return;
  const w=worlds[index],seconds=Math.max(0,w.eta-clock);
  const r=seconds/w.eta,t=Math.ceil(seconds);
  $('jumpLabel').textContent=t?'Jump ETA':'Jump complete';
  $('eta').textContent=String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');
  const left=r*w.km;
  $('distance').textContent=left>=1000000?(left/1e6).toFixed(2)+' M km':Math.round(left).toLocaleString('en-US')+' km';
  $('fill').style.width=((1-r)*100)+'%';
}
async function choose(i){
  if(model&&i===index&&!busy)return;
  waiting=i;
  if(busy)return;
  busy=true;
  film(false);
  body.classList.add('loading');
  try{
    while(waiting!==null){
      const target=waiting;
      waiting=null;
      $('loader').hidden=false;
      $('loader').textContent='Loading '+worlds[target].name+'…';
      const next=await engine.readModel($('world-'+target).textContent);
      if(model)engine.dispose(model);
      model=next;index=target;clock=0;reset();info();
      draw();
    }
    $('loader').hidden=true;
  }catch(e){error('Model could not load. '+e.message);console.error(e)}
  finally{busy=false;body.classList.remove('loading');previous=performance.now()}
}
function film(on){
  if(on){
    if(!model||busy)return;
    flytime=0;pause(false);
  }else flytime=null;
  $('film').hidden=!on;
  body.classList.toggle('fly',on);
  if(on)$('exit').focus({preventScroll:true});
  dirty=true;
}
function frame(){
  const w=worlds[index],narrow=small(),ratio=innerWidth/innerHeight,short=innerHeight<=475;
  let cx=narrow&&!short?.5:.689,cy=narrow&&!short?.284:.467;
  let radius=narrow?(short?.318:Math.min(.193,.358*ratio)):Math.min(.344,.243*ratio);
  if(narrow&&!short){
    const top=(document.querySelector('.top').getBoundingClientRect().bottom+3)/innerHeight;
    const limit=(document.querySelector('.copy').getBoundingClientRect().top-12)/innerHeight;
    radius=Math.max(.065,Math.min(.48*(limit-top),.358*ratio));
    cy=(limit+top)*.5;
  }
  let size=zoom,axial=angle,look=pitch,tilt=w.tilt,sun=light;
  if(flytime!==null){
    const p=bounded(flytime/17,0,1);
    const arc=Math.sin(Math.PI*p)**2;
    const ease=p*p*(3-2*p);
    size=zoom+(3.95-zoom)*arc;
    cx+=((narrow?.77:1.008)-cx)*arc;
    cy+=(1.12-cy)*arc+.2*Math.sin(2*Math.PI*p)*arc;
    if(narrow&&!short)cy-=.29*arc;
    axial+=1.08*ease;
    look+=.4*arc;
    tilt+=.36*arc;
    sun-=.38*arc;
  }
  return {k:index,haze:w.haze,angle:axial,pitch:look,tilt,radius:radius*size,cx,cy,light:sun,shift,zoom:size,clouds:clouds?1:0};
}
function draw(){
  if(!model)return;
  engine.draw(model,frame());
  trip();dirty=false;
}
function loop(now){
  requestAnimationFrame(loop);
  if(busy||!model||document.hidden||(!playing&&!dirty))return;
  if(!dirty&&now-then<1000/(flytime===null?30:60)-1)return;
  const dt=bounded((now-previous)/1000,0,.12);
  previous=then=now;
  if(playing){
    if(!dragging)angle+=dt*.042;
    shift+=dt*.012;
    if(quantum)clock+=dt;
    if(flytime!==null){
      flytime+=dt;
      if(flytime>=17){angle+=1.08;film(false)}
    }
  }
  draw();
}
function interact(){
  if(flytime!==null)film(false);
  body.classList.add('handled');
  dirty=true;
}
function bind(){
  $('pause').onclick=()=>pause(playing);
  $('toggle').onclick=()=>{quantum=!quantum;if(quantum)clock=0;info();dirty=true};
  $('fly').onclick=()=>film(true);
  $('exit').onclick=()=>film(false);
  $('light').oninput=e=>{light=Number(e.target.value)/100;dirty=true};
  $('cloud').onclick=()=>{clouds=!clouds;$('cloud').setAttribute('aria-pressed',String(clouds));dirty=true};
  $('reset').onclick=()=>{film(false);reset()};
  $('full').onclick=async()=>{
    try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
    catch(e){$('full').title='Full screen unavailable in this window'}
  };
  document.addEventListener('fullscreenchange',()=>$('full').setAttribute('aria-label',document.fullscreenElement?'Exit full screen':'Full screen'));
  buttons.forEach((b,i)=>b.onclick=()=>choose(i));
  const points=new Map();
  const span=()=>{const [a,b]=Array.from(points.values());return b?Math.max(5,Math.hypot(a[0]-b[0],a[1]-b[1])):1};
  canvas.onpointerdown=e=>{
    interact();
    points.set(e.pointerId,[e.clientX,e.clientY]);dragging=true;
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove=e=>{
    if(!points.has(e.pointerId))return;
    const old=points.get(e.pointerId),dist=span();
    points.set(e.pointerId,[e.clientX,e.clientY]);
    if(points.size>1)zoom=bounded(zoom*span()/dist,.62,2.5);
    else{
      const scale=3.2/Math.min(innerWidth,innerHeight)/zoom;
      angle+=(e.clientX-old[0])*scale;
      pitch=bounded(pitch+(e.clientY-old[1])*scale,-1.46,1.46);
    }
    dirty=true;
  };
  canvas.onlostpointercapture=canvas.onpointercancel=canvas.onpointerup=e=>{points.delete(e.pointerId);dragging=!!points.size};
  canvas.addEventListener('wheel',e=>{e.preventDefault();interact();zoom=bounded(zoom*Math.exp(-e.deltaY*.0011),.62,2.5)},{passive:false});
  window.addEventListener('keydown',e=>{
    if(e.altKey||e.metaKey||e.ctrlKey||e.target.tagName==='INPUT')return;
    if(e.key===' '&&e.target.tagName!=='BUTTON'){e.preventDefault();pause(playing);return}
    if(e.key==='Escape'){film(false);return}
    if(e.key==='f'||e.key==='F'){$('full').click();return}
    if(e.key==='r'||e.key==='R'){$('reset').click();return}
    if(/^[1-4]$/.test(e.key)){choose(Number(e.key)-1);return}
    if(!['ArrowLeft','ArrowRight','ArrowDown','ArrowUp','+','=','-'].includes(e.key))return;
    e.preventDefault();interact();
    if(e.key==='ArrowLeft'||e.key==='ArrowRight')angle+=e.key==='ArrowRight'?.1:-.1;
    else if(e.key==='ArrowUp'||e.key==='ArrowDown')pitch=bounded(pitch+(e.key==='ArrowUp'?-.1:.1),-1.46,1.46);
    else zoom=bounded(zoom+(e.key==='-'?-.1:.1),.62,2.5);
  });
  window.addEventListener('resize',fit);
  document.addEventListener('visibilitychange',()=>{previous=performance.now();dirty=true});
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();error('Graphics paused. Refresh to reconnect to the GPU.')});
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
}
document.addEventListener('DOMContentLoaded',async ()=>{
  try{
    fit();engine=makeRenderer(canvas);bind();pause(!playing);
    info();await choose(index);requestAnimationFrame(loop);
  }catch(e){error(e.message);console.error(e)}
});
