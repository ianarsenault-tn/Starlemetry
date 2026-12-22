// Flight effects draw over the existing WebGL scene or one instrument. No
// extra WebGL contexts. Instrument coordinates match the two SVG viewBoxes.
function flightArtwork(){
  const PI=Math.PI,TAU=PI*2,S=Math.sin,C=Math.cos;
  const cyan='#29deff',ice='#cdf5ff',blue='#56c4ff',gold='#ffb152',paper='#edf7ff';
  const unit=v=>Math.min(1,Math.max(0,v));
  const ramp=(lo,hi,v)=>unit((v-lo)/(hi-lo));
  const smooth=(lo,hi,v)=>{const k=ramp(lo,hi,v);return k*k*(3-2*k)};
  const mix=(a,b,k)=>a+(b-a)*k;
  const frac=u=>u-Math.floor(u);
  let ctx,R,W,H,seed=1177;
  const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  const lines=Array.from({length:510},()=>[random()*TAU,random(),random(),random()]);
  function begin(el,w,h,x,y,r){
    if(el.hidden)el.hidden=false;
    ctx=el.getContext('2d');
    ctx.setTransform(el.width/w,0,0,el.height/h,0,0);
    ctx.clearRect(0,0,w,h);ctx.translate(x,y);R=r;
  }
  function path(pts,col,lw=1,alpha=1){
    if(alpha<=0)return;
    ctx.globalAlpha=unit(alpha);ctx.beginPath();ctx.moveTo(pts[0],pts[1]);
    for(let i=2;i<pts.length;i+=2)ctx.lineTo(pts[i],pts[i+1]);
    ctx.strokeStyle=col;ctx.lineWidth=lw;ctx.stroke();ctx.globalAlpha=1;
  }
  function ring(x,y,r,col,lw=1,alpha=1,start=0,end=TAU){
    if(alpha<=0||r<=0||end<=start)return;
    ctx.globalAlpha=unit(alpha);ctx.beginPath();ctx.arc(x,y,r,start,end);
    ctx.strokeStyle=col;ctx.lineWidth=lw;ctx.stroke();ctx.globalAlpha=1;
  }
  function flare(x,y,r,color,alpha,squash=1){
    if(alpha<=0||r<=0)return;
    ctx.save();ctx.translate(x,y);ctx.scale(1,squash);ctx.globalAlpha=unit(alpha);
    const grad=ctx.createRadialGradient(0,0,0,0,0,r);
    grad.addColorStop(0,color);grad.addColorStop(.42,color+'55');grad.addColorStop(1,color+'00');
    ctx.fillStyle=grad;ctx.fillRect(-r,-r,r*2,r*2);ctx.restore();
  }
  function ticks(r,n,h,start=-PI/2,span=TAU,fade=.6,accent=5){
    for(let i=0;i<n+(span<TAU?1:0);i++){
      const a=start+span*i/n,s=C(a),c=S(a),b=i%accent===0,d=r-h*(b?1:.43);
      path([s*r,c*r,s*d,c*d],b?ice:blue,b?1.5:1,fade*(b?1:.61));
    }
  }
  function corners(r,span,col,opacity){
    for(const dx of [-1,1])for(const dy of [-1,1]){
      path([dx*(r-span),dy*r,dx*r,dy*r,dx*r,dy*(r-span)],col,1.65,opacity);
    }
  }
  // A pinhole camera looks along the drive axis. Moving the stars in depth
  // gives the near ones longer trails than the ones still in the distance.
  function tunnel(t,amp,fx,cinema){
    if(amp<.001)return;
    const distance=t*(cinema?.58:.41);
    ctx.save();ctx.globalCompositeOperation='lighter';
    for(let i=0;i<(cinema?lines.length:290);i++){
      const [a,u,v,q]=lines[i];
      const depth=1-frac(u+distance*(.42+.82*v)),d=.75+.37*q;
      const far=R*d/(depth+.14+.27*amp),near=R*d/(depth+.14);
      if(far>W+H)continue;
      const dx=C(a),dy=S(a),x=near*dx,y=near*dy;
      const f=amp*fx*(.18+.79*q*q)*smooth(.72,1.12,near/R);
      const endColor=q>.92?paper:q>.56?'#5cdfff':'#4d98ff';
      const start=Math.max(R,near-(near-far)*(.28+.72*v));
      if(near<start)continue;
      if(q>.88)path([start*dx,start*dy,x,y],'#218aff',4,f*.13);
      path([start*dx,start*dy,x,y],endColor,.35+1.25*q*q,f*.61);
      path([mix(start,near,.91)*dx,mix(start,near,.91)*dy,x,y],ice,.6+q,f*.72);
    }
    ctx.restore();
  }
  function shock(age,r,fx,col=cyan){
    if(age<0||age>1)return;
    const k=1-Math.pow(1-age,2.6),alpha=fx*(1-age)**2;
    const rad=r*(1+.99*k);
    ring(0,0,rad,col,r*.045,alpha*.18);
    ring(0,0,rad,col,2,alpha);
    ring(0,0,rad-5,col,1,alpha*.34);
  }

  function alignment(q,t,opacity,fx){
    const cal=valid(q.calibration)?unit(q.calibration):null;
    const spool=valid(q.spool)?unit(q.spool):null;
    const d=R*(1.19+.07*(1-(cal??0)));
    ring(0,0,d,blue,1,opacity*.4);
    ticks(d-.036*R,96,.048*R,t*.046,TAU,opacity*.78,8);
    for(const [i,val] of [cal,spool].entries()){
      if(val==null)continue;
      const c=i?ice:cyan,rad=i?1.061*R:d,end=-PI/2+TAU*val;
      ring(0,0,rad,c,i?1.3:2.8,opacity*(i?.8:.97),-PI/2,end);
      const x=C(end)*rad,y=S(end)*rad;
      flare(x,y,.15*R,c,fx*opacity*.9);
      flare(x,y,.28*R,ice,fx*opacity*.9,.051);
    }
    for(let i=0;i<4;i++){
      ctx.save();ctx.rotate(i*PI/2);const h=d+R*.066;
      path([-6,-h,0,-h+5,6,-h],paper,1.6,opacity);ctx.restore();
    }
    corners(d*.86,.125*R,ice,opacity*.65);
  }

  function travel(view,phase,age,transitTime,q,cinema,hasTarget){
    const fx=cinema?1:.74;
    const entered=phase==='arrival',align=phase==='align';
    const amp=align?0:entered?1-smooth(0,.52,age):smooth(0,.56,age);
    const globe=view.k<20;
    const size=view.radius*H*(globe?1.009:.91);
    const x=W*view.cx,y=H*view.cy;
    const room=Math.min(W-x,x,y,H-y);
    // The HUD stays clear of the text, header and deck as the user zooms.
    const fit=1-smooth(room*.76,room*.99,size);
    begin($('sceneFX'),W,H,x,y,Math.max(8,size));
    if(hasTarget&&fit>0&&(align||(!entered&&age<.32))){
      alignment(q,age,fit*(align?1:1-smooth(0,.32,age)),fx);
    }
    if(align)return;
    tunnel(transitTime,amp,fx,cinema);
    if(!hasTarget)return;
    const length=cinema?1.65:1.1;
    shock(age/length,R*(entered?1.005:1.12),fx);
    if(cinema)shock((age-.17)/length,R*1.045,.43,ice);
    const pulse=Math.exp(-(((age-.16)*4.1)**2));
    if(pulse>.008){
      const sx=-R*.68,sy=-R*.733;
      flare(sx,sy,R*.75,blue,pulse*fx*.74);
      flare(sx,sy,R*1.26,ice,pulse*fx,.021);
      flare(sx,sy,R*.067,paper,pulse);
    }
    if(amp>.02){
      for(let i=0;i<(cinema?5:3);i++){
        const p=frac(transitTime*.82+i/(cinema?5:3)),s=R*(1.018+.65*p*p);
        ring(0,0,s,blue,R*.036,amp*(1-p)*.155*fx);
        ring(0,0,s,blue,1.1,amp*(1-p)*.48*fx);
      }
    }
    if(entered&&fit>0){
      const lock=smooth(.1,.71,age);
      const a=fit*lock*(1-smooth(cinema?2.8:1.5,cinema?3.6:2.2,age));
      corners(R*(1.32-.48*lock),R*.14,cyan,a);
      for(let i=0;i<4;i++){
        const start=-PI*.21+PI*.5*i;
        ring(0,0,R*1.059,cyan,1.3,a*.83,start,start+.42*PI);
      }
    }
  }
  function entry(f,t,cinema){
    const speed=unit((f.speed-25)/280),density=unit(Math.sqrt(f.density));
    const alpha=density*(.33+.67*speed)*(cinema?1:.66);
    begin($('sceneFX'),W,H,0,0,H);
    const shade=speed>.62?'#ff9e59':'#459dff';
    for(const edge of [0,W]){
      flare(edge,H*.7,W*.24,shade,.59*alpha,1.4*H/W);
      flare(edge,H*.56,W*.075,ice,.3*alpha,6*H/W);
    }
    for(let i=0;i<(cinema?116:64);i++){
      const [,u,v,q]=lines[i],p=frac(u+t*(.34+v*.59)*(.8+speed));
      const side=i%2?1:-1,x=W*(.5+side*(.32+.13*q+.085*p)),y=H*(1.13-1.33*p);
      const len=H*(.012+.08*speed)*(.46+.54*v);
      path([x,y,x+side*len*.2,y-len],i%3?ice:shade,.75+q,alpha*S(p*PI)*(.35+.57*q));
    }
  }
  function scene(view,phase,age,transitTime,s,cinema,hasTarget,air){
    W=innerWidth;H=innerHeight;
    const el=$('sceneFX'),scale=Math.min(devicePixelRatio||1,1.3,Math.sqrt(2100000/(W*H)));
    const w=Math.round(W*scale),h=Math.round(H*scale);
    if(el.width!==w||el.height!==h){el.width=w;el.height=h;}
    if(air)entry(s.flight,transitTime,cinema);
    else travel(view,phase,age,transitTime,s.qt||{},cinema,hasTarget);
  }

  const cells=[];
  for(let j=-13;j<=13;j++)for(let i=-13;i<1;i++){
    const x=.09*(i+(j&1)*.5),y=.078*j,rad=Math.hypot(x,y);
    if(rad>.49&&rad<1.04&&-x>Math.abs(y)*.82)cells.push([x,y,Math.hypot(x+.995,y)]);
  }
  function ripple(t,color,fx){
    if(t<0||t>1.48)return;
    const p=t/1.48,k=1-(1-p)**2.8,alpha=(1-p)*fx;
    ctx.save();ctx.globalCompositeOperation='lighter';
    flare(-R,0,R*(.53+.29*p),color,.52*alpha,1.24);
    for(const [x,y,d] of cells){
      const l=unit(1-Math.abs(d-k*.94)/.265)*alpha;
      if(l<=0)continue;
      ctx.globalAlpha=unit(l*.8);ctx.strokeStyle=color;ctx.lineWidth=1;
      ctx.beginPath();
      for(let n=0;n<6;n++){
        const a=TAU*n/6+PI/6;
        ctx.lineTo(R*(x+.046*C(a)),R*(y+.046*S(a)));
      }
      ctx.closePath();ctx.stroke();ctx.fillStyle=color;ctx.globalAlpha=unit(l*.38);ctx.fill();
    }
    ctx.globalAlpha=1;
    const a=.035+unit(k*1.64)*.69;
    for(const r of [1,1.025,1.058]){
      ring(0,0,R*r,color,r===1?R*.055:1.2,alpha*(1-p),PI-a,PI+a);
    }
    for(let i=0;i<47;i++){
      const angle=PI+(frac(i*.617)-.5)*1.26;
      if(Math.abs(angle-PI)<.108)continue;
      const d=R*(1+k*(.05+.29*frac(i*.74))),x=C(angle),y=S(angle);
      path([x*d,y*d,x*(d+R*.065*(1-p)),y*(d+R*.065*(1-p))],color,1.2,alpha*.84);
    }
    ctx.restore();
  }
  // Bubble and overall readings carry no direction. Keep their response symmetric.
  function shields(hits,now,cinema){
    const fx=cinema?1:.8;
    for(const hit of hits){
      const elapsed=(now-hit.time)/(cinema?1:.74);
      if(elapsed>=1.48)continue;
      ctx.save();
      if(hit.angle==null){
        const p=elapsed/1.48;
        ring(0,0,R*(.64+.36*p),hit.color,8,fx*(1-p)*.32);
        ring(0,0,R*(.64+.36*p),hit.color,1.8,fx*(1-p));
        ring(0,0,R,hit.color,13,fx*(1-p)**2*.85);
      }else{
        ctx.rotate((hit.angle+90)*PI/180);
        ripple(elapsed,hit.color,fx);
      }
      ctx.restore();
    }
  }

  // Use the loaded GLB's packed position and intensity data. Sampling once
  // keeps the assembly pass independent of the full hull's point count.
  let cloud,projected,dots,buffer,texels;
  const px=428;
  function survey(bytes,cinema){
    const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
    const start=28+view.getUint32(12,true),total=Math.floor((bytes.length-start)/12);
    const count=Math.min(total,cinema?32000:18000);
    cloud=new Float32Array(count*4);
    let maxRadius=.01;
    for(let i=0;i<count;i++){
      const offset=start+Math.floor(i*total/count)*12;
      for(let j=0;j<3;j++)cloud[i*4+j]=view.getInt16(offset+2*j,true)/32767;
      cloud[i*4+3]=bytes[offset+11];
      maxRadius=Math.max(maxRadius,Math.hypot(cloud[i*4],cloud[i*4+2]));
    }
    for(let i=0;i<cloud.length;i+=4)for(let j=0;j<3;j++)cloud[i+j]/=maxRadius;
    if(!projected){
      projected=document.createElement('canvas');projected.width=projected.height=px;
      dots=projected.getContext('2d');buffer=dots.createImageData(px,px);texels=buffer.data;
    }
  }
  function project(t){
    const turn=smooth(.12,3.24,t),az=1.09*(1-turn),el=.38+(PI/2-.38)*turn;
    const rampup=1-smooth(0,1.35,t),scale=px*(.42-.011*turn);
    const cx=C(az),sx=S(az),cy=C(el),sy=S(el);
    texels.fill(0);
    for(let i=0;i<cloud.length;i+=4){
      const x=cloud[i],y=cloud[i+1],z=cloud[i+2];
      const side=x*sx+z*cx,height=y*cy-side*sy,depth=y*sy+side*cy;
      const U=x*cx-z*sx;
      const k=scale/(1-depth*.15*(1-turn));
      const a=px/2+U*k+rampup*54*S(i*3.48+t);
      const b=px/2-height*k+rampup*65*C(i*1.63+t*.9);
      if(a<0||b<0||a>=px-1||b>=px-1)continue;
      const idx=(Math.floor(b)*px+Math.floor(a))*4;
      const light=cloud[i+3]*(.75+.49*depth);
      texels[idx]+=light*.32;texels[idx+1]+=light;texels[idx+2]+=light*1.6;texels[idx+3]+=light+64;
      texels[idx+4]+=light*.08;texels[idx+5]+=light*.6;texels[idx+6]+=light;texels[idx+7]+=light*.53;
    }
    dots.putImageData(buffer,0,0);
    ctx.drawImage(projected,-R,-R,R*2,R*2);
  }
  function scan(t,fx){
    const reveal=smooth(2.77,5.7,t),y=R*(2*reveal-1);
    corners((.87-.19*smooth(.6,2.85,t))*R,R*.103,ice,.68*(1-smooth(5.1,6,t)));
    if(reveal<1){
      ctx.save();ctx.beginPath();ctx.rect(-R,y,2*R,R-y);ctx.clip();
      ctx.globalAlpha=.72+.28*smooth(0,2,t);
      project(t);ctx.restore();
    }
    if(reveal>0){
      ctx.save();ctx.beginPath();ctx.rect(-R,-R,2*R,y+R);ctx.clip();
      ctx.drawImage($('shipPlan'),-119,-119,238,238);
      ctx.restore();
    }
    if(t>2.74&&t<5.77){
      const a=smooth(2.74,3.23,t)*(1-smooth(5.11,5.77,t));
      const w=R*Math.sqrt(Math.max(.24,1-(y*y)/(R*R)))*.9;
      ctx.save();ctx.globalCompositeOperation='lighter';
      path([-w,y,w,y],ice,1.72,a);path([-w,y-4,w,y-4],cyan,1,a*.4);
      flare(0,y,1.3*w,cyan,.79*a*fx,.061);
      for(const i of [-1,1]){
        path([i*(w+9),y-4,i*(w+3),y,i*(w+9),y+4],cyan,2,a);
        flare(w*i,y,R*.11,ice,a*fx);
      }
      ctx.restore();
    }
  }
  function defense(hits,charge,scanAge,now,cinema){
    const el=$('shieldFX');
    begin(el,420,360,210,178,139);
    el.toggleAttribute('data-scan',scanAge!=null);
    if(scanAge!=null)scan(scanAge*6,cinema?1:.73);
    shields(hits,now,cinema);
    for(const edge of charge)if(edge&&now-edge.time<.38){
      const a=1-smooth(0,.38,now-edge.time),x=C(edge.angle)*R,y=S(edge.angle)*R;
      flare(x,y,cinema?26:18,cyan,a*.89);
      flare(x,y,5,ice,a);
    }
  }
  function landing(height,touchdown,age,pings,now,cinema,level){
    begin($('approachFX'),360,360,180,180,150);
    const tint=level==='caution'?gold:level==='danger'?'#ff796d':cyan;
    if(touchdown){
      const lock=smooth(0,cinema?.61:.4,age);
      for(const d of [-1,1]){
        const end=d<0?.75*PI:2.25*PI;
        ring(0,0,150,tint,2.7,.9,end-(d<0?lock*PI/4:0),end+(d>0?lock*PI/4:0));
      }
      shock(age/(cinema?1.55:1.05),R,cinema?.92:.65,tint);
      if(level==='caution')path([-9,139,0,130,9,139],tint,2.7,lock);
      else path([-12,135,-3,144,14,126],tint,2.7,lock);
      return;
    }
    if(cinema){
      const top=164+10*unit(height/130);
      for(let i=-7;i<=7;i++)path([i*14,top,i*25,180],tint,.7,.24);
      for(let i=0;i<4;i++){
        const y=top+(180-top)*((i+frac(height*.08))/4)**2;
        path([-95,y,95,y],tint,.85,.25);
      }
    }
    for(const [i,h] of [20,10,5].entries()){
      const elapsed=now-pings[i];
      const glint=1-smooth(0,cinema?.88:.57,elapsed);
      const y=133+i*10,w=20+glint*23;
      path([-w,y-6,0,y,w,y-6],height<=h?tint:blue,2,height<=h?.95:.29);
      if(glint>0)flare(0,y,59,tint,glint*.75,.2);
    }
  }
  return {scene,defense,landing,survey};
}
