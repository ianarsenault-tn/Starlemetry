(()=>{
  const $=id=>document.getElementById('mf'+id);
  const title=$('PairTitle'),note=$('PairNote'),invite=$('Invite'),code=$('Code'),join=$('Join');
  const storage='starlemetry.device.v1',valid=v=>typeof v==='string'&&/^[A-F0-9]{64}$/.test(v);
  const scan=location.hash.slice(1);
  history.replaceState(null,'','/');
  // Camera and browser may reuse this tab for a fresh invitation. A fragment
  // change alone does not reload the page or retire its existing connection.
  window.addEventListener('hashchange',()=>{
    if(location.hash.startsWith('#v1.'))location.reload();
  });
  let device;
  try{
    const saved=JSON.parse(localStorage.getItem(storage));
    if(valid(saved?.seed)&&valid(saved?.credential))device=saved;
  }catch{}
  if(scan){
    if(!scan.startsWith('v1.')||!valid(scan.slice(3))){
      title.textContent='Incomplete invitation';note.textContent='Scan the QR code again on your PC.';return;
    }
    device={seed:scan.slice(3)};
  }
  if(!device){
    title.textContent='Connect your display';
    note.textContent='Open Flight settings in Starlemetry on your PC. Choose Pair device, start pairing and scan the QR code with your camera.';
    return;
  }
  if(typeof RTCPeerConnection!=='function'||!window.isSecureContext||!crypto.subtle){
    title.textContent='Direct connection unavailable';
    note.textContent='Open the QR code in an up-to-date Safari or Chrome browser with WebRTC enabled.';
    return;
  }
  const polling=mobilePolling();
  let display,channel,session,stop,again,turn=0,failures=0,serial=0,finished=false;
  const calls=new Map();
  const recovery=$('Recovery');
  function forgetSaved(){
    // Another tab may already have paired with a new PC.
    try{
      const saved=JSON.parse(localStorage.getItem(storage));
      if(saved?.seed===device.seed&&saved.credential===device.credential)localStorage.removeItem(storage);
      return true;
    }catch{return false}
  }
  function ended(head,body){
    finished=true;drop();progress(head,body);
    document.querySelectorAll('dialog[open]').forEach(dialog=>dialog.close());
    $('Pairing').hidden=false;invite.hidden=true;recovery.hidden=true;
  }
  $('Forget').onclick=()=>{
    if(!confirm('Forget this PC in this browser? To reconnect, unpair on the PC and scan a new code.'))return;
    if(!forgetSaved()){note.textContent='Could not clear this browser’s saved pairing. Check site storage.';return}
    ended('PC forgotten','To reconnect, unpair on the PC and scan a new QR code.');
  };
  $('Retry').onclick=()=>{failures=0;recovery.hidden=true;connect()};
  function progress(head,body){
    title.textContent=head;note.textContent=body;
    display?.observe({status:'lost',issue:body});
  }
  function request(op,body,ticket,credential){
    if(channel?.readyState!=='open'||channel.bufferedAmount>65536)return Promise.reject(Error());
    const id=++serial;
    return new Promise((resolve,reject)=>{
      const message=JSON.stringify({id,op,body,ticket,device:credential});
      if(op==='workspace/save'&&new TextEncoder().encode(message).length>49152){
        reject(Object.assign(Error('Layout too large'),{status:413}));return;
      }
      const timer=setTimeout(()=>{calls.delete(id);reject(Error())},op==='actions/trigger'?16000:6000);
      calls.set(id,{resolve,reject,timer,text:''});
      channel.send(message);
    });
  }
  async function transport(op,body,token){
    const result=await request(op==='mfd'&&body?'save':op,body,token);
    if(result.status<200||result.status>=300)throw Object.assign(Error('Request failed'),{status:result.status});
    return result.value;
  }
  function drop(){
    turn++;clearTimeout(again);polling.stop();
    stop?.();stop=null;channel=null;session=null;
    for(const call of calls.values()){clearTimeout(call.timer);call.reject(Error())}
    calls.clear();
  }
  function offline(){
    drop();
    invite.hidden=true;
    recovery.hidden=!device.credential;
    progress('Waiting for your PC','Open Starlemetry on the PC. Keep both devices on the same Wi-Fi and allow local network access.');
    if(!document.hidden)again=setTimeout(connect,Math.min(20000,1500*2**Math.min(4,failures++)));
  }
  async function poll(epoch,current){
    if(epoch!==turn)return null;
    try{
      const result=await request(display.wantsNavigation?'navigation':'vehicle',null,session.token);
      if(epoch!==turn)return null;
      if(result.status!==200){offline();return null}
      if(current())display.observe(result.value);
      return 180;
    }catch{if(epoch===turn)offline();return null}
  }
  async function login(){
    const epoch=turn,resuming=!!device.credential;
    join.disabled=true;
    try{
      const result=await (resuming?request('resume',null,null,device.credential):request('pair',{code:code.value}));
      if(epoch!==turn)return;
      if(result.status!==200){
        if(resuming){
          // Only the current host can explicitly retire this pairing. A paused
          // host or an older launcher can give a temporary 403 instead.
          if(result.status===410){
            forgetSaved();
            ended('Pair again','This PC no longer recognizes the pairing. Open Pair device on the PC and scan a new QR code.');
          }else offline();
        }else{
          note.textContent='Check the eight digits on your PC. If your code expired, start pairing again.';
          code.focus();code.select();
        }
        return;
      }
      const {seed,credential,...options}=result.value;
      session=options;
      if(session.remember&&valid(seed)&&valid(credential)){
        device={seed,credential};
        try{localStorage.setItem(storage,JSON.stringify(device))}
        catch{alert('Safari could not save this pairing. Keep this tab open. If you close it, unpair on the PC and scan again.')}
      }
      failures=0;code.value='';recovery.hidden=true;$('Pairing').hidden=true;
      if(display)await display.reconnect(session);
      else{display=setupMfd({...session,remote:true,transport});display.open()}
      if(epoch===turn)polling.start(current=>poll(epoch,current));
    }catch{if(epoch===turn)offline()}
    finally{join.disabled=false}
  }
  function ready(data){
    channel=data;
    channel.onmessage=e=>{
      try{
        const [id,part,done]=JSON.parse(e.data),call=calls.get(id);
        if(!call)return;
        if(typeof part!=='string'||call.text.length+part.length>4194304)throw Error();
        call.text+=part;
        if(done){
          const result=JSON.parse(call.text);
          clearTimeout(call.timer);calls.delete(id);call.resolve(result);
        }
      }catch{data.close()}
    };
    if(device.credential)login();
    else{
      title.textContent='Pair this display';
      note.textContent='';invite.hidden=false;
    }
  }
  function connect(){
    if(finished)return;
    drop();
    const epoch=turn;
    progress('Finding your PC','Keep the dashboard open on your PC.');
    stop=directMfd({seed:device.seed,ready:data=>{
      if(epoch===turn)ready(data);else data.close();
    },stage:status=>{
      if(epoch!==turn)return;
      if(status!=='linking'&&device.credential)recovery.hidden=false;
      if(status==='linking')progress('Connecting locally','Allow local network access if prompted.');
      else progress('Waiting for your PC','Check that your PC is sharing and both devices are on the same Wi-Fi.');
    },ended:reason=>{
      if(epoch!==turn)return;
      if(reason==='unsupported'){
        progress('Browser update needed','Use a current browser with WebRTC enabled.');return;
      }
      if(session&&!session.remember){
        ended('Session ended','Start pairing on your PC and scan a new QR code.');return;
      }
      offline();
    }});
  }
  join.onclick=()=>{
    if(!/^\d{8}$/.test(code.value)){note.textContent='Enter all eight digits.';return}
    login();
  };
  code.onkeydown=e=>{if(e.key==='Enter'&&!join.disabled)join.click()};
  window.addEventListener('pagehide',drop);
  window.addEventListener('pageshow',e=>{if(e.persisted)connect()});
  document.addEventListener('visibilitychange',()=>{if(!document.hidden&&!channel)connect()});
  window.addEventListener('online',()=>{if(!channel)connect()});
  connect();
})();
