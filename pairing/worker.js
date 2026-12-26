import { DurableObject } from 'cloudflare:workers';

// One introduction per pair. No telemetry endpoints, room history or stored messages.
export class Introduction extends DurableObject {
  fetch(req) {
    const role=new URL(req.url).pathname.split('/')[3];
    const other=role==='pc'?'phone':'pc';
    if(this.ctx.getWebSockets(role).some(s=>s.readyState===1))return new Response(null,{status:409});
    const [client,socket]=Object.values(new WebSocketPair());
    this.ctx.acceptWebSocket(socket,[role]);
    socket.serializeAttachment({role,sent:false});
    const peer=this.ctx.getWebSockets(other).find(s=>s.readyState===1);
    if(peer)(role==='pc'?socket:peer).send('offer');
    return new Response(null,{status:101,webSocket:client});
  }
  webSocketMessage(socket,data){
    const {role,sent}=socket.deserializeAttachment();
    const other=this.ctx.getWebSockets(role==='pc'?'phone':'pc').find(s=>s.readyState===1);
    if(sent||!(data instanceof ArrayBuffer)||data.byteLength<64||data.byteLength>16384||
       !other||other.deserializeAttachment().sent!==(role==='phone')){
      socket.close(1008,'Invalid introduction');
      return;
    }
    socket.serializeAttachment({role,sent:true});
    other.send(data);
  }
  webSocketClose(socket){
    socket.close(1000);
    const role=socket.deserializeAttachment().role;
    for(const peer of this.ctx.getWebSockets(role==='pc'?'phone':'pc')){
      if(peer.readyState===1)peer.close(1000);
    }
  }
  webSocketError(socket){this.webSocketClose(socket)}
}

export default {
  async fetch(req,env){
    const url=new URL(req.url);
    if(env.EMULATOR!=='1'&&url.protocol==='http:'){
      url.protocol='https:';
      return Response.redirect(url.href,308);
    }
    const match=/^\/signal\/v1\/(pc|phone)\/([a-f0-9]{64})$/.exec(url.pathname);
    if(match){
      const [,role,room]=match,origin=req.headers.get('Origin')||'';
      if(req.method!=='GET'||req.headers.get('Upgrade')?.toLowerCase()!=='websocket'||
         (role==='pc'?!/^http:\/\/127\.0\.0\.1:\d{1,5}$/.test(origin):origin!==url.origin))
        return new Response(null,{status:403});
      if(!(await env.ATTEMPTS.limit({key:req.headers.get('CF-Connecting-IP')||'local'})).success)
        return new Response(null,{status:429});
      return env.ROOMS.getByName(room).fetch(req);
    }
    const versioned=/^\/(?:atlas-[a-f0-9]{64}\.js|thumbs-[a-f0-9]{64}\.json)$/.test(url.pathname);
    if(!['GET','HEAD'].includes(req.method)||(!versioned&&!['/','/app.js','/atlas.js','/mark.svg'].includes(url.pathname)))
      return new Response(null,{status:404});
    const result=await env.ASSETS.fetch(new URL(url.pathname==='/'?'/index.html':url.pathname,url.origin));
    const headers=new Headers(result.headers);
    headers.set('Cache-Control',versioned&&result.status===200?'public, max-age=31536000, immutable':'no-store');
    if(result.status===200&&(url.pathname.endsWith('.js')||url.pathname.endsWith('.json'))){
      // Workers encodes the response stream. Honor the browser's original
      // preferences even when the edge rewrites Accept-Encoding.
      headers.append('Vary','Accept-Encoding');
      const accepted=req.cf?.clientAcceptEncoding??req.headers.get('Accept-Encoding')??'';
      if(!headers.has('Content-Encoding')&&accepted.split(',').some(token=>
          /^\s*gzip\s*(?:;\s*q=(?:1(?:\.0*)?|0?\.\d*[1-9]\d*))?\s*$/i.test(token))){
        headers.set('Content-Encoding','gzip');
        headers.delete('Content-Length');headers.delete('ETag');
      }
    }
    headers.set('Referrer-Policy','no-referrer');
    headers.set('X-Content-Type-Options','nosniff');
    headers.set('Strict-Transport-Security','max-age=31536000');
    headers.set('Permissions-Policy','camera=(), microphone=(), geolocation=()');
    headers.set('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self' wss://mfd.starlemetry.com; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
    return new Response(req.method==='HEAD'?null:result.body,{status:result.status,headers});
  }
};
