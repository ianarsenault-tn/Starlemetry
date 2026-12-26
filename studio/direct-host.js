function hostMfdLink(read,report){
  let active=null,cancel=null,retry,poll,failures=0;
  function stop(){
    clearTimeout(retry);clearInterval(poll);
    const previous=cancel;
    active=null;cancel=null;
    previous?.();
  }
  async function check(){
    const current=active;
    try{
      const state=await read();
      if(current===active)sync(state.session?.link);
    }catch{if(current===active)stop()}
  }
  function start(){
    const link=active;
    if(!link||cancel)return;
    let token=null,pending=0;
    async function request(op,body,ticket,device){
      const response=await fetch('/api/touch/link',{method:'POST',keepalive:op==='close',
        headers:{'X-Starlemetry':key,'Content-Type':'application/json',
          'X-Mfd-Link':link.id,'X-Mfd-Operation':op,'X-Mfd-Session':ticket||'','X-Mfd-Device':device||''},
        body:JSON.stringify(body??{}),signal:AbortSignal.timeout(op==='actions/trigger'?15000:6000)});
      return {status:response.status,value:response.ok&&response.status!==204?await response.json():null};
    }
    function ready(channel){
      failures=0;report('connected');
      channel.onmessage=async event=>{
        if(active!==link||typeof event.data!=='string'||event.data.length>49152||pending>=8){channel.close();return}
        pending++;
        try{
          const {id,op,body,ticket,device}=JSON.parse(event.data);
          if((op!=='workspace/save'&&event.data.length>16384)||!Number.isSafeInteger(id)||!['pair','resume','mfd','save','workspace/read','workspace/save','vehicle','navigation','plan','plan/save','map/model','hull','actions/catalog',
              'actions/list','actions/lock','actions/trigger'].includes(op))throw Error();
          if(token?ticket!==token:!['pair','resume'].includes(op))throw Error();
          const reply=await request(op,body,ticket,device);
          if(['pair','resume'].includes(op)&&reply.value?.token){
            token=reply.value.token;
            if(channel.readyState!=='open'){request('close',null,token).catch(()=>{});return}
            check();
          }
          // Keep messages well inside Safari's SCTP limit, including the hull scan.
          const text=JSON.stringify(reply);
          for(let i=0;i<text.length;i+=10000){
            if(channel.bufferedAmount>4194304)throw Error();
            channel.send(JSON.stringify([id,text.slice(i,i+10000),i+10000>=text.length]));
          }
        }catch{channel.close()}
        finally{pending--}
      };
    }
    cancel=directMfd({...link,ready,stage:report,ended:reason=>{
      // Revoke any touch-owned game ticket on tab close as well as link loss.
      // When the user already paused or unpaired, the bridge rejects this call.
      if(token)request('close',null,token).catch(()=>{});
      if(active!==link)return;
      cancel=null;report(reason);
      if(reason==='unsupported')return;
      retry=setTimeout(async()=>{
        await check();
        if(active===link)start();
      },Math.min(20000,1000*2**Math.min(5,failures++)));
    }});
  }
  function sync(link){
    if(!link){stop();return}
    if(active?.id===link.id){
      // The bridge rotates the invitation key after the first successful PIN.
      active.seed=link.seed;
      return;
    }
    stop();active=link;failures=0;
    poll=setInterval(check,20000);start();
  }
  window.addEventListener('pagehide',stop);
  window.addEventListener('pageshow',e=>{if(e.persisted)check()});
  return sync;
}
