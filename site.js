'use strict';
const shots=[
  [
    "quantum",
    "Quantum travel",
    "Port Tressler in orbit above microTech, with jump time and distance remaining."
  ],
  [
    "action-deck",
    "Action Deck",
    "Sensor ping in Practice with a 2.5-second hold and a grid of available controls."
  ],
  [
    "ground",
    "Ground vehicles",
    "Revised Anvil HM6 Centurion hologram with a four-barrel turret in the Fleet browser."
  ],
  [
    "fleet",
    "Origin M60",
    "Origin M60 hologram with 3D, top and side views and the Edit layout button."
  ],
  [
    "combat",
    "Combat damage",
    "An RSI Perseus after a projectile hit, with changes in the left shield and ship health over two seconds."
  ],
  [
    "approach",
    "Final approach",
    "Origin M60 approaching Wiley Flats at 86 metres, with an amber descent rate advisory."
  ],
  [
    "mining",
    "Mining mode",
    "MISC Prospector in mining mode with timer, fuel, heading and vehicle health."
  ],
  [
    "surface",
    "Wiley Flats",
    "Wala appears for a surface jump to Wiley Flats with the contract deadline at arrival."
  ],
  [
    "preflight",
    "Preflight",
    "Origin M60 preflight checklist, shields and ship health on the pad."
  ],
  [
    "layout",
    "Ship layouts",
    "Six instrument slots for a Cutlass Black, with four pins and two automatic readings."
  ],
  [
    "debrief",
    "Flight debrief",
    "Flight recorder showing the time spent airborne, fuel consumed, combat losses and touchdown speed."
  ],
  [
    "touchdown",
    "Touchdown help",
    "The dial explains why the last airborne vertical speed can differ from impact speed."
  ],
  [
    "settings",
    "Flight settings",
    "Hover help explains how rendering quality affects graphics and telemetry."
  ],
  [
    "share",
    "Share Starlemetry",
    "Flight settings with the public installation link and sharing controls."
  ]
];
const one=q=>document.querySelector(q);
const all=q=>document.querySelectorAll(q);
const viewer=one('#viewer');
const count=i=>String(i).padStart(2,'0');
const url=i=>'media/'+shots[i][0]+'.jpg?v=beta3p5';
let current=0,feature=1;

function select(index) {
  current=(index+shots.length)%shots.length;
  const [key,title,description]=shots[current];
  for (const el of [one('#heroImage'),one('#largeImage')]) {
    el.src=url(current); el.alt=description;
  }
  one('#original').href=url(current);
  all('[data-title]').forEach(el=>el.textContent=title);
  all('[data-count]').forEach(el=>el.textContent=count(current+1)+' / '+count(shots.length));
}
function enlarge(index){
  select(index);
  viewer.showModal();
  one('#close').focus();
}
one('#screen').onclick=one('.expand').onclick=()=>enlarge(current);
one('.sample').onclick=()=>enlarge(feature);
one('#close').onclick=()=>viewer.close();
all('[data-move]').forEach(el=>el.onclick=()=>select(current+Number(el.dataset.move)));
all('[data-enlarge]').forEach(el=>el.onclick=()=>enlarge(Number(el.dataset.enlarge)));
all('details').forEach(el=>el.addEventListener('toggle',()=>{
  if(!el.open)return;
  feature=Number(el.dataset.slide);
  one('#featureImage').src=url(feature);
  one('#featureImage').alt=shots[feature][2];
  one('#featureCaption').textContent=shots[feature][1];
}));
for(const el of [viewer,one('#screenshots')]){
  el.addEventListener('keydown',e=>{
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault();
      select(current+(e.key==='ArrowLeft'?-1:1));
    }
  });
}
for(const el of [one('#screen'),one('#largeImage')]){
  let start=null;
  el.addEventListener('touchstart',e=>{start=e.touches.length===1?e.touches[0]:null;},{passive:true});
  el.addEventListener('touchend',e=>{
    if(!start)return;
    const dx=e.changedTouches[0].clientX-start.clientX,dy=e.changedTouches[0].clientY-start.clientY;
    if(Math.abs(dx)>45&&Math.abs(dx)>2*Math.abs(dy)){
      if(e.cancelable)e.preventDefault();
      select(current+(dx<0?1:-1));
    }
    start=null;
  },{passive:false});
}
// Seeded background. One draw on load and resize, no continuous render loop.
function stars(){
  const canvas=one('#stars'),ctx=canvas.getContext('2d');
  if(!ctx)return;
  const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(window.devicePixelRatio||1,2);
  canvas.width=w*d;canvas.height=h*d;ctx.scale(d,d);
  let seed=37;
  const rand=()=>((seed=(seed*16807)%2147483647)/2147483647);
  for(let n=0;n<w*h/1430;n++){
    const x=rand()*w,y=rand()*h,r=.2+rand()**5*.89;
    ctx.fillStyle='rgba(171,218,255,'+(.1+rand()*.55)+')';
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();
    if(r>.85){
      const halo=ctx.createRadialGradient(x,y,0,x,y,6);
      halo.addColorStop(0,'#78c4fa44');halo.addColorStop(1,'transparent');ctx.fillStyle=halo;
      ctx.fillRect(x-6,y-6,12,12);
    }
  }
}
stars();
let resizing;
window.addEventListener('resize',()=>{clearTimeout(resizing);resizing=setTimeout(stars,160);});

// GitHub's /latest endpoint excludes prereleases. Pick the newest published
// release that has the Windows binary. The HTML fallback works without JS.
async function latest(){
  const repo='ianarsenault-tn/Starlemetry';
  const root='https://github.com/'+repo+'/releases/';
  const filename='Starlemetry-Windows-x64.zip';
  const r=await fetch('https://api.github.com/repos/'+repo+'/releases?per_page=30',
    {credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(5500)});
  if(!r.ok)return;
  const list=await r.json();
  // Keep the bundled release links if the public API still has an older cached list.
  const bundled=one('[data-release]').href.split('/').pop();
  const minimum=list.find(x=>x.tag_name===bundled)?.published_at;
  if(!minimum)return;
  for(const entry of list.filter(x=>x.published_at&&!x.draft).sort((a,b)=>Date.parse(b.published_at)-Date.parse(a.published_at))){
    if(Date.parse(entry.published_at)<Date.parse(minimum))return;
    const tag=entry.tag_name;
    if(!/^[a-zA-Z0-9._-]+$/.test(tag))continue;
    const asset=name=>entry.assets.find(x=>x.name===name&&x.state==='uploaded'&&x.size>0);
    const win=asset(filename);
    if(!win)continue;
    const path=root+'download/'+tag+'/'+filename;
    if(win.browser_download_url!==path)continue;
    all('[data-zip]').forEach(a=>a.href=path);
    all('[data-release]').forEach(a=>a.href=root+'tag/'+tag);
    all('[data-version]').forEach(x=>x.textContent=tag.replace(/^v0[.]1[.]0-beta[.](\d+)[.]preview[.](\d+)$/, 'Beta $1 Preview $2'));
    all('[data-size]').forEach(x=>x.textContent=Math.round(win.size/1048576)+' MiB');
    one('[data-checksum]').href=asset(filename+'.sha256')?path+'.sha256':root+'tag/'+tag;
    if(!asset(filename+'.sha256'))one('[data-checksum]').textContent='Release details';
    return;
  }
}
if(location.protocol==='https:')latest().catch(()=>{});
