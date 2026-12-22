const join=document.getElementById('mfJoin'),code=document.getElementById('mfCode'),statusLine=document.getElementById('mfPairNote');
join.onclick=async()=>{
  if(!/^[0-9]{8}$/.test(code.value)){statusLine.textContent='Enter all eight digits.';return}
  join.disabled=true;
  try{
    const r=await fetch('/pair',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:code.value}),signal:AbortSignal.timeout(7000)});
    if(!r.ok)throw Error();
    const {token,controls,simulator}=await r.json();
    code.value='';
    document.getElementById('mfPairing').hidden=true;
    const display=setupMfd({token,controls,simulator,remote:true});
    display.open();
    async function poll(){
      try{
        const response=await fetch('/api/vehicle',{headers:{'X-Starlemetry':token},signal:AbortSignal.timeout(2500)});
        if(!response.ok)throw Error();
        display.observe(await response.json());
      }catch{display.observe({status:'lost'})}
      setTimeout(poll,document.hidden?5000:180);
    }
    poll();
  }catch{
    statusLine.textContent='Could not pair. Check the code or restart sharing on the PC.';
    join.disabled=false;
  }
};
code.onkeydown=e=>{if(e.key==='Enter'&&!join.disabled)join.click()};
