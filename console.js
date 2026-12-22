// Standalone, in-memory demonstration. No bridge, user data or game APIs.
(()=>{
  'use strict';
  const root=document.querySelector('.trainer');
  const find=q=>root.querySelector(q);
  const pads=find('#pads'),meters=find('#meters'),log=find('#log'),ship=find('#vessel');
  const record=find('#demoRecord'),play=find('#demoPlay'),seek=find('#demoSeek'),time=find('#demoTime');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const initial=()=>({gear:false,boost:false,lights:true,shields:true,faces:[100,93,86,75],hull:100,pings:0,hits:0});
  let data=initial(),view='flight',clip=[],mode='idle',start=0,position=0,duration=0,frame=0,tick;
  const actions=[
    ['gear','Landing gear','M4 5h16M12 5v10M5 13l7-5 7 5M5 13v3m14-3v3M8 19a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm14 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z'],
    ['boost','Boost','M5 12l7-8 7 8M5 20l7-8 7 8'],
    ['ping','Sensor ping','M21 12a9 9 0 1 1-9-9M17 12a5 5 0 1 1-5-5M12 12l8-8'],
    ['lights','Lights','M11 5H8a7 7 0 0 0 0 14h3ZM15 6h7m-7 4h7m-7 4h7m-7 4h7'],
    ['shields','Shields','M12 2l9 4v5q0 7-9 11-9-4-9-11V6ZM12 6v12'],
    ['hit','Take a hit','M3 12h5m8 0h5M12 3v5m0 8v5M4 6l4 3m8 6 4 3M18 4l-3 4M9 16l-3 4M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z']
  ];
  const faces=['Front','Right','Rear','Left'];
  const arcs=faces.map((face,i)=>{
    const arc=document.createElementNS('http://www.w3.org/2000/svg','path');
    arc.setAttribute('d','M-90 -98A133 133 0 0 1 90 -98');
    arc.setAttribute('transform','rotate('+i*90+')');
    find('#arcs').append(arc);
    return arc;
  });
  const buttons=actions.map(([id,label,path])=>{
    const b=document.createElement('button');
    b.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+path+'"/></svg>'+label+'<span></span>';
    b.dataset.pad=id;b.onclick=()=>press(id);
    pads.append(b);return b;
  });
  const rows=Array.from({length:4},()=>{
    const row=document.createElement('div');
    row.innerHTML='<dt></dt><dd></dd>';meters.append(row);return row;
  });
  // A small, schematic subset of the desktop catalog. Thumbnails come from
  // the same model renders as Starlemetry's destination browser.
  const systems={
    Hurston:['Industrial world','Lorville','Everus Harbor','Arial','Aberdeen','Magda','Ita'],
    Crusader:['Gas giant','Orison','Seraphim Station','Cellin','Daymar','Yela'],
    ArcCorp:['Urban world','Area18','Baijini Point','Lyria','Wala'],
    microTech:['Frozen world','New Babbage','Port Tressler','Calliope','Clio','Euterpe']
  };
  const locations={
    Arial:'HDMS-Bezdek',Aberdeen:'Klescher Rehabilitation Facility',Magda:'HDMS-Hahn',Ita:'HDMS-Ryder',
    Cellin:'Ashburn Channel Aid Shelter',Daymar:'ArcCorp Mining Area 141',Yela:'ArcCorp Mining Area 157',
    Lyria:'Operations Depot Lyria-1',Wala:'Wiley Flats',Calliope:'Hasbin Hall',Clio:"Kant’s Peak",Euterpe:'Devlin Scrap & Salvage'
  };
  const facilities={
    'Everus Harbor':'Cargo Center','Seraphim Station':'Seraphim Clinic',
    'Baijini Point':'Platinum Bay','Port Tressler':'Pharmacy'
  };
  const field=find('.orbitView'),places=find('#places'),target=find('#setTarget');
  const coords=[[20,28],[72,18],[80,68],[33,83],[14,61]];
  let planet='',focus='',selection='';
  function chooseSite(name){
    selection=name;
    for(const b of places.children)b.setAttribute('aria-pressed',String(b.textContent===name));
    target.textContent='Set waypoint';
  }
  function mapTo(world='',body=world){
    const changed=planet!==world||!field.childElementCount;
    planet=world;focus=body;
    const entry=systems[planet],orbit=entry?entry.slice(2):Object.keys(systems);
    find('#allStanton').disabled=!entry;
    find('#mapPath').textContent=world?' / '+world:' system';
    if(changed){
      field.replaceChildren();
      for(const [i,size] of [32,51,71,92].entries()){
        const path=document.createElement('i');
        path.style.width=size+'%';path.style.transform='rotate('+(-15+2*i)+'deg)';
        field.append(path);
      }
      for(const [i,name] of [planet,...orbit].entries()){
        if(!name){const star=document.createElement('div');star.className='sun';field.append(star);continue}
        const [x,y]=i?coords[i-1]:[50,50],node=document.createElement('button');
        node.style.left=x+'%';node.style.top=y+'%';
        node.className='bodyNode '+(!i?'hub':!world?'world':facilities[name]?'station':'');
        node.dataset.body=name;
        const img=new Image();img.alt='';img.src='media/map/'+name.replaceAll(' ','-')+'.webp';
        const label=document.createElement('span');label.textContent=name;
        node.append(img,label);
        node.onclick=()=>{mapTo(world||name,name);field.querySelector('[aria-pressed=true]')?.focus({preventScroll:true})};
        field.append(node);
      }
      if(!reduced.matches)field.animate([{opacity:.28,transform:'scale(.92)'},{opacity:1,transform:'none'}],{duration:400,easing:'ease-out'});
    }
    for(const el of field.querySelectorAll('button'))el.setAttribute('aria-pressed',String(el.dataset.body===body));
    const station=facilities[body],moon=locations[body],site=station||moon||entry?.[1];
    find('#objectType').textContent=!world?'Star system':station?'Orbital station':moon?'Moon of '+world:entry[0];
    find('#objectName').textContent=body||'Stanton';
    find('#objectNote').textContent=!world?'Select a planet to explore its moons, orbital station and a featured landing zone.':
      station?'In orbit above '+world+'. Choose the station or a service inside it.':
      moon?'Choose the moon or its featured surface location.':'Select a destination below, or choose a moon or station on the map.';
    places.replaceChildren();
    for(const name of world?[body,site]:orbit){
      const b=document.createElement('button');b.textContent=name;
      b.onclick=()=>world?chooseSite(name):mapTo(name);
      places.append(b);
    }
    target.hidden=!world;
    chooseSite(body);
  }
  function destination(){
    find('#destination').hidden=!data.target;
    find('#demoTarget').textContent=data.target||'';
  }
  function setDestination(value){
    if(mode==='playing'||mode==='paused')return;
    data.target=value;
    log.textContent=value?'Waypoint set · '+value:'Waypoint cleared.';
    if(mode==='recording')capture('waypoint');
    destination();
    if(value)find('button[data-view=flight]').click();
  }
  target.onclick=()=>setDestination(selection===focus?focus:selection+' / '+focus);
  find('#clearTarget').onclick=()=>setDestination('');
  find('#allStanton').onclick=()=>mapTo();
  function paint(){
    destination();
    target.disabled=find('#clearTarget').disabled=mode==='playing'||mode==='paused';
    const flight=view==='flight',d=data,values=d.faces.map(n=>d.shields?n:0);
    const weakest=Math.min(...values),speed=d.gear?48:d.boost?380:185;
    find('#readout').textContent=flight?'Speed':'Hull';
    find('#reading').textContent=flight?speed:d.hull;
    find('#units').textContent=flight?'m/s':'%';
    const stats=flight?[['Altitude',d.gear?'126 m':'3,280 m'],['Vertical',d.gear?'-3 m/s':'0 m/s'],['Shields',weakest+'%'],['Hull',d.hull+'%']]:
      faces.map((label,i)=>[label,values[i]+'%']);
    rows.forEach((row,i)=>{
      row.firstChild.textContent=stats[i][0];row.lastChild.textContent=stats[i][1];
      row.lastChild.classList.toggle('weak',stats[i][1].endsWith('%')&&parseInt(stats[i][1])<40);
    });
    find('#scopeLabel').textContent=!d.shields?'Shields offline':flight?(d.gear?'Final approach':d.boost?'Boost active':'Cruise'):'Shield faces';
    arcs.forEach((arc,i)=>{
      arc.style.opacity=values[i]===0 ? .13 : .32+values[i]*.0068;
      arc.style.stroke=values[i]<40?'#ffae59':'#52e9ff';
    });
    ship.classList.toggle('lit',d.lights);ship.classList.toggle('down',d.gear);ship.classList.toggle('boost',d.boost);
    const names=[d.gear?'Down':'Up',d.boost?'Active':'Ready',d.pings?'Sent '+d.pings:'Ready',d.lights?'On':'Off',d.shields?'On':'Off',d.hits?'Hits '+d.hits:'Simulate'];
    buttons.forEach((b,i)=>{
      const val=d[b.dataset.pad];
      if(typeof val==='boolean')b.setAttribute('aria-pressed',String(val));
      b.lastChild.textContent=names[i];
      b.disabled=mode==='playing'||mode==='paused';
    });
  }
  function effect(id){
    if(reduced.matches)return;
    if(id==='ping'){
      const pulse=find('#pulse');
      pulse.style.transformOrigin='center';
      pulse.animate([{opacity:1,transform:'scale(.15)'},{opacity:0,transform:'scale(1.24)'}],{duration:1000,easing:'ease-out'});
    }
    if(id==='hit')find('.scope').animate([{filter:'brightness(2) sepia(.7)'},{filter:'none'}],{duration:460});
  }
  function press(id){
    if(mode==='playing'||mode==='paused')return;
    const d=data;
    if(id==='hit'){
      const side=[3,0,1,2][d.hits++%4];
      const absorbed=d.shields?Math.min(42,d.faces[side]):0;
      d.faces[side]-=absorbed;
      d.hull=Math.max(0,d.hull-Math.ceil((42-absorbed)/3));
      log.textContent=absorbed===42?faces[side]+' shield absorbed the hit.':'Hull at '+d.hull+'%. Reset to restore your ship.';
    }else if(id==='ping'){
      d.pings++;log.textContent='Sensor pulse sent · '+d.pings+' total';
    }else{
      d[id]=!d[id];
      if(id==='gear'&&d.gear)d.boost=false;
      if(id==='boost'&&d.boost)d.gear=false;
      log.textContent={gear:d.gear?'Gear down · Slowing for approach.':'Gear up · Returning to cruise.',
        lights:d.lights?'Navigation lights on.':'Navigation lights off.',
        boost:d.boost?'Boost active · Gear up.':'Cruise speed restored.',
        shields:d.shields?'Shield generator online.':'Shields off · Hits now damage the hull.'}[id];
    }
    if(mode==='recording')capture(id);
    paint();effect(id);
  }
  for(const b of root.querySelectorAll('.consoleViews button'))b.onclick=()=>{
    view=b.dataset.view;root.dataset.view=view;
    find('.consoleMain').hidden=view==='map';
    find('.demoMap').hidden=view!=='map';
    if(view==='map'&&!field.childElementCount)mapTo();
    for(const tab of b.parentNode.children)tab.setAttribute('aria-pressed',String(tab===b));
    paint();
  };
  // Keep only state changes and their original timing. The recording never leaves this tab.
  function capture(id){
    clip.push({t:id?Math.min(performance.now()-start,30000):0,id,state:structuredClone(data),message:log.textContent});
  }
  function clock(){
    const elapsed=mode==='recording'?Math.min(30000,performance.now()-start):position;
    time.textContent='0:'+String(Math.floor(elapsed/1000)).padStart(2,'0');
    seek.value=elapsed;
  }
  function transport(){
    const recording=mode==='recording',playing=mode==='playing',paused=mode==='paused';
    record.disabled=playing||paused;
    record.setAttribute('aria-pressed',String(recording));
    record.lastChild.textContent=recording?'Stop':'Record';
    play.disabled=seek.disabled=!duration||recording;
    play.textContent=playing?'Pause':paused?'Resume':'Replay';
    seek.max=duration||30000;
    paint();clock();
  }
  function finish(){
    clearInterval(tick);
    duration=Math.min(30000,Math.max(500,Math.ceil(performance.now()-start)));
    mode='idle';position=0;
    log.textContent='Flight captured · Select Replay to watch.';
    transport();
  }
  record.onclick=()=>{
    if(mode==='recording')return finish();
    mode='recording';clip=[];start=performance.now();duration=position=0;
    log.textContent='Recording · Try the controls, then press Stop.';
    capture(null);transport();
    tick=setInterval(()=>{clock();if(performance.now()-start>=30000)finish()},100);
  };
  function showAt(t,jump=false){
    position=Math.min(t,duration);
    const before=frame;
    if(jump)frame=0;
    while(frame+1<clip.length&&clip[frame+1].t<=position)frame++;
    if(jump||frame!==before){
      const event=clip[frame];data=structuredClone(event.state);
      log.textContent=frame?'Replay · '+event.message:'Replay · Starting conditions';
      paint();if(!jump)effect(event.id);
    }
    clock();
  }
  play.onclick=()=>{
    clearInterval(tick);
    if(mode==='playing'){mode='paused';transport();return}
    if(mode!=='paused'||position>=duration)position=0;
    mode='playing';start=performance.now()-position;showAt(position,true);transport();
    tick=setInterval(()=>{
      showAt(performance.now()-start);
      if(position>=duration){
        clearInterval(tick);mode='idle';log.textContent='Replay complete · Controls ready.';transport();
      }
    },50);
  };
  seek.oninput=()=>{
    clearInterval(tick);mode='paused';showAt(Number(seek.value),true);transport();
  };
  find('#demoReset').onclick=()=>{
    clearInterval(tick);mode='idle';clip=[];duration=position=0;data=initial();if(field.childElementCount)mapTo();transport();
    log.textContent='Ship restored · Recording cleared.';
  };
  transport();
})();
