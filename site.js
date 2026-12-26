'use strict';
const shots=[
  [
    "combat-power",
    "Combat & power",
    "RSI Perseus showing a weakened left shield, power switches, weapon readiness and an incoming missile alert.",
    "flight"
  ],
  [
    "compact-power",
    "In-flight power",
    "Compact power switches and weapon readiness in free flight above ArcCorp.",
    "flight"
  ],
  [
    "cockpit-mode",
    "Cockpit mode",
    "Large touchscreen controls in a landscape phone layout with simulated Anvil Carrack readings.",
    "flight"
  ],
  [
    "combat-power-phone",
    "Mobile shields",
    "Shield faces and power switches on a paired phone with Anvil Carrack readings.",
    "controls"
  ],
  [
    "display-settings",
    "Display settings",
    "Separate day and night brightness levels alongside animation and rendering quality.",
    "setup"
  ],
  [
    "touch-mfd",
    "Vehicle MFD",
    "Anvil Carrack telemetry and twelve touchscreen buttons.",
    "controls"
  ],
  [
    "surface-map",
    "Surface locations",
    "Wiley Flats highlighted on Wala with location icons and nearby sites.",
    "map"
  ],
  [
    "lagrange",
    "Lagrange points",
    "The five Lagrange points of microTech with their associated station names.",
    "map"
  ],
  [
    "station-map",
    "Station facilities",
    "The 3D model of Port Tressler alongside its clinic, rental desk and other facilities.",
    "map"
  ],
  [
    "quantum",
    "Quantum travel",
    "Port Tressler in orbit above microTech, with jump time and distance remaining.",
    "flight"
  ],
  [
    "action-deck",
    "Action Deck",
    "Landing gear selected in the locked Action Deck, alongside separate deploy and retract actions.",
    "controls"
  ],
  [
    "ground",
    "Ground vehicles",
    "Revised Anvil HM6 Centurion hologram with a four-barrel turret in the Fleet browser.",
    "flight"
  ],
  [
    "fleet",
    "Origin M60",
    "Origin M60 hologram with 3D, top and side views and the Edit layout button.",
    "flight"
  ],
  [
    "combat",
    "Combat damage",
    "An RSI Perseus after a projectile hit, with changes in the left shield and ship health over two seconds.",
    "flight"
  ],
  [
    "approach",
    "Final approach",
    "Origin M60 approaching Wiley Flats at 86 metres, with an amber descent rate advisory.",
    "flight"
  ],
  [
    "mining",
    "Mining mode",
    "MISC Prospector in mining mode with timer, fuel, heading and vehicle health.",
    "flight"
  ],
  [
    "surface",
    "Wiley Flats",
    "Wala appears for a surface jump to Wiley Flats with the contract deadline at arrival.",
    "flight"
  ],
  [
    "preflight",
    "Preflight",
    "Origin M60 preflight checklist, shields and ship health on the pad.",
    "setup"
  ],
  [
    "layout",
    "Ship layouts",
    "Six instrument slots for a Cutlass Black, with four pins and two automatic readings.",
    "setup"
  ],
  [
    "debrief",
    "Flight debrief",
    "Flight recorder showing the time spent airborne, fuel consumed, combat losses and touchdown speed.",
    "flight"
  ],
  [
    "touchdown",
    "Touchdown help",
    "The dial explains why the last airborne vertical speed can differ from impact speed.",
    "flight"
  ],
  [
    "settings",
    "Flight settings",
    "Flight settings with five sections, instrument layouts, descent alerts and altitude callouts.",
    "setup"
  ],
  [
    "share",
    "Share Starlemetry",
    "Flight settings with the public installation link and sharing controls.",
    "setup"
  ],
  [
    "star-map",
    "Star map",
    "Stanton with a jump from microTech toward Wiley Flats and a separate gold waypoint at Lorville.",
    "map"
  ],
  [
    "action-setup",
    "Connect the Action Deck",
    "The locked Action Deck explains which Star Citizen settings enable live controls.",
    "setup"
  ],
  [
    "area18",
    "Area18 on ArcCorp",
    "Area18 on ArcCorp with the All POIs switch, mapped districts and a distance estimate to Area06.",
    "flight"
  ],
  [
    "mfd-layout",
    "Customize the MFD",
    "Editing the sensor ping label, accent color and 2.5-second hold for the Anvil Carrack.",
    "controls"
  ],
  [
    "mfd-phone",
    "Phone layout",
    "Portrait phone display with Carrack readings and three columns of controls.",
    "controls"
  ],
  [
    "mfd-lights",
    "MFD indicators",
    "Anvil Carrack touchscreen with landing gear down and exterior lights on, using simulated telemetry.",
    "controls"
  ],
  [
    "mfd-pairing",
    "Pair a device",
    "Starlemetry.com pairing settings in the simulator. Choose your home Ethernet or Wi-Fi adapter on your PC.",
    "setup"
  ],
  [
    "mobile-map-wide",
    "Tablet Star Map",
    "Wiley Flats on Wala, with nearby sites, a selected waypoint and an active quantum target on a paired tablet.",
    "map"
  ],
  [
    "mobile-map",
    "Phone Star Map",
    "Wiley Flats highlighted on Wala with the phone directory collapsed.",
    "map"
  ],
  [
    "mobile-station",
    "Orbital station",
    "Port Tressler on a paired phone during a simulated quantum jump.",
    "map"
  ],
  [
    "mobile-flight",
    "Flight instruments",
    "Flight view on a paired phone with a larger speed gauge, heading and fuel readings.",
    "flight"
  ],
  [
    "mobile-help",
    "View only help",
    "Setup steps for enabling game controls from a paired phone.",
    "setup"
  ],
  [
    "mobile-quantum",
    "Quantum approach",
    "Wala and the remaining travel time to Wiley Flats in landscape Flight view.",
    "flight",
    "png"
  ],
  [
    "mobile-landing",
    "Precision landing",
    "Radar altitude and an advisory high descent rate warning on a phone.",
    "flight",
    "png"
  ],
  [
    "control-pages",
    "Control pages",
    "Organizing Main, Docking and Industry pages for all vehicles on a phone.",
    "controls",
    "png"
  ],
  [
    "mobile-plan",
    "Multi-stop route",
    "Three stops on a paired phone, from Wiley Flats to Port Tressler via Area18.",
    "map",
    "png"
  ],
  [
    "saved-places",
    "Saved places",
    "Saved places on the desktop with Wiley Flats starred as a favorite.",
    "map",
    "png"
  ],
  [
    "mining-mobile",
    "Mining reference",
    "A search for hand mining areas with reports of Hadanite in Stanton on a paired display.",
    "map",
    "png"
  ],
  [
    "mining-desktop",
    "Mining by ship",
    "The desktop map lists Gold reports across systems, filtered for ships.",
    "map",
    "png"
  ],
  [
    "flight-moments",
    "Replay highlights",
    "A simulated flight debrief with two bookmarks and shortcuts to recorded flight highlights.",
    "flight",
    "png"
  ],
  [
    "setup-guide",
    "Your first flight",
    "The checklist for connecting local telemetry, restoring settings or pairing a display.",
    "setup",
    "png"
  ],
  [
    "settings-backup",
    "Back up and restore",
    "A simulator profile compared with the settings in a backup file before restoring.",
    "setup",
    "png"
  ],
  [
    "flight-assistant",
    "Flight assistant",
    "Readiness, automatic recording, voice warnings and privacy options on the PC.",
    "setup"
  ],
  [
    "route-preview",
    "Route sharing",
    "Review Wiley Flats, Area18 and Port Tressler before replacing the current route.",
    "map",
    "png"
  ],
  [
    "exploration-journal",
    "Exploration journal",
    "Location notes for Wiley Flats on Wala and a saved entry for Area18.",
    "map"
  ],
  [
    "local-mineables",
    "Local mineables",
    "Hadanite highlighted on Aberdeen in the hand tool section of the area report.",
    "map",
    "png"
  ],
  [
    "manage-flights",
    "Manage flights",
    "Select individual flights or choose Delete all flights before reviewing the confirmation.",
    "flight",
    "png"
  ]
];
const one=q=>document.querySelector(q);
const all=q=>document.querySelectorAll(q);
const viewer=one('#viewer');
const count=i=>String(i).padStart(2,'0');
const lowMotion=matchMedia('(prefers-reduced-motion: reduce)');
function reveal(image){
  if(!lowMotion.matches && image.getClientRects().length)
    image.animate([{opacity:.34,transform:'translateY(5px)'},{opacity:1,transform:'none'}],{duration:310,easing:'ease-out'});
}
for(const img of all('#heroImage,#featureImage,#largeImage'))img.addEventListener('load',()=>reveal(img));
const bundled='v1.0.1';
const url=i=>'/media/'+shots[i][0]+'.'+(shots[i][4]||'jpg')+'?v='+bundled;
const hero=one('#heroImage');
const gallery=one('.gallery');
let current=0,feature=1;
let visible=shots.map((_,index)=>index);

function select(index) {
  current=index;
  const [,title,description]=shots[current];
  for (const el of [hero,viewer.open && one('#largeImage')]) {
    if(!el)continue;
    el.src=url(current);
    el.alt=description;
  }
  one('#original').href=url(current);
  all('[data-title]').forEach(el=>el.textContent=title);
  const position=count(visible.indexOf(current)+1)+' / '+count(visible.length);
  all('[data-count]').forEach(el=>el.textContent=position);
}
function move(step){
  const next=(visible.indexOf(current)+step+visible.length)%visible.length;
  select(visible[next]);
}
function enlarge(index){
  viewer.showModal();
  select(index);
  one('#close').focus();
}
if(gallery){
  const tiles=shots.map(([,title,description],index)=>{
    const button=document.createElement('button');
    button.type='button';
    button.setAttribute('aria-haspopup','dialog');
    button.setAttribute('aria-label','Enlarge '+title);
    button.addEventListener('click',()=>enlarge(index));
    const image=new Image();
    image.loading='lazy';
    image.decoding='async';
    image.alt=description;
    image.src=url(index);
    const label=document.createElement('span');
    label.textContent=title;
    label.append(one('template#expand').content.cloneNode(true));
    button.append(image,label);
    gallery.append(button);
    return button;
  });
  function filter(group){
    visible=[];
    tiles.forEach((tile,i)=>{
      tile.hidden=group!=='all' && shots[i][3]!==group;
      if(!tile.hidden)visible.push(i);
    });
    all('[data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===group)));
    one('#total').textContent=visible.length+' screenshots';
  }
  all('[data-filter]').forEach(b=>b.addEventListener('click',()=>filter(b.dataset.filter)));
  filter('all');
}
all('#screen,.expand').forEach(el=>el.onclick=()=>enlarge(current));
one('.sample')?.addEventListener('click',()=>enlarge(feature));
one('#close')?.addEventListener('click',()=>viewer.close());
all('[data-move]').forEach(el=>el.onclick=()=>move(Number(el.dataset.move)));
all('[data-enlarge]').forEach(el=>el.onclick=()=>enlarge(Number(el.dataset.enlarge)));
all('details[data-slide]').forEach(el=>el.addEventListener('toggle',()=>{
  if(!el.open)return;
  feature=Number(el.dataset.slide);
  one('#featureImage').src=url(feature);
  one('#featureImage').alt=shots[feature][2];
  one('#featureCaption').textContent=shots[feature][1];
}));
for(const el of all('#viewer,#preview')){
  el.addEventListener('keydown',e=>{
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
      e.preventDefault();
      move(e.key==='ArrowLeft'?-1:1);
    }
  });
}
for(const el of all('#screen,#largeImage')){
  let start=null;
  el.addEventListener('touchstart',e=>{start=e.touches.length===1?e.touches[0]:null;},{passive:true});
  el.addEventListener('touchend',e=>{
    if(!start)return;
    const dx=e.changedTouches[0].clientX-start.clientX,dy=e.changedTouches[0].clientY-start.clientY;
    if(Math.abs(dx)>45&&Math.abs(dx)>2*Math.abs(dy)){
      if(e.cancelable)e.preventDefault();
      move(dx<0?1:-1);
    }
    start=null;
  },{passive:false});
}
// Some browsers do not expand collapsed release notes for deep links.
function openRelease(){
  const target=document.getElementById(location.hash.slice(1));
  const older=target?.closest('.previous-patch');
  if(older && !older.open){
    older.open=true;
    target.scrollIntoView();
  }
}
if(one('#patch-notes')){
  openRelease();
  addEventListener('hashchange',openRelease);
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
// Small independent lights leave the star field static between resizes.
const shimmer=one('.scintillation');
for(let i=0;i<36;i++){
  const point=document.createElement('i');
  point.style.cssText='left:'+((i*61+7)%100)+'%;top:'+((i*i*17+i*9+3)%96)+'%;animation-delay:-'+(i*.93)+'s;animation-duration:'+(3+i%7)+'s';
  shimmer.append(point);
}
let resizing;
window.addEventListener('resize',()=>{clearTimeout(resizing);resizing=setTimeout(stars,160);});

// Prefer GitHub's latest numbered release. The bundled links still work
// offline or while GitHub is serving a cached response for an older version.
async function latest(){
  const repo='ianarsenault-tn/Starlemetry';
  const root='https://github.com/'+repo+'/releases/';
  const setup='Starlemetry-Setup-x64.exe',portable='Starlemetry-Windows-x64.zip';
  const r=await fetch('https://api.github.com/repos/'+repo+'/releases/latest',
    {credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(5500)});
  if(!r.ok)return;
  const entry=await r.json(),tag=entry.tag_name;
  if(entry.draft||entry.prerelease||!entry.published_at||!/^v[0-9]+[.][0-9]+([.][0-9]+)?$/.test(tag))return;
  if(tag.localeCompare(bundled,'en',{numeric:true})<0)return;
  const asset=name=>entry.assets.find(x=>x.name===name&&x.state==='uploaded'&&x.size>0);
  // Switch only when both installation methods and both checksums belong to this release.
  const path=root+'download/'+tag+'/';
  for(const name of [setup,portable]){
    if(asset(name)?.browser_download_url!==path+name||
       asset(name+'.sha256')?.browser_download_url!==path+name+'.sha256')return;
  }
  for(const [selector,name] of [['setup',setup],['zip',portable]]){
    all('[data-'+selector+']').forEach(a=>a.href=path+name);
    all('[data-'+selector+'-checksum]').forEach(a=>a.href=path+name+'.sha256');
  }
  // Link newer releases to GitHub until the local patch notes catch up.
  all('[data-release]').forEach(a=>a.href=tag===bundled?'/patch-notes/':root+'tag/'+tag);
  all('[data-version]').forEach(x=>x.textContent='Version '+tag.slice(1));
  all('[data-size]').forEach(x=>x.textContent=Math.round(asset(setup).size/1048576)+' MiB');
  all('[data-zip-size]').forEach(x=>x.textContent=Math.round(asset(portable).size/1048576)+' MiB');
}
if(one('[data-setup]') && location.protocol==='https:')latest().catch(()=>{});
