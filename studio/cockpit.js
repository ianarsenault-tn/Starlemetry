function setupCockpit(){
  const touch=$('touchDialog'),pilot=$('pilotDialog');
  let pilotInfo=null,watch;
  const pc=async(path,method='GET',data)=>{
    if(!key)throw Error();
    const response=await fetch('/api/'+path,{method,headers:{'X-Starlemetry':key,'Content-Type':'application/json'},
      body:data?JSON.stringify(data):undefined,signal:AbortSignal.timeout(15000)});
    if(!response.ok)throw Error(String(response.status));
    return response.status===204?null:response.json();
  };
  $('openMfd').onclick=()=>{$('preferences').close();mfdDisplay.open()};
  $('openCombat').onclick=()=>{$('preferences').close();mfdDisplay.open('combat')};
  $('deckMfd').onclick=()=>{$('actionDeck').close();mfdDisplay.open()};
  function profile(value){
    pilotInfo=value;visible('pilotCard',!!value);visible('pilotRemove',!!value);visible('mfPilot',!!value);
    $('pilotInput').value=value?.handle||'';
    write('pilotDisplay',value?.display||'');write('pilotTag',value?.handle.slice(0,2).toUpperCase()||'');
    write('pilotPage',value?'@'+value.handle+' ↗':'');
    if(value)$('pilotPage').href='https://robertsspaceindustries.com/en/citizens/'+encodeURIComponent(value.handle);
    else $('pilotPage').removeAttribute('href');
    write('pilotRecord',value?.record||'—');write('pilotDate',value?.enlisted||'—');
    write('pilotOrg',value?.organization||'Not public');write('pilotRank',value?.title||'—');
    write('mfPilot',value?'@'+value.handle+(value.organization?' / '+value.organization:''):'');
  }
  async function lookup(mode){
    const field=$('pilotInput'),handle=field.value.trim();
    if(mode==='load'&&!/^[a-z0-9][a-z0-9_-]{1,58}[a-z0-9]$/i.test(handle)){
      write('pilotNote','Enter a valid handle, without @ or a profile URL.');return;
    }
    const buttons=[$('pilotLoad'),$('pilotCurrent'),$('pilotRemove'),field];
    for(const b of buttons)b.disabled=true;
    try{
      if(mode==='current'){
        const current=await pc('pilot/current');
        if(current.handle)field.value=current.handle;
        write('pilotNote',current.handle?'Check your handle, then choose Load profile.':'Connect to your character first or type a handle.');
        return;
      }
      if(mode==='load')write('pilotNote','Reading public RSI dossier…');
      profile(await pc('pilot',mode==='load'?'POST':mode==='remove'?'DELETE':'GET',mode==='load'?{handle}:null));
      write('pilotNote',pilotInfo?'Saved on this PC. Load again to refresh.':mode==='remove'?'Profile removed.':'Your live handle can fill this field. Only Load profile contacts RSI.');
    }catch(e){
      write('pilotNote',e.message==='429'?'Wait a few seconds before refreshing.':
        ['404','422'].includes(e.message)?'No matching public dossier. Check the handle or try again later.':
        'Profile unavailable. Check the connection and try again.');
    }finally{for(const b of buttons)b.disabled=false}
  }
  if(key)lookup('read');
  $('openPilot').onclick=()=>pilot.showModal();
  $('pilotCurrent').onclick=()=>lookup('current');
  $('pilotLoad').onclick=()=>lookup('load');
  $('pilotRemove').onclick=()=>lookup('remove');
  if(!key){
    for(const id of ['pilotInput','pilotLoad','pilotCurrent','touchStart'])$(id).disabled=true;
    write('pilotNote','Run Starlemetry.exe to import a profile.');
  }
  function status({hosts,session}){
    visible('touchSetup',!session);visible('touchSession',!!session);
    $('openTouch').classList.toggle('sharing',!!session);
    write('touchLabel',session?'Sharing on':'Pair device');
    $('quickPair').classList.toggle('sharing',!!session);
    $('quickPair').querySelector('span').textContent=$('touchLabel').textContent;
    write('touchNote','');
    if(!session){
      $('touchAddress').replaceChildren(...hosts.map(x=>new Option(x.name+' / '+x.address,x.address)));
      $('touchStart').disabled=!hosts.length;
      if(!hosts.length)write('touchNote','No private network found. Connect your PC to your home router and reopen this panel.');
      $('touchCommands').checked=false;
      clearInterval(watch);return;
    }
    write('touchMode',session.controls?'Game controls allowed':'Display and layout editing');
    visible('touchInvite',!!session.code);
    if(session.code && session.code!==$('touchCode').textContent){
      write('touchUrl',session.url);write('touchPrint',session.fingerprint.match(/../g).join(':'));
      const qr=qrcode(0,'M');qr.addData(session.url);qr.make();
      $('touchQr').innerHTML=qr.createSvgTag(5,20);
    }else if(!session.code)$('touchQr').replaceChildren();
    write('touchCode',session.code||'');
    write('touchPeer',session.device?'Connected · '+session.device:'Waiting for one device');
    clearInterval(watch);
    if(touch.open)watch=setInterval(()=>refresh('GET'),3000);
  }
  let pending=false;
  async function refresh(method){
    if(pending)return;
    pending=true;
    $('touchStart').disabled=true;
    try{
      if(!key){write('touchNote','Run Starlemetry.exe to pair a device.');return}
      const reply=await pc('touch',method,method==='POST'?{address:$('touchAddress').value,controls:$('touchCommands').checked}:null);
      status(reply||await pc('touch'));
    }catch{
      write('touchNote','Cannot reach the device service. Check your network and reopen this panel.');
    }finally{pending=false}
  }
  $('openTouch').onclick=()=>{touch.showModal();refresh('GET')};
  $('preferences').addEventListener('toggle',()=>{
    if(key&&$('preferences').open&&!touch.open)refresh('GET');
  });
  $('touchStart').onclick=()=>refresh('POST');
  $('touchStop').onclick=()=>refresh('DELETE');
  touch.addEventListener('close',()=>{clearInterval(watch);write('touchCode','');$('touchQr').replaceChildren()});
}
