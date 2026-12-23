// Shared by the PC tab and the HTTPS MFD. Only the two sealed WebRTC
// descriptions ever go through the introduction service.
function directMfd({seed,address,ready,ended,stage}){
  const pc=!!address,role=pc?'pc':'phone',utf8=new TextEncoder();
  const bytes=crypto.getRandomValues.bind(crypto);
  const hex=buffer=>Array.from(new Uint8Array(buffer),n=>n.toString(16).padStart(2,'0')).join('');
  let socket,rtc,channel,timer,closed=false,connected=false,started=false,received=false;
  function finish(reason){
    if(closed)return;
    closed=true;
    clearTimeout(timer);
    socket?.close();channel?.close();rtc?.close();
    ended(reason);
  }
  const timeout=ms=>{clearTimeout(timer);timer=setTimeout(()=>finish('timeout'),ms)};
  function attach(data){
    if(closed||channel||data.label!=='starlemetry-v1'){data.close();return}
    channel=data;
    data.onclose=data.onerror=()=>finish('lost');
    data.onopen=()=>{
      if(closed)return;
      clearTimeout(timer);connected=true;socket.close();
      ready(data);
    };
  }
  // Offer just the chosen LAN address and UDP host ports. Browsers can mask
  // addresses as mDNS names. Never publish other adapters, public or relay IPs.
  function offerForWifi(sdp){
    const result=[],ports=new Set();
    for(const line of sdp.split('\r\n')){
      if(!line.startsWith('a=candidate:')){
        result.push(line.startsWith('c=')?'c=IN IP4 0.0.0.0':line);
        continue;
      }
      const fields=line.split(' ');
      if(fields[2].toLowerCase()!=='udp'||fields[7]!=='host'||ports.has(fields[5]))continue;
      if(fields[4]!==address&&!fields[4].endsWith('.local'))continue;
      ports.add(fields[5]);
      if(address!=='127.0.0.1')fields[4]=address;
      result.push(fields.slice(0,8).join(' '));
    }
    if(!ports.size)throw Error('No Wi-Fi candidate');
    return result.join('\r\n');
  }
  async function begin(){
    if(!/^[A-F0-9]{64}$/.test(seed))throw Error();
    const raw=Uint8Array.from(seed.match(/../g),v=>parseInt(v,16));
    const key=await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt','decrypt']);
    const room=hex(await crypto.subtle.digest('SHA-256',raw));
    const params=(iv,type)=>({name:'AES-GCM',iv,additionalData:utf8.encode('starlemetry/v1/'+type)});
    let challenge;
    async function send(type,sdp){
      const iv=bytes(new Uint8Array(12));
      const sealed=await crypto.subtle.encrypt(params(iv,type),key,utf8.encode(JSON.stringify({challenge,sdp})));
      const packet=new Uint8Array(12+sealed.byteLength);
      packet.set(iv);packet.set(new Uint8Array(sealed),12);
      if(!closed)socket.send(packet);
    }
    function peer(){
      stage('linking');started=true;timeout(18000);
      rtc=new RTCPeerConnection({iceServers:[]});
      rtc.onconnectionstatechange=()=>{
        if(['failed','closed'].includes(rtc.connectionState))finish('lost');
      };
      rtc.oniceconnectionstatechange=()=>{
        if(rtc.iceConnectionState==='failed')finish('lost');
      };
    }
    async function handle(data){
      if(pc&&data==='offer'&&!started){
        peer();
        challenge=hex(bytes(new Uint8Array(16)));
        attach(rtc.createDataChannel('starlemetry-v1'));
        const gathered=new Promise(resolve=>{
          rtc.onicecandidate=e=>{if(!e.candidate)resolve()};
          setTimeout(resolve,2200);
        });
        await rtc.setLocalDescription(await rtc.createOffer());
        await gathered;
        if(!closed)await send('offer',offerForWifi(rtc.localDescription.sdp));
        return;
      }
      if(received||!(data instanceof ArrayBuffer)||data.byteLength>16384)throw Error();
      received=true;
      const type=pc?'answer':'offer';
      const plain=await crypto.subtle.decrypt(params(data.slice(0,12),type),key,data.slice(12));
      const message=JSON.parse(new TextDecoder().decode(plain));
      if(closed)return;
      if(pc){
        if(!started||message.challenge!==challenge)throw Error();
        // Only the phone initiates connectivity checks to the chosen interface.
        // Never ask the PC to contact addresses supplied by a phone.
        if(/^a=(candidate:|remote-candidates:|end-of-candidates)/mi.test(message.sdp))throw Error();
        await rtc.setRemoteDescription({type,sdp:message.sdp});
      }else{
        challenge=message.challenge;
        peer();
        rtc.ondatachannel=e=>attach(e.channel);
        await rtc.setRemoteDescription({type,sdp:message.sdp});
        const answer=await rtc.createAnswer();
        await rtc.setLocalDescription(answer);
        await send('answer',answer.sdp.replace(/^a=(?:candidate:.*|end-of-candidates)\r?\n/gm,''));
      }
    }
    if(closed)return;
    timeout(12000);
    socket=new WebSocket('wss://mfd.starlemetry.com/signal/v1/'+role+'/'+room);
    socket.binaryType='arraybuffer';
    socket.onopen=()=>{
      clearTimeout(timer);
      stage('waiting');
      if(!pc)timeout(24000);
    };
    socket.onmessage=e=>handle(e.data).catch(()=>finish('link'));
    socket.onerror=()=>{if(!connected)finish('service')};
    socket.onclose=()=>{if(!connected&&!received)finish('service')};
  }
  begin().catch(()=>finish('unsupported'));
  return ()=>finish('stopped');
}
