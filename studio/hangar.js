// Selection always starts with the SDK class, then an exact localized-name
// alias. Never substitute a nearby hull by fuzzy text similarity.
function shipDirectory(rows){
  const exact=new Map(),labels=new Map(),roster=[];
  const label=value=>normalize(value).replace(/mkiii/g,'mk3').replace(/mkii/g,'mk2').replace(/mkiv/g,'mk4').replace(/mki/g,'mk1');
  function add(table,key,row){
    if(!key)return;
    if(!table.has(key))table.set(key,row);
    else if(table.get(key)?.hull!==row.hull)table.set(key,null);
  }
  const seen=new Set();
  for(const row of rows){
    const name=label(row.name);
    add(exact,normalize(row.id),row);
    if(row.extra)continue;
    if(!seen.has(name)){roster.push(row);seen.add(name);}
    const aliases=[row.name,...row.aka||[],row.name.replace(/^(Aegis|Anvil|Aopoa|Argo|Banu|Crusader|Drake|Esperia|Gatac|Grey's|Kruger|Mirai|MISC|Origin|RSI|Vanduul) /i,'')];
    for(const text of aliases){
      add(labels,label(text),row);
      add(labels,label(row.name.split(' ')[0]+' '+text),row);
    }
    row.terms=[row.id,...aliases,...(row.vehicle?[row.vehicle===3?'Gravlev':'Ground',row.tool===7?'Mining':'']:[])].flatMap(value=>[normalize(value),label(value)]);
  }
  function resolve(value){
    const code=normalize(value?.shipClass);
    const match=exact.get(code)||labels.get(label(value?.shipClass))||labels.get(label(value?.ship));
    if(match)return match;
    // Older telemetry and edition suffixes use the same model identifiers.
    const base=code.replace(/(?:collector(?:military|industrial|indust|stealth)|bis29\d\d|boarded(?:00[12]|story)|showdown|exec(?:military|stealth))$/,'');
    return exact.get(base)||null;
  }
  return {roster,resolve};
}
const shipIndex=shipDirectory(fleet);
let demoShip=shipIndex.resolve({shipClass:'DRAK_Cutlass_Black'});
let hanging=null,viewerShip=null,instrumentShip=null,shipKey='',detailOnly=false;
let viewYaw=2.42,viewPitch=.61,viewZoom=1,drawPending=false,resumeDemo=false,resumeFilm=false;
// File and loopback viewers share the same on-demand loader. Keep only the
// last two complete surveys. Multiple consumers can wait for the same file.
const pendingScans=new Map(),recentScans=new Map();
function getScan(row){
  const id=row.scan;
  if(recentScans.has(id))return Promise.resolve(recentScans.get(id));
  if(!pendingScans.has(id)){
    const file='Models/Fleet/'+id+'.glb';
    const request=binary(file,new AbortController().signal).then(data=>{
      recentScans.set(id,data);
      if(recentScans.size>2)recentScans.delete(recentScans.keys().next().value);
      return data;
    }).finally(()=>pendingScans.delete(id));
    pendingScans.set(id,request);
  }
  return pendingScans.get(id);
}
function drawVessel(bytes,canvas,azimuth,pitch,zoom,dial){
  try{
    hanging??=window.createHangar();
    hanging.render(bytes,canvas,azimuth,pitch,zoom,dial);
    return true;
  }catch{
    return false;
  }
}
function dialState(row,shown,loading=false){
  if(shown){
    $('shipPlan').dataset.ship=row.id;
    $('inspectShip').title='Inspect '+row.name+' in 3D';
  }else delete $('shipPlan').dataset.ship;
  $('genericHull').style.display=shown?'none':'';
  visible('inspectShip',shown);visible('inspectLabel',shown);
  visible('genericNote',!shown);
  write('genericNote',loading?'Loading…':row?'Diagram only':'Generic hull');
}
function showVessel(s){
  const key=[s.vehicleType,s.shipClass,s.ship].join('|');
  if(shipKey===key)return;
  shipKey=key;
  const row=shipIndex.resolve(s);
  instrumentShip=row;
  dialState(row,false,!!row);
  if(!row&&[2,3].includes(s.vehicleType)){
    $('genericHull').style.display='none';write('genericNote','Vehicle model unavailable');
  }
  if(!row)return;
  getScan(row).then(bytes=>{
    if(shipKey!==key)return;
    const shown=drawVessel(bytes,$('shipPlan'),...(row.vehicle?row.angle:[0,Math.PI/2]),1,true);
    dialState(row,shown);
    if(shown)flightFx.ready(bytes);
  }).catch(()=>{if(shipKey===key)dialState(row,false)});
}
let viewerData=null,selection=0;
function scheduleShip(){
  if(drawPending)return;
  drawPending=true;
  requestAnimationFrame(()=>{
    drawPending=false;
    if(!$('hangar').open||!viewerShip||!viewerData)return;
    const c=$('shipViewer');
    const shown=drawVessel(viewerData,c,viewYaw,viewPitch,viewZoom,false);
    visible('modelLoading',false);visible('hullError',!shown);
    c.style.visibility=shown?'visible':'hidden';
    c.dataset.ship=shown?viewerShip.id:'';
  });
}
function setShipView(view){
  if(view==='view3d')[viewYaw,viewPitch]=viewerShip.angle||[2.42,.61];
  if(view==='viewTop'){viewYaw=0;viewPitch=Math.PI/2;}
  if(view==='viewSide'){viewYaw=-Math.PI/2;viewPitch=0;}
  if(view)viewZoom=1;
  for(const id of ['view3d','viewTop','viewSide'])$(id).setAttribute('aria-pressed',String(view===id));
  scheduleShip();
}
function pickShip(row,focus=false){
  viewerShip=row;viewerData=null;
  $('modelStage').classList.remove('revealing');
  const ticket=++selection;
  const canvas=$('shipViewer');
  canvas.dataset.ship='';canvas.style.visibility='hidden';
  visible('hullError',false);visible('modelLoading',true);
  $('reviewShip').href='Ship-review.html#'+row.scan;
  visible('reviewShip',!row.vehicle);
  write('testLabel',row.vehicle?'Test vehicle':'Test this ship');
  write('holoNote',['85x','mauler','command'].includes(row.scan)?'Hologram · Estimated shape':'Hologram · Approx. dimensions');
  getScan(row).then(bytes=>{
    if(ticket!==selection)return;
    viewerData=bytes;scheduleShip();
    if(flightFx.moving)$('modelStage').classList.add('revealing');
  }).catch(()=>{
    if(ticket!==selection)return;
    visible('modelLoading',false);visible('hullError',true);
  });
  write('modelTitle',row.name);
  write('modelMaker',row.id.replaceAll('_','  /  '));
  $('shipViewer').setAttribute('aria-label','Interactive 3D model of '+row.name+'. Use arrow keys to rotate.');
  const values=$('modelSize').querySelectorAll('b');
  row.size.forEach((v,i)=>values[i].textContent=v.toLocaleString('en-US',{maximumFractionDigits:2})+' m');
  const item=$('shipList').querySelector('[data-ship="'+row.id+'"]');
  $('shipList').querySelector('[aria-current="true"]')?.removeAttribute('aria-current');
  item?.setAttribute('aria-current','true');
  if(focus&&item)item.scrollIntoView({block:'center'});
  setShipView('view3d');
}
function findShips(){
  const q=normalize($('shipSearch').value);
  const type=$('fleetType').value;
  const results=shipIndex.roster.filter(row=>(type==='all'||(row.vehicle||1)===Number(type))&&row.terms.some(text=>text.includes(q)));
  if(q)results.sort((a,b)=>Number(b.terms.includes(q))-Number(a.terms.includes(q)));
  const list=$('shipList'),entries=results.map(row=>{
    const item=document.createElement('button'),picture=new Image(),name=document.createElement('span');
    item.dataset.ship=row.id;item.title=row.id;picture.src=shipPreviews[row.scan];picture.alt='';picture.loading='lazy';
    name.textContent=row.name;item.append(picture,name);item.onclick=()=>pickShip(row);
    if(viewerShip===row)item.setAttribute('aria-current','true');
    return item;
  });
  write('shipCount',results.length+' of '+shipIndex.roster.length+' models');
  list.replaceChildren(...entries);list.scrollTop=0;
  if(!results.length)list.textContent='No match. Try a name or class.';
  if(results.length&&!results.includes(viewerShip))pickShip(results[0]);
  $('tryShip').disabled=!results.length;
}
function openHangar(single,requested){
  const row=requested||(single?instrumentShip:demoShip);
  if(!row)return;
  detailOnly=single;
  resumeDemo=demo&&playing;resumeFilm=!!playback?.running;
  if(resumeDemo)pause(true);
  if(resumeFilm)setRunning(false);
  const dialog=$('hangar');
  dialog.classList.toggle('single',single);
  visible('fleetLibrary',!single);visible('tryShip',!single);
  write('fleetLabel',row.extra?'Encounter ship':single?demo?'Test flight':playback?'Replay':'Telemetry':'Starlemetry  /  Fleet');
  write('fleetTitle',single?(row.vehicle?'Vehicle inspection':'Ship inspection'):'Ships & vehicles');
  $('fleetType').value='all';
  $('shipSearch').value='';
  if(!single)findShips();
  dialog.showModal();pickShip(row,true);
  if(!single&&innerWidth>740)$('shipSearch').focus({preventScroll:true});
}
function setupHangar(){
  $('browseShips').onclick=()=>openHangar(false);
  $('inspectLabel').onclick=$('inspectShip').onclick=()=>openHangar(true);
  $('tryShip').onclick=()=>{
    demoShip=viewerShip;$('hangar').close();
    if(online!=='off'||demo||playback)return;
    $('rehearse').click();pause(true);advanceDemo();
  };
  $('hangar').addEventListener('close',()=>{
    ++selection;viewerData=null;
    if(resumeDemo&&demo)pause(false);
    if(resumeFilm&&playback)setRunning(true);
    resumeDemo=resumeFilm=false;
  });
  $('shipSearch').oninput=findShips;
  $('fleetType').onchange=findShips;
  $('shipSearch').onkeydown=e=>{
    if(e.key==='Enter')$('shipList').querySelector('button')?.click();
    if(e.key==='ArrowDown'){$('shipList').querySelector('button')?.focus();e.preventDefault();}
  };
  $('shipList').onkeydown=e=>{
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      e.preventDefault();
      const next=e.key==='ArrowDown'?e.target.nextElementSibling:e.target.previousElementSibling;
      if(next){next.focus();next.click();}
    }
  };
  for(const id of ['view3d','viewTop','viewSide'])$(id).onclick=()=>setShipView(id);
  const c=$('shipViewer');
  function rotate(x,y,z=1){
    viewYaw+=x;viewPitch=bounded(viewPitch+y,-Math.PI/2,Math.PI/2);
    viewZoom=bounded(viewZoom*z,.65,2.8);setShipView('');
  }
  let drag;
  c.onpointerdown=e=>{
    drag=[e.pointerId,e.clientX,e.clientY];c.setPointerCapture(e.pointerId);
  };
  c.onpointermove=e=>{
    if(!drag||e.pointerId!==drag[0])return;
    rotate((drag[1]-e.clientX)*.01,(e.clientY-drag[2])*.01);
    drag=[e.pointerId,e.clientX,e.clientY];
  };
  c.onlostpointercapture=c.onpointercancel=()=>{drag=null;};
  c.addEventListener('wheel',e=>{e.preventDefault();rotate(0,0,Math.exp(-e.deltaY*.0013));},{passive:false});
  c.ondblclick=()=>setShipView('view3d');
  c.onkeydown=e=>{
    const delta={ArrowUp:[0,.13],ArrowDown:[0,-.13],ArrowRight:[.18,0],ArrowLeft:[-.18,0],'+':[0,0,1.14],'-':[0,0,.86]}[e.key];
    if(delta){e.preventDefault();rotate(...delta);}
  };
  new ResizeObserver(scheduleShip).observe(c);
}
