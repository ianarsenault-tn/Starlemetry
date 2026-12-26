const join=document.getElementById('mfJoin'),code=document.getElementById('mfCode'),statusLine=document.getElementById('mfPairNote');
const title=document.getElementById('mfPairTitle'),invite=document.getElementById('mfInvite');
const polling=mobilePolling();
let session,display;
function resume(){
  const headers={'X-Starlemetry-Resume':session?'retry':'open'};
  if(session)headers['X-Starlemetry']=session.token;
  return fetch('/resume',{method:'POST',headers,signal:AbortSignal.timeout(6000)});
}
async function start(response){
  session=await response.json();
  code.value='';
  document.getElementById('mfPairing').hidden=true;
  display=setupMfd({...session,remote:true});
  display.open();
  polling.start(poll);
}
async function poll(current){
  let delay=180;
  try{
    const response=await fetch(display.wantsNavigation?'/api/navigation':'/api/vehicle',{headers:{'X-Starlemetry':session.token},signal:AbortSignal.timeout(2500)});
    if(response.status===403){
      display.observe({status:'lost'});
      const next=session.remember?await resume():null;
      if(next && !next.ok && ![403,404,409].includes(next.status))throw Error();
      if(!next?.ok){
        const issue=next?.status===409?'Active in another tab. Reload to use this one.':'Pairing ended. Open device settings on the PC.';
        display.observe({status:'lost',issue});
        return null;
      }
      session=await next.json();
      await display.reconnect(session);
    }else if(response.ok){
      const sample=await response.json();
      if(current())display.observe(sample);
    }
    else throw Error();
  }catch{
    display.observe({status:'lost'});
    delay=2000;
  }
  return delay;
}
async function openDevice(){
  try{
    const r=await resume();
    if(r.ok)return await start(r);
    if(r.status===404){
      title.textContent='Pair this display';
      invite.hidden=false;
      return;
    }
    if(r.status!==403)throw Error();
    title.textContent='Device already paired';
    statusLine.textContent='Use the original browser or unpair the old device on the PC.';
  }catch{
    title.textContent='Waiting for your PC';
    statusLine.textContent='Check that sharing is on and both devices are on the same network.';
    setTimeout(openDevice,3000);
  }
}
join.onclick=async()=>{
  if(!/^[0-9]{8}$/.test(code.value)){statusLine.textContent='Enter all eight digits.';return}
  join.disabled=true;
  try{
    const r=await fetch('/pair',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:code.value}),signal:AbortSignal.timeout(7000)});
    if(!r.ok)throw Error();
    await start(r);
  }catch{
    statusLine.textContent='Could not pair. Check the code or restart sharing on the PC.';
    join.disabled=false;
  }
};
code.onkeydown=e=>{if(e.key==='Enter'&&!join.disabled)join.click()};
openDevice();
