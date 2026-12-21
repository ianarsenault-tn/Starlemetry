// Recording remains entirely in the local bridge. This transient, bounded
// history is for the viewer only. Empty samples create gaps in the speed trace.
function createRecorderTrace(){
  const span=30000,mini=$('recMini'),trace=$('recTrace');
  let live=false,started=0,points=[],lastPaint=-Infinity;
  function sample(s,now){
    if(!live)return;
    const v=s.status==='online'&&valid(s.flight?.speed)?s.flight.speed:null;
    const last=points.at(-1);
    if(last&&now-last.t<75&&(v===null)===(last.v===null))return;
    points.push({t:now,v});
    while(points[0].t<now-span||points.length>500)points.shift();
  }
  function update(active,r){
    if(active!==live){
      points=[];live=active;
      if(live){
        started=performance.now()-r.durationMs;
        if(recent)sample(recent,performance.now());
      }
    }
    visible('recScope',live||!!playback);
    visible('recMini',live);
    lastPaint=-Infinity;
  }
  function plot(el,data,end,events,peak){
    const small=el===mini,w=el.clientWidth,h=el.clientHeight;
    if(!w||!h)return;
    if(el.width!==w*2||el.height!==h*2){el.width=w*2;el.height=h*2;}
    const ctx=el.getContext('2d');
    ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,w,h);
    const length=small?6000:span,low=h-(small?4:18),high=small?4:21;
    const x=t=>w-5-(end-t)*(w-10)/length;
    const y=v=>low-(low-high)*v/peak;
    ctx.font='11px Consolas, monospace';ctx.textBaseline='middle';
    if(!small){
      ctx.fillStyle='#65bafa2b';
      for(let i=0;i<=2;i++)ctx.fillRect(4,low-(low-high)*i/2,w-8,1);
      for(let a=0;a<=30;a+=5){
        const at=x(end-a*1000);
        ctx.fillStyle='#65bafa35';ctx.fillRect(at,high,1,low-high);
        ctx.textAlign=a===30?'left':a===0?'right':'center';ctx.fillStyle='#a0c5e3';
        if(w>360||a%10===0)ctx.fillText(a?'−'+a+' s':playback?'Replay':'Now',at,h-6);
      }
    }
    let last=null;
    ctx.strokeStyle=small?'#ff9d93':'#29deff';ctx.lineWidth=small?1.45:1.85;
    ctx.lineJoin='round';ctx.beginPath();
    for(const p of data){
      if(!valid(p.v)){last=null;continue;}
      if(p.t>end)break;
      if(last&&p.t-last.t<450)ctx.lineTo(x(p.t),y(p.v));
      else ctx.moveTo(x(p.t),y(p.v));
      last=p;
    }
    ctx.stroke();
    if(last&&end-last.t<500){
      ctx.fillStyle=small?'#ff9d93':'#caf8ff';ctx.beginPath();ctx.arc(x(last.t),y(last.v),small?1.85:3,0,Math.PI*2);ctx.fill();
    }
    if(small)return;
    let edge=w;
    for(let i=events.length-1;i>=0;i--){
      const e=events[i],t=e.t+(playback?0:logAt);
      if(t>end)continue;
      if(t<end-span||(!playback&&t<started))break;
      const at=x(t),label=e.label||'Event',textWidth=ctx.measureText(label).width;
      ctx.fillStyle=e.warning?'#ffb152':'#85d2ff';
      ctx.globalAlpha=.52;ctx.fillRect(at,16,1,low-16);ctx.globalAlpha=1;
      ctx.fillRect(at-2,15,5,3);
      const left=bounded(at-textWidth/2,4,w-textWidth-5);
      if(left+textWidth>edge)continue;
      ctx.textAlign='left';ctx.fillText(label,left,8);edge=left-12;
    }
  }
  function draw(now,animate){
    const show=diag.open&&!libraryOpen&&!$('diagnosticData').hidden;
    if((!live&&(!playback||!show))||now-lastPaint<(animate?80:500))return;
    lastPaint=now;
    let data=points,end=now;
    if(playback){
      const p=playback;end=p.position;data=[];
      for(let i=p.at(end-span);i<=p.cursor;i++){
        const point=p.points[i],v=point.s.flight?.speed??null;
        if(i!==p.cursor&&data.length&&point.t-data.at(-1).t<75&&valid(v)===valid(data.at(-1).v))continue;
        data.push({t:point.t,v});
      }
    }
    let peak=10;
    for(const p of data)if(valid(p.v))peak=Math.max(peak,p.v);
    if(live)plot(mini,data,end,[],peak);
    if(show){
      const last=data.at(-1);
      write('scopeReading',last&&end-last.t<500&&valid(last.v)?measure(last.v,'m/s',1):'No speed data');
      plot(trace,data,end,playback?.events.entries||liveLog.entries,peak);
    }
  }
  return {update,sample,draw};
}
