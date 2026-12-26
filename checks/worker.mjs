// Unit checks for the production handler. The two-browser suite covers real
// Workers WebSockets, binary messages and compression in the local runtime.
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';

const read=file=>readFileSync(new URL('../pairing/'+file,import.meta.url));
const source=read('worker.js').toString().replace("import { DurableObject } from 'cloudflare:workers';",'class DurableObject {}');
const {default:worker,Introduction}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const digest=b=>createHash('sha256').update(b).digest('hex');
const origin='https://mfd.starlemetry.com';
const room='a'.repeat(64);
let allow=true,visits=0;
const env={
  ATTEMPTS:{limit:async()=>({success:allow})},
  ROOMS:{getByName(id){assert.equal(id,room);visits++;return {fetch:()=>new Response('room')}}},
  ASSETS:{async fetch(url){
    const path=new URL('../pairing/public'+url.pathname,import.meta.url);
    return existsSync(path)?new Response(readFileSync(path)):new Response(null,{status:404});
  }}
};
function fetchLocal(path,headers={},method='GET'){
  return worker.fetch(new Request(origin+path,{headers,method}),env);
}
const atlas=read('public/atlas.js'),path='/atlas-'+digest(atlas)+'.js';
assert.ok(read('public/app.js').includes(path));
assert.deepEqual(read('public'+path),atlas);
const thumbs=JSON.parse(readFileSync(new URL('../studio/thumbs.json',import.meta.url)));
const [,directory,hash]=atlas.toString().match(/const thumbnailUrl="(\/thumbs-([a-f0-9]{64})\.json)"/);
assert.equal(digest(read('public'+directory)),hash);
assert.deepEqual(JSON.parse(read('public'+directory)),thumbs);
assert.ok(!atlas.toString().includes('data:image/webp;base64,UklG'));
for(const url of ['/','/app.js','/mark.svg','/atlas.js',path,directory]){
  const res=await fetchLocal(url);
  assert.equal(res.status,200);
  assert.equal(res.headers.get('Cache-Control'),[path,directory].includes(url)?'public, max-age=31536000, immutable':'no-store');
  assert.ok(res.headers.get('content-security-policy').includes("frame-ancestors 'none'"));
  assert.equal((await fetchLocal(url,{},'HEAD')).body,null);
  assert.equal((await fetchLocal(url,{},'POST')).status,404);
}
for(const [accept,expected] of [['br, gzip, deflate','gzip'],['gzip;q=0, br',null],['gzip;q=0.5','gzip'],['identity',null]]){
  const headers=(await fetchLocal(path,{'Accept-Encoding':accept})).headers;
  assert.equal(headers.get('content-encoding'),expected);
  assert.match(headers.get('vary'),/Accept-Encoding/);
}
const miss=await fetchLocal('/atlas-'+room+'.js');
assert.equal(miss.status,404);
assert.equal(miss.headers.get('cache-control'),'no-store');
for(const url of ['/api/navigation','/atlas-new.js','/index.html','/signal/v1/other/'+room])
  assert.equal((await fetchLocal(url)).status,404);
assert.equal((await worker.fetch(new Request('http://mfd.starlemetry.com/'),env)).status,308);
const ws=(role,Origin)=>fetchLocal('/signal/v1/'+role+'/'+room,{Origin,Upgrade:'websocket'});
const pc='http://127.0.0.1:50200';
assert.equal((await ws('phone',pc)).status,403);
assert.equal((await ws('pc',origin)).status,403);
assert.equal((await fetchLocal('/signal/v1/phone/'+room)).status,403);
allow=false;assert.equal((await ws('phone',origin)).status,429);
assert.equal(visits,0);
allow=true;
for(const [role,from] of [['phone',origin],['pc',pc]])assert.equal(await (await ws(role,from)).text(),'room');
assert.equal(visits,2);

function socket(role){
  return {attachment:{role,sent:false},readyState:1,messages:[],
    serializeAttachment(value){this.attachment=value},deserializeAttachment(){return this.attachment},
    send(data){this.messages.push(data)},close(code){this.code=code;this.readyState=3}};
}
const intro=new Introduction(),peers={pc:socket('pc'),phone:socket('phone')};
intro.ctx={getWebSockets:role=>[peers[role]]};
assert.equal(intro.fetch(new Request(origin+'/signal/v1/pc/'+room)).status,409);
const payload=new ArrayBuffer(128);
for(const bad of ['string',new ArrayBuffer(63),new ArrayBuffer(16385)]){
  const other=socket('pc');intro.webSocketMessage(other,bad);assert.equal(other.code,1008);
}
const early=socket('phone');intro.webSocketMessage(early,payload);assert.equal(early.code,1008);
intro.webSocketMessage(peers.pc,payload);
intro.webSocketMessage(peers.phone,payload);
intro.webSocketMessage(peers.pc,payload);
assert.equal(peers.pc.code,1008);
for(const peer of Object.values(peers))assert.deepEqual(peer.messages,[payload]);
intro.webSocketClose(peers.pc);
assert.equal(peers.phone.code,1000);
console.log('PASS Worker assets, versioned cache, encodings, origin checks, throttling, room lifecycle and binary exchange');
