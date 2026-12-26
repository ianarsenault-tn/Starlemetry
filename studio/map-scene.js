// Project an illustrative orbital frame into the existing GL renderer. Distances
// in this scene are presentation units and never feed flight instruments.
function createMapScene(state,visit){
  const stage=$('mapStage'),hud=$('mapOverlay'),ctx=hud.getContext('2d');
  const cyan='#36e5ff',gold='#ffbb5c',white='#e8f6ff',tau=Math.PI*2;
  const cache=new Map(),pointers=new Map(),targets=[];
  let request,active=false,redraw=true,tick=0,stamp=0,W=0,H=0,scale=1,hover=null,gesture=false,fade=null;
  let yaw=0,pitch=0,zoom=1,goal=1,origin=null,arrival=0,view='',aim=null;
  const motion=()=>playing&&flightFx.moving;
  function size(){
    if(!active)return;
    W=stage.clientWidth;H=stage.clientHeight;
    scale=Math.min(devicePixelRatio||1,quality.scale,Math.sqrt(quality.pixels/Math.max(1,W*H)));
    canvas.width=hud.width=Math.max(1,Math.round(W*scale));
    canvas.height=hud.height=Math.max(1,Math.round(H*scale));
    ctx.setTransform(scale,0,0,scale,0,0);redraw=true;
  }
  // Cache the real control bounds on layout changes. The render loop can then
  // position labels around both rows of switches without forcing a reflow.
  const controls=[stage.querySelector('.mapTools'),$('mapLayers'),$('mineOpen'),$('planOpen')];
  let controlBoxes=[],layoutDirty=true,canvasDirty=true;
  // Resize canvas buffers in the next map frame, outside WebKit's layout pass.
  const resize=new ResizeObserver(entries=>{
    layoutDirty=true;
    if(entries.some(e=>e.target===stage))canvasDirty=true;
  });
  function measure(){
    const frame=stage.getBoundingClientRect();
    controlBoxes=controls.map(el=>{
      const rect=el.getBoundingClientRect();
      return {x:rect.left-frame.left,y:rect.top-frame.top,w:rect.width,h:rect.height};
    }).filter(b=>b.w&&b.h);
    if(canvasDirty)size();
    layoutDirty=canvasDirty=false;
    refresh();
  }
  function start(){
    active=true;
    stage.prepend(canvas);
    canvas.setAttribute('aria-hidden','true');canvas.tabIndex=-1;
    resize.observe(stage);
    for(const el of controls)resize.observe(el);
    layoutDirty=canvasDirty=true;
  }
  function release(keep){
    request?.abort();
    for(const [key,value] of cache)if(!keep?.has(key)){
      engine.dispose(value);cache.delete(key);
    }
  }
  function stop(){
    active=false;resize.disconnect();release();
    fade?.remove();fade=null;
    pointers.clear();targets.length=0;hover=null;
    canvas.removeAttribute('aria-hidden');canvas.tabIndex=0;body.prepend(canvas);
    hud.width=hud.height=1;delete hud.dataset.loaded;
  }
  // Keep the last rendered frame during the model handoff, without retaining
  // a second high-resolution scene or enabling preserveDrawingBuffer.
  function capture(){
    if(!motion()||!hud.dataset.loaded||!W||!H)return;
    redraw=true;draw(performance.now());
    fade?.remove();fade=document.createElement('canvas');
    fade.width=canvas.width;fade.height=canvas.height;fade.className='mapFade';
    const layer=fade.getContext('2d');
    layer.drawImage(canvas,0,0);layer.drawImage(hud,0,0);
    hud.after(fade);
  }
  function reveal(){
    if(!fade)return;
    const frame=fade;
    const animation=frame.animate([{opacity:1},{opacity:0}],{duration:motion()?300:0,easing:'ease-out'});
    animation.onfinish=()=>{frame.remove();if(fade===frame)fade=null;};
  }
  function reset(){
    yaw=0;pitch=state.focus&&!state.points?0:.77;goal=zoom=1;aim=null;redraw=true;
    center();
  }
  // Same yaw, pitch, tilt and perspective as makeRenderer.rotate and the globe shader.
  function orientation(e){
    const art=e.art,profile=sceneProfile(e);
    return {angle:(profile.yaw??art.yaw??.51)+yaw+tick*.037,
      look:(profile.pitch??art.pitch??(e.style?.49:-.17))+pitch,
      tilt:profile.tilt??art.tilt??(e.style==='hub'?-.57:-.19)};
  }
  function center(){
    aim=null;redraw=true;
    const {pick,focus,points,showPois,filter}=state;
    const landmark=pick===focus&&!points&&showPois&&filter!=='Markers'&&focus?.mapped?.find(n=>!n.unmarked&&focus.asset.alias.includes(n.name));
    const coords=pick.coords||landmark?.coords;
    if(!coords)return;
    const [lat,lon]=coords.map(x=>x*Math.PI/180);
    const {angle,look}=orientation(state.focus.asset),delta=-lon-angle;
    aim={yaw:yaw+Math.atan2(Math.sin(delta),Math.cos(delta)),pitch:pitch+lat-look};
    goal=1;
  }
  const worlds=n=>n.children.filter(c=>c.type==='world');
  async function show(){
    const {system,focus,points}=state;
    origin=targets.find(t=>t.node===focus&&t.radius);
    targets.length=0;hover=null;stamp=0;arrival=performance.now();reset();
    hud.style.cursor='grab';delete hud.dataset.loaded;
    view=!focus?'system':points?'lagrange':'local';
    stage.dataset.view=view;
    const small=!focus?worlds(system):points?[focus,...(focus.parent.asset?[focus.parent]:[])]:worlds(focus);
    const jobs=new Map();
    if(focus&&!points)jobs.set(focus,{node:focus,small:false});
    for(const node of small)jobs.set(node.asset.file,{node,small:true});
    // Keep only models needed by this view. Avoid concurrent high-res decodes.
    release(jobs);
    const {signal}=request=new AbortController();
    let failed=0;
    write('mapNotice',engine?'Loading models…':'3D unavailable · Enable WebGL 2');
    if(!engine){reveal();return;}
    for(const [id,job] of jobs){
      if(cache.has(id))continue;
      try{
        const bytes=await binary(job.node.asset.file,signal);
        const object=await engine.readModel(bytes,signal,job.small?384:0);
        if(signal.aborted){engine.dispose(object);return;}
        cache.set(id,object);redraw=true;
        if(!job.small){arrival=performance.now();reveal();}
      }catch{
        if(signal.aborted)return;
        failed++;
      }
    }
    if(signal.aborted)return;
    if(view!=='local'||!cache.has(focus))reveal();
    write('mapNotice',failed?'Some 3D models are unavailable':'');
    hud.dataset.loaded=focus?.asset.file||system.name;
  }
  function refresh(){redraw=true;}
  function circle(x,y,r,color,fill=false){
    ctx.beginPath();ctx.arc(x,y,r,0,tau);
    if(fill){ctx.fillStyle=color;ctx.fill();}
    else {ctx.strokeStyle=color;ctx.stroke();}
  }
  // A perimeter marks area coverage without inventing surface coordinates.
  function miningRing(x,y,r){
    ctx.save();
    ctx.setLineDash([Math.max(4,r*.13),Math.max(3,r*.035)]);
    ctx.lineDashOffset=-tick*6;
    ctx.lineWidth=1.5;
    circle(x,y,r+8,'#73ecc3d9');
    ctx.restore();
  }
  function halo(x,y,r,color){
    const g=ctx.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,color+'88');g.addColorStop(.45,color+'24');g.addColorStop(1,color+'00');
    circle(x,y,r,g,true);
  }
  function star(x,y,r){
    const tint=state.system.name==='Pyro'?'#ff845a':state.system.name==='Nyx'?'#86dbff':'#ffd490';
    ctx.save();ctx.globalCompositeOperation='lighter';
    halo(x,y,r*(4.7+.18*Math.sin(tick*1.4)),tint);halo(x,y,r*2,tint);
    ctx.translate(x,y);ctx.scale(1,.027);halo(0,0,r*6,tint);ctx.restore();
    const g=ctx.createRadialGradient(x-r*.27,y-r*.27,r*.18,x,y,r);
    g.addColorStop(0,'#ffffff');g.addColorStop(.74,'#fff9e2');g.addColorStop(1,tint);
    circle(x,y,r,g,true);circle(x,y,r+3,tint+'88');
    for(let i=0;i<72;i++){
      const a=i*tau/72,s=r*(1.17+.04*Math.cos(i*23+tick));
      circle(x+Math.cos(a)*s,y+Math.sin(a)*s,i%6?.55:1.1,tint+'aa',true);
    }
  }
  function project(r,a){
    const t=a+yaw,z=r*Math.sin(t)*Math.cos(pitch);
    const perspective=1/(1-z/Math.max(W,H)*.38);
    return {x:W*.5+r*Math.cos(t)*perspective,y:H*.475+r*Math.sin(t)*Math.sin(pitch)*perspective,z,perspective};
  }
  function ring(r,major=false){
    ctx.beginPath();
    for(let i=0;i<=160;i++){
      const p=project(r,i*tau/160);
      ctx.lineTo(p.x,p.y);
    }
    ctx.strokeStyle=major?'#82c7ee70':'#6098c34a';ctx.stroke();
    for(let i=0;i<72;i++){
      const p=project(r,i*tau/72);
      circle(p.x,p.y,i%6?.65:1.3,'#a8dbf290',true);
    }
  }
  function drawModel(node,x,y,r,small){
    const e=node.asset,object=cache.get(small?e.file:node),profile=sceneProfile(e);
    if(!object){
      circle(x,y,r,'#092039ed',true);circle(x,y,r,'#73e4ff80');return;
    }
    const orientationNow=orientation(e),{tilt}=orientationNow;
    const angle=small?(profile.yaw??e.art.yaw??.51)+tick*.022:orientationNow.angle;
    const look=small?profile.pitch??e.art.pitch??-.17:orientationNow.look;
    engine.draw(object,{k:e.style?20:e.kind.endsWith('giant')?1:e.number<4?e.number:4,
      haze:e.haze,angle,tilt,pitch:look,radius:r/H,cx:x/W,cy:y/H,
      zoom:1,light:small?.79:profile.sun??e.art.sun??(e.style?.61:.47),shift:.05+tick*.012,
      atmosphere:e.atmosphere,clouds:e.cloudLayer&&clouds?1:0,time:tick,detail:quality.detail,
      terrain:profile.terrain??0,skipSky:small,nebula:!!e.style});
  }
  function belongs(node,parent){
    for(let n=node;n;n=n.parent)if(n===parent)return true;
    return false;
  }
  function accent(node){
    return belongs(state.plan,node)?gold:belongs(state.here,node)||belongs(state.jump,node)||hover===node||node===state.pick?cyan:
      state.mining?.worlds.has(node)||state.mining?.parents.has(node)?'#73ecc3':white;
  }
  function hit(node,x,y,radius){
    targets.push({node,x,y,radius,contains:(a,b)=>Math.hypot(a-x,b-y)<=Math.max(radius,14)});
  }
  const boxes=[],pictograms=new Map();
  function label(node,x,y,r,text=node.name,mini=false,optional=false){
    const color=accent(node),tag=belongs(state.here,node)?'YOU':belongs(state.jump,node)?'QT':belongs(state.plan,node)?'PIN':
      state.mining?.worlds.has(node)?'REF':state.mining?.parents.has(node)?'↳':'';
    const selected=node===state.pick,icon=node.symbol;
    const font=icon?bounded(W*.0105,12,16)+(selected?1:0):mini||W<610?11:bounded(W*.012,13,17);
    ctx.font='600 '+font+'px "Segoe UI", sans-serif';
    const extra=icon?font+9:0,pad=18+extra+(tag?35:0);
    const width=Math.min(ctx.measureText(text).width+pad,W*(selected?.78:.55)),height=font+(icon?15:12);
    const offset=r+height/2+7,side=r+width/2+9;
    const positions=[[x,y+offset],[x,y-offset],[x+side,y],[x-side,y],
      [x+side,y-offset],[x-side,y-offset],[x+side,y+offset],[x-side,y+offset]];
    let box;
    for(const [a,b] of positions){
      const left=bounded(a-width/2,5,W-width-5),top=bounded(b-height/2,4,H-height-5);
      if(boxes.some(p=>left<p.x+p.w+5&&left+width>p.x-5&&top<p.y+p.h+5&&top+height>p.y-5))continue;
      box={x:left,y:top,w:width,h:height};break;
    }
    if(!box){
      if(optional)return;
      box={x:bounded(x-width/2,5,W-width-5),y:bounded(y+(y>H/2?-offset:offset)-height/2,4,H-height-5),w:width,h:height};
    }
    boxes.push(box);
    const bx=box.x,by=box.y;
    if(icon){
      const ax=bounded(x,bx+5,bx+width-5),ay=bounded(y,by+4,by+height-4);
      const dist=Math.hypot(ax-x,ay-y);
      if(dist>r){
        ctx.beginPath();ctx.moveTo(x+(ax-x)*r/dist,y+(ay-y)*r/dist);
        ctx.lineTo(ax,ay);ctx.strokeStyle=color+(selected?'ee':'78');ctx.stroke();
      }
    }
    ctx.beginPath();ctx.roundRect(bx,by,width,height,4);
    ctx.fillStyle=selected?color:color===white?'#041122e6':'#062133f7';ctx.fill();
    if(color!==white&&!selected){ctx.strokeStyle=color+'9c';ctx.stroke();}
    ctx.textAlign='left';ctx.textBaseline='middle';ctx.fillStyle=selected?'#021728':color;
    if(icon){
      if(!pictograms.has(icon))pictograms.set(icon,new Path2D(icon.path));
      ctx.save();ctx.translate(bx+8,by+(height-font-4)/2);ctx.scale((font+4)/24,(font+4)/24);
      ctx.lineWidth=2;ctx.lineJoin=ctx.lineCap='round';ctx.strokeStyle=selected?'#021728':'#9fe2ff';
      ctx.stroke(pictograms.get(icon));ctx.restore();
    }
    ctx.fillText(text,bx+9+extra,by+height*.5,Math.max(1,width-pad+1));
    if(tag){
      ctx.font='bold 10px Consolas, monospace';ctx.textAlign='right';
      ctx.fillText(tag,bx+width-8,by+height*.5);
    }
    targets.push({node,contains:(a,b)=>a>=bx-2&&a<=bx+width+2&&b>=by-3&&b<=by+height+3});
  }
  function route(points){
    const source=points.find(p=>belongs(state.here,p.node));
    if(!source)return;
    for(const [dest,color] of [[state.plan,gold],[state.jump,cyan]]){
      const end=points.find(p=>belongs(dest,p.node));
      if(!end||end===source)continue;
      ctx.save();ctx.setLineDash([7,6]);ctx.lineDashOffset=-tick*12;
      ctx.beginPath();ctx.moveTo(source.x,source.y);
      ctx.quadraticCurveTo((source.x+end.x)/2,Math.min(source.y,end.y)-H*.15,end.x,end.y);
      ctx.strokeStyle=color;ctx.lineWidth=1.6;ctx.stroke();ctx.restore();
    }
  }
  function globe(p){
    const {x,y,r,node}=p;
    ctx.save();ctx.globalCompositeOperation='destination-out';circle(x,y,r+.1,'black',true);ctx.restore();
    drawModel(node,x,y,r,true);
    const color=accent(node);
    circle(x,y,r+.7,'#accefa4d');
    if(color!==white){
      circle(x,y,r+5,color+'aa');circle(x,y,r+10+Math.sin(tick*2)*2,color+'45');
    }
    if(state.mining?.worlds.has(node)||state.mining?.parents.has(node))miningRing(x,y,r);
    boxes.push({x:x-r,y:y-r,w:2*r,h:2*r});hit(node,x,y,r);
  }
  function systemScene(intro){
    const bodies=worlds(state.system),radius=Math.min(W*(W<520?.34:.406),H*.54)*zoom*(.82+.18*intro);
    const phases=[-.58,2.42,3.78,.38,-1.32];
    const objects=bodies.map((node,i)=>{
      const distance=radius*(.34+.66*i/(bodies.length-1));
      ring(distance,accent(node)!==white);
      const p=project(distance,phases[i]+.13*(1-intro));
      return {...p,node,r:radius*(node.asset.kind.endsWith('giant')?.119:.09)*p.perspective};
    });
    route(objects);star(W/2,H*.475,radius*.074);
    boxes.push({x:W/2-radius*.09,y:H*.475-radius*.09,w:radius*.18,h:radius*.18});
    objects.sort((a,b)=>a.z-b.z);
    for(const p of objects)globe(p);
    for(const p of objects)label(p.node,p.x,p.y,p.r);
  }
  function lagrange(intro){
    const {focus}=state,r=Math.min(W*.286,H*.46)*zoom*(.9+.1*intro);
    ring(r,true);
    const a=-.21,primary=project(0,0),secondary=project(r,a);
    const points=[project(.60*r,a),project(1.38*r,a),project(r,a+Math.PI),project(r,a-Math.PI/3),project(r,a+Math.PI/3)];
    ctx.save();ctx.setLineDash([4,6]);ctx.strokeStyle='#72d5ee88';ctx.beginPath();
    for(const p of [points[2],primary,points[1],secondary,points[3],primary,points[4],secondary])ctx.lineTo(p.x,p.y);
    ctx.stroke();ctx.restore();
    if(focus.parent.asset)globe({...primary,node:focus.parent,r:r*.17});
    else star(primary.x,primary.y,r*.12);
    globe({...secondary,node:focus,r:r*.102});
    label(focus.parent,primary.x,primary.y,r*.18);label(focus,secondary.x,secondary.y,r*.11);
    for(const [i,p] of points.entries()){
      const n=focus.points[i],color=n===state.pick?gold:n.children.length?cyan:'#a4c4df';
      halo(p.x,p.y,17,color);circle(p.x,p.y,7,color);circle(p.x,p.y,2.6,color,true);
      hit(n,p.x,p.y,10);label(n,p.x,p.y,7,n.name,true);
    }
  }
  function orbitalMarkers(node,x,y,r){
    const {angle,look,tilt}=orientation(node.asset);
    const projectOM=(a,pole)=>{
      const u=pole?0:Math.sin(a),v=pole?pole*Math.cos(look):-Math.sin(look)*Math.cos(a);
      return {x:x+1.47*r*(u*Math.cos(tilt)-v*Math.sin(tilt)),y:y-1.47*r*(v*Math.cos(tilt)+u*Math.sin(tilt))};
    };
    ctx.beginPath();
    for(let i=0;i<=100;i++){const p=projectOM(tau*i/100,0);ctx.lineTo(p.x,p.y);}
    ctx.strokeStyle='#55aed577';ctx.stroke();
    const nodes=node.children.filter(n=>n.type==='marker');
    nodes.forEach((n,i)=>{
      const p=projectOM(angle+(i<4?Math.PI/2:0)+(i%2)*Math.PI,i<2?1-i*2:0);
      const color=accent(n);
      circle(p.x,p.y,6,'#061627',true);circle(p.x,p.y,5,color);circle(p.x,p.y,2,cyan,true);
      hit(n,p.x,p.y,10);label(n,p.x,p.y,5,n.name,true);
    });
  }
  function surfacePins(node,x,y,r){
    const {angle,tilt,look}=orientation(node.asset),distance=3.83;
    const projected=[];
    const weight=n=>n===state.pick?4:n===hover?3:n===state.plan?2:n===state.here||n===state.jump?1:0;
    for(const site of node.mapped){
      const [lat,lon]=site.coords.map(d=>d*Math.PI/180);
      const u=Math.sin(lon+angle)*Math.cos(lat),h=Math.cos(lon+angle)*Math.cos(lat);
      const v=Math.sin(lat)*Math.cos(look)-h*Math.sin(look);
      const z=h*Math.cos(look)+Math.sin(lat)*Math.sin(look);
      if(z<=1/distance)continue;
      const f=r*Math.sqrt(distance*distance-1)/(distance-z);
      const a=x+f*(u*Math.cos(tilt)-v*Math.sin(tilt)),b=y-f*(u*Math.sin(tilt)+v*Math.cos(tilt));
      if(a<0||a>W||b<0||b>H)continue;
      projected.push({site,a,b});
      const keep=site===state.pick?10:5;
      boxes.push({x:a-keep,y:b-keep,w:keep*2,h:keep*2});
    }
    // Keep the dot on its projected coordinate even in a dense cluster.
    // Only labels yield to the selected site or to a higher priority label.
    projected.sort((p,q)=>weight(q.site)-weight(p.site));
    for(let i=projected.length-1;i>=0;i--){
      const {site,a,b}=projected[i];
      const color=accent(site);
      circle(a,b,5,'#001021',true);circle(a,b,5,color);circle(a,b,2.4,color,true);
      if(weight(site))circle(a,b,9+Math.sin(tick*2),color+'ac');
      if(site===state.pick)circle(a,b,13,color+'90');
      hit(site,a,b,6);
    }
    // All pins keep their exact position and remain interactive. Reveal more
    // captions as the globe grows, with the pilot's selection always first.
    let budget=bounded(Math.floor(r*r/4100),3,28);
    for(const {site,a,b} of projected){
      if(!weight(site)&&budget<=0)break;
      const before=boxes.length;
      label(site,a,b,site===state.pick?13:6,site.name,true,site!==state.pick);
      if(boxes.length>before)budget--;
    }
  }
  function local(intro){
    const {focus,pick}=state,port=focus.type==='station';
    const markers=state.filter==='Markers',sites=state.filter==='POIs';
    const nearby=focus.children.filter(n=>n.asset&&!n.asset.status);
    // Leave space above the globe for the layer switch on short map panels.
    const inset=port?0:W<420&&H>=200?Math.min(102,H*.44):H<415?Math.min(52,H*.18):0;
    const radius=Math.min(W,H-inset)*zoom*(port?.425:markers?.264:sites?.354:nearby.length?.239:.309);
    const x=W*.5+((origin?.x??W*.5)-W*.5)*(1-intro);
    const cy=inset+(H-inset)*.47;
    const y=cy+((origin?.y??cy)-cy)*(1-intro);
    const r=radius*intro+(origin?.radius??radius*.58)*(1-intro);
    drawModel(focus,x,y,r,false);
    if(intro<.72)return;
    if(state.reportWorld===focus)miningRing(x,y,r);
    if(!port&&state.showPois)surfacePins(focus,x,y,r);
    if(markers){orbitalMarkers(focus,x,y,r);return;}
    if(sites){
      if(port&&pick!==focus)label(pick,x,H*.83,0,pick.name,true);
      return;
    }
    if(!port&&nearby.length){
      const rx=Math.min(W*.39,Math.max(r*1.48,W*.31*zoom)),ry=Math.min(r*1.44,H*.365);
      ctx.beginPath();ctx.ellipse(x,y,rx,ry,-.09,0,tau);ctx.strokeStyle='#84bbef52';ctx.stroke();
      const objects=nearby.map((node,i)=>{
        const a=(i+.25)*tau/nearby.length-.84+yaw;
        const u=rx*Math.cos(a),v=ry*Math.sin(a);
        return {node,x:x+u*.996+v*.09,y:y+v*.996-u*.09,r:node.asset.style?6:bounded(r*.15,9,36)};
      });
      route(objects);
      for(const p of objects){
        if(!p.node.asset.style)globe(p);
        else {
          const c=accent(p.node)===gold?gold:cyan;
          halo(p.x,p.y,18+Math.sin(tick*2)*4,c);
          ctx.save();ctx.translate(p.x,p.y);ctx.rotate(Math.PI/4);ctx.strokeStyle=c;ctx.strokeRect(-5,-5,10,10);ctx.restore();
          circle(p.x,p.y,2,c,true);hit(p.node,p.x,p.y,9);
        }
      }
      for(const p of objects)label(p.node,p.x,p.y,p.r,p.node.name,W<780,true);
    }
  }
  function draw(now){
    if(layoutDirty)measure();
    if(!W||!H)return;
    const animate=motion(),diff=Math.abs(goal-zoom);
    if(!redraw&&!diff&&!aim&&(!animate||now-stamp<1000/quality.fps-1))return;
    const dt=bounded((now-stamp)/1000,0,.09);stamp=now;redraw=false;
    if(animate&&!pointers.size){
      tick+=dt;
      if(state.pick.coords){
        yaw-=dt*.037;
        if(aim)aim.yaw-=dt*.037;
      }
    }
    if(aim){
      const t=animate?1-Math.exp(-dt*9):1;
      yaw+=(aim.yaw-yaw)*t;pitch+=(aim.pitch-pitch)*t;
      if(Math.hypot(aim.yaw-yaw,aim.pitch-pitch)<.0005)aim=null;
    }
    zoom=diff<.001||!animate?goal:zoom+(goal-zoom)*(1-Math.exp(-dt*15));
    const intro=animate?1-Math.pow(1-bounded((now-arrival)/650,0,1),3):1;
    targets.length=boxes.length=0;ctx.clearRect(0,0,W,H);
    boxes.push(...controlBoxes);
    if(view!=='local'||!cache.has(state.focus)){
      engine?.draw(null,{k:21,haze:[.12,.43,.78],angle:yaw,pitch,radius:.5,cx:.5,cy:.5,light:.4,zoom:1,time:tick});
    }
    if(view==='system')systemScene(intro);
    else if(view==='lagrange')lagrange(intro);
    else local(intro);
  }
  function adjust(amount){goal=bounded(goal*amount,.55,2.6);redraw=true;}
  function rotate(dx,dy){
    aim=null;
    yaw+=dx*.007;
    pitch=bounded(pitch+dy*.006,...(view==='local'?[-1.3,1.3]:[.18,1.53]));redraw=true;
  }
  function find(x,y){
    let nearest,distance=Infinity;
    for(let i=targets.length-1;i>=0;i--){
      const t=targets[i];
      if(!state.showPois&&t.node.type==='site')continue;
      if(!t.contains(x,y))continue;
      if(t.node.type!=='site'||!t.radius)return t;
      const d=Math.hypot(t.x-x,t.y-y);
      if(d<distance){nearest=t;distance=d;}
    }
    return nearest;
  }
  const distance=()=>{const [a,b]=pointers.values();return Math.max(1,Math.hypot(a.x-b.x,a.y-b.y));};
  hud.onpointerdown=e=>{
    if(e.button!==0)return;
    hud.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,{x:e.offsetX,y:e.offsetY});
    gesture=pointers.size>1;hud.style.cursor='grabbing';
  };
  hud.onpointermove=e=>{
    const p=pointers.get(e.pointerId),x=e.offsetX,y=e.offsetY;
    if(!p){
      const node=find(x,y)?.node;
      if(node!==hover){hover=node;redraw=true;hud.style.cursor=node?'pointer':'grab';}
      return;
    }
    const dx=x-p.x,dy=y-p.y;
    if(!gesture&&Math.hypot(dx,dy)<4)return;
    gesture=true;
    const pinch=pointers.size===2&&distance();
    p.x=x;p.y=y;
    if(pinch)adjust(distance()/pinch);
    else rotate(dx,dy);
  };
  hud.onpointerup=e=>{
    if(!pointers.delete(e.pointerId))return;
    hud.style.cursor='grab';
    const target=find(e.offsetX,e.offsetY);
    if(!gesture&&target)visit(target.node);
  };
  hud.onpointercancel=hud.onlostpointercapture=e=>pointers.delete(e.pointerId);
  hud.onpointerleave=()=>{hover=null;redraw=true;};
  hud.addEventListener('wheel',e=>{e.preventDefault();adjust(Math.exp(-e.deltaY*.0012));},{passive:false});
  $('mapPlus').onclick=()=>adjust(1.23);$('mapMinus').onclick=()=>adjust(1/1.23);
  $('mapReset').onclick=reset;
  function key(e){
    const actions={ArrowLeft:()=>rotate(-15,0),ArrowRight:()=>rotate(15,0),ArrowUp:()=>rotate(0,-15),ArrowDown:()=>rotate(0,15),
      '=':()=>adjust(1.2),'+':()=>adjust(1.2),'-':()=>adjust(1/1.2),r:reset};
    if(actions[e.key]){e.preventDefault();actions[e.key]();}
  }
  return {start,stop,show,refresh,center,capture,draw,key};
}
