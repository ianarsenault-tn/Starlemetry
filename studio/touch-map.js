// Appended inside createTouchMap by build_live. Only instantiated on first use.
const $=id=>document.getElementById(id),body=document.body;
const dialog=$('starMap'),canvas=document.createElement('canvas');
canvas.id='space';
const quality={scale:1.5,pixels:1200000,detail:1,fps:24};
const clouds=true,playing=true,wanted=null,playback=null;
const flightFx={get moving(){return !matchMedia('(prefers-reduced-motion: reduce)').matches}};
prepareMapCatalog(catalog);
const index=directory(catalog),fileIds=new Map(catalog.map(e=>[e.file,e.number]));
let engine,recent,lastDecision,animation,chain=Promise.resolve();
try{engine=makeRenderer(canvas)}catch{/* Search and the directory still work. */}

// Keep only a few compressed responses in memory. Serialize model transfers
// so dragging between views never queues an entire system on the Wi-Fi link.
const cache=new Map(),byteLimit=8*1024*1024;
let cacheBytes=0,releaseTimer;
function clearCache(){
  clearTimeout(releaseTimer);
  cache.clear();cacheBytes=0;
}
window.addEventListener('pagehide',clearCache);
async function model(id,signal){
  try{return await request('map/model',{id})}
  catch(error){
    if(error.status!==429)throw error;
    signal.throwIfAborted();
    await new Promise((resolve,reject)=>{
      const abort=()=>{clearTimeout(timer);reject(signal.reason)};
      const timer=setTimeout(()=>{signal.removeEventListener('abort',abort);resolve()},200);
      signal.addEventListener('abort',abort,{once:true});
    });
    signal.throwIfAborted();
    return request('map/model',{id});
  }
}
async function binary(file,signal){
  const id=fileIds.get(file);
  if(id===undefined)throw Error('Unknown model');
  const load=chain.then(async()=>{
    signal.throwIfAborted();
    if(!cache.has(id)){
      const {data}=await model(id,signal);
      signal.throwIfAborted();
      const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(data):Uint8Array.from(atob(data),ch=>ch.charCodeAt(0));
      if(bytes.byteLength>byteLimit)throw Error('Model exceeds transfer limit');
      while(cache.size>=10||cacheBytes+bytes.byteLength>byteLimit){
        const oldest=cache.keys().next().value;
        cacheBytes-=cache.get(oldest).byteLength;cache.delete(oldest);
      }
      cache.set(id,bytes);cacheBytes+=bytes.byteLength;
    }else{
      const hit=cache.get(id);
      cache.delete(id);cache.set(id,hit);
    }
    signal.throwIfAborted();
    const stream=new Blob([cache.get(id)]).stream().pipeThrough(new DecompressionStream('gzip'));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  });
  chain=load.catch(()=>{});
  return load;
}
const map=setupNavigation({trigger:null,thumbnailUrl,onClose(){
  cancelAnimationFrame(animation);
  canvas.remove();canvas.width=canvas.height=1;
  recent=lastDecision=null;
  clearTimeout(releaseTimer);releaseTimer=setTimeout(clearCache,60000);
  onClose();
}});
const close=dialog.querySelector('.close');
close.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 5L19 19M19 5L5 19"/></svg>';
close.onclick=()=>dialog.close();
dialog.querySelector('.mapHint').textContent='Drag to rotate · Pinch to zoom';
dialog.querySelector('#mapWaypoint small').textContent='Device waypoint';
// Keep the globe prominent in portrait. Typing reveals the directory, while
// selecting a location returns the space to the map and dismisses the keyboard.
const find=dialog.querySelector('.mapFind'),browse=document.createElement('button');
const searchRow=document.createElement('div');
searchRow.className='mapSearchRow';
find.before(searchRow);
searchRow.append(find,browse);
browse.id='mapBrowse';
browse.setAttribute('aria-controls','mapFilters mapResults');
function directoryOpen(open){
  dialog.classList.toggle('showDirectory',open);
  browse.textContent=open?'Hide list':'Browse';
  browse.setAttribute('aria-expanded',String(open));
  if(open)requestAnimationFrame(()=>$('mapResults').querySelector('[aria-current=true]')?.scrollIntoView({block:'nearest'}));
}
directoryOpen(false);
browse.onclick=()=>directoryOpen(!dialog.classList.contains('showDirectory'));
$('mapSearch').addEventListener('focus',()=>directoryOpen(true));
$('mapSearch').addEventListener('keydown',e=>{if(e.key==='Enter'&&$('mapSearch').value==='')directoryOpen(false)});
$('mapResults').addEventListener('click',e=>{
  if(e.target.closest('.mapItem'))directoryOpen(false);
});
dialog.querySelector('.mapBar').addEventListener('click',()=>directoryOpen(false));
function draw(t){
  if(!map.active)return;
  if(!document.hidden)map.frame(t);
  animation=requestAnimationFrame(draw);
}
function observe(frame){
  const route=frame.route,jump=route?.jump;
  recent={status:frame.status,game:frame.game,qt:jump?{...jump,dest:{name:jump.name}}:null};
  const at=index.locate(route?.here.map(name=>({name})));
  lastDecision=jump?{at,...index.destination(recent.qt.dest,at.system),
    mode:jump.state===3?'align':'quantum',target:jump.name}:{at};
}
return {observe,open(frame){
  if(map.active)return;
  clearTimeout(releaseTimer);
  observe(frame);
  map.open();
  cancelAnimationFrame(animation);
  animation=requestAnimationFrame(draw);
}};
