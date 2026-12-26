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
  $('openPilot').onclick=()=>{if(!body.classList.contains('streamer'))pilot.showModal()};
  $('pilotCurrent').onclick=()=>lookup('current');
  $('pilotLoad').onclick=()=>lookup('load');
  $('pilotRemove').onclick=()=>lookup('remove');
  if(!key){
    for(const id of ['pilotInput','pilotLoad','pilotCurrent','touchStart'])$(id).disabled=true;
    write('pilotNote','Run Starlemetry.exe to import a profile.');
  }
  let directStatus='';
  const host=hostMfdLink(()=>pc('touch'),stage=>{
    directStatus=({service:'Cannot reach mfd.starlemetry.com. Check your internet connection. Retrying…',
      link:'Could not start Wi-Fi pairing. Check your PC network. Retrying…',
      timeout:'Check local network access on both devices. Retrying…',
      unsupported:'Open the dashboard in a current browser with WebRTC enabled.'})[stage]||'';
    write('touchNote',directStatus);
  });
  const transport=$('touchTransport');
  transport.onchange=()=>write('touchTransportHelp',transport.value==='web'?
    'Scan a secure link in Safari. Internet access introduces the devices. Instruments and controls travel directly over Wi-Fi. Keep the dashboard tab open.':
    'The PC hosts this page without internet access. Safari may warn about its local certificate. Verify the fingerprint before proceeding.');
  if(key)pc('touch').then(state=>host(state.session?.link)).catch(()=>{});
  const allow=$('touchAllow');
  let revision;
  function status({hosts,session,remembered,error,allowed,revision:version}){
    clearInterval(watch);
    host(session?.link);
    const setup=!session&&!remembered,inviting=!!session?.code;
    revision=version;
    visible('touchAccess',!setup&&!inviting&&typeof allowed==='boolean');
    allow.checked=!!allowed;
    write('touchAdvice',allowed?'Enable Game Telemetry Actions in Star Citizen, then choose Unlock live on your device. Turning this off locks the device immediately.':
      'View only. You can still use the star map and edit layouts. Turn this on to allow commands without pairing again.');
    visible('touchSetup',setup);visible('touchSession',!setup);
    visible('touchResume',remembered&&!session);visible('touchUnpair',remembered);
    visible('touchStop',!!session);
    write('touchStop',remembered?'Pause sharing':inviting?'Cancel pairing':'Stop sharing');
    write('touchTitle',remembered?'Paired device':setup||inviting?'Pair a device':'Connected device');
    $('openTouch').classList.toggle('sharing',!!session);
    write('touchLabel',session?'Sharing on':remembered?'Paired device':'Pair device');
    $('quickPair').classList.toggle('sharing',!!session);
    $('quickPair').querySelector('span').textContent=$('touchLabel').textContent;
    write('touchNote',error||(session?.link?directStatus:''));
    visible('touchInvite',!!session&&(inviting||remembered));
    visible('touchPin',inviting);visible('touchBookmark',!!session?.remember);
    write('touchCode',session?.code||'');
    if(setup){
      $('touchAddress').replaceChildren(...hosts.map(x=>new Option(x.name+' / '+x.address,x.address)));
      $('touchStart').disabled=!hosts.length;
      if(!hosts.length)write('touchNote','No private network found. Connect your PC to your home router and reopen this panel.');
      $('touchCommands').checked=false;
      return;
    }
    if(!session){
      write('touchMode',error?'Device offline':'Sharing paused');
      write('touchPeer','Pairing saved');
      write('touchHint','Resume to reconnect. Unpair removes access and requires a new code.');
      return;
    }
    write('touchMode',inviting?'Pairing code ready':session.controls?'Game controls allowed':'View only');
    const web=!!session.link;
    visible('touchDirect',web);visible('touchLocal',!web);
    write('touchScan',web?(inviting?'Scan the private QR code to open':'Return in the same browser to'):'Scan with your camera or open');
    const qrId=web?session.link.id+inviting:session.url;
    if(qrId!==$('touchQr').dataset.id||!$('touchQr').firstChild){
      $('touchQr').dataset.id=qrId;
      write('touchUrl',session.url);write('touchPrint',session.fingerprint?.match(/../g).join(':')||'');
      const qr=qrcode(0,'M');qr.addData(session.url+(web&&inviting?'#v1.'+session.link.seed:''));qr.make();
      $('touchQr').innerHTML=qr.createSvgTag(5,20);
    }
    write('touchPeer',session.device?'Connected · '+session.device:inviting?'Waiting for one device':'Waiting for your device');
    write('touchHint',remembered&&!web?'To switch to Starlemetry.com, choose Unpair and scan a new QR code. Your button layouts stay saved.':
      remembered?'Pause to stop sharing and keep the pairing. Unpair to remove access.':
      session.remember?'':'One session only. Sharing ends after two minutes away or after 12 hours.');
    if(touch.open)watch=setInterval(()=>refresh('GET'),3000);
  }
  let pending=false;
  allow.onchange=async()=>{
    if(pending||!revision){allow.checked=!allow.checked;return;}
    pending=true;allow.disabled=true;
    const requested=allow.checked;
    try{
      status(await pc('touch/controls','POST',{controls:requested,revision}));
    }catch{
      allow.checked=!requested;
      try{status(await pc('touch'))}catch{}
      write('touchNote','Could not confirm the change. Check the current device and try again.');
    }finally{pending=false;allow.disabled=false;}
  };
  async function refresh(method,path='touch'){
    if(pending)return;
    pending=true;allow.disabled=true;
    $('touchStart').disabled=true;
    try{
      if(!key){write('touchNote','Run Starlemetry.exe to pair a device.');return}
      const reply=await pc(path,method,method==='POST'&&path==='touch'?{
        address:$('touchAddress').value,controls:$('touchCommands').checked,remember:$('touchRemember').checked,web:transport.value==='web'
      }:null);
      status(reply||await pc('touch'));
    }catch{
      write('touchNote','Cannot reach the device service. Check your network and reopen this panel.');
      $('touchStart').disabled=!$('touchAddress').value;
    }finally{pending=false;allow.disabled=false}
  }
  $('openTouch').onclick=()=>{if(body.classList.contains('streamer'))return;touch.showModal();refresh('GET')};
  $('preferences').addEventListener('toggle',()=>{
    if(key&&$('preferences').open&&!touch.open)refresh('GET');
  });
  $('touchRemember').onchange=()=>write('touchDuration',$('touchRemember').checked?
    'Sharing resumes when Starlemetry starts on this network.':'Pair for this session only.');
  $('touchStart').onclick=()=>refresh('POST');
  $('touchStop').onclick=()=>refresh('DELETE');
  $('touchResume').onclick=()=>refresh('POST','touch/resume');
  $('touchUnpair').onclick=()=>refresh('DELETE','touch/pairing');
  touch.addEventListener('close',()=>{clearInterval(watch);write('touchCode','');$('touchQr').replaceChildren()});
}
