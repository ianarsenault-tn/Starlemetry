import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import vm from 'node:vm';
const read=name=>readFileSync(new URL('../studio/'+name+'.js',import.meta.url),'utf8');
const saved=JSON.stringify({seed:'A'.repeat(64),credential:'B'.repeat(64)});
const tick=()=>new Promise(resolve=>setImmediate(resolve));

function phone(){
  let stored=saved,connection,transport;
  const nodes={},requests=[],timers=new Map(),visibility=[],seen=[];
  const context={
    document:{getElementById:id=>nodes[id]??={},querySelectorAll:()=>[],hidden:false,addEventListener(type,fn){if(type==="visibilitychange")visibility.push(fn)}},
    location:{hash:''},history:{replaceState(){}},window:{isSecureContext:true,addEventListener(){}},
    crypto:{subtle:{}},RTCPeerConnection:class{},confirm:()=>true,
    localStorage:{getItem:()=>stored,setItem:(_,v)=>stored=v,removeItem:()=>stored=null},
    setTimeout:(fn,ms)=>{timers.set(fn,ms);return fn},clearTimeout:id=>timers.delete(id),
    directMfd:opts=>{connection=opts;return ()=>{}},
    setupMfd:opts=>{transport=opts.transport;return {open(){},observe(value){seen.push(value.seq)}}}
  };
  vm.runInNewContext(read('mfd.poll')+read('direct-phone'),context);
  const channel={readyState:'open',bufferedAmount:0,send:data=>requests.push(JSON.parse(data))};
  connection.ready(channel);
  return {nodes,timers,requests,seen,
    hide(hidden){context.document.hidden=hidden;visibility.forEach(fn=>fn())},
    stored:()=>stored,replace:v=>stored=v,transport:()=>transport,
    reply:async(status,value=null)=>{
      channel.onmessage({data:JSON.stringify([requests.at(-1).id,JSON.stringify({status,value}),true])});
      await tick();
    }};
}
{
  const screen=phone();
  await screen.reply(200,{remember:true,token:'test'});
  screen.hide(true);screen.hide(false);
  assert.deepEqual(screen.requests.map(v=>v.op),['resume','vehicle']);
  await screen.reply(200,{seq:1});
  assert.deepEqual(screen.seen,[]);
  assert.deepEqual(screen.requests.map(v=>v.op),['resume','vehicle','vehicle']);
  await screen.reply(200,{seq:2});
  assert.deepEqual(screen.seen,[2]);
  assert.deepEqual([...screen.timers.values()],[180]);
  screen.hide(true);
  assert.deepEqual([...screen.timers.values()],[5000]);
  screen.hide(false);
  assert.equal(screen.requests.length,4);
  await screen.reply(200,{seq:3});
  assert.deepEqual(screen.seen,[2,3]);
  assert.deepEqual([...screen.timers.values()],[180]);
  console.log('PASS resume drops stale reads, refreshes immediately and keeps one polling loop');
}
for(const code of [403,404,409,429,503]){
  const p=phone();
  assert.equal(p.requests[0].op,'resume');
  await p.reply(code);
  assert.equal(p.stored(),saved);
  assert.equal(p.nodes.mfRecovery.hidden,false);
  assert.deepEqual([...p.timers.values()],[1500]);
  p.nodes.mfForget.onclick();
  assert.equal(p.stored(),null);assert.equal(p.timers.size,0);
}
for(const other of [false,true]){
  const p=phone();
  if(other)p.replace('{"seed":"new"}');
  await p.reply(410);
  assert.equal(p.nodes.mfPairTitle.textContent,'Pair again');
  assert.equal(p.stored(),other?'{"seed":"new"}':null);
  assert.equal(p.timers.size,0);
}
const p=phone();
await p.reply(200,{remember:true,token:'test'});
const failed=assert.rejects(p.transport()('actions/trigger',{}),error=>error.status===429);
await p.reply(429);await failed;
assert.equal(p.requests.filter(x=>x.op==='actions/trigger').length,1);

// Exercise the production transfer queue separately from WebGL and the network.
const source=read('touch-map');
const fileIds=new Map(Array.from({length:12},(_,i)=>['file'+i,i]));
const buffer=gzipSync('sample').toString('base64');
let attempts=0,respond=()=>({data:buffer});
const api=new Function('request','fileIds','window','chain',
  source.slice(source.indexOf('const cache='),source.indexOf('const map=setupNavigation'))+
  '\nreturn {binary,cache,clearCache,bytes:()=>cacheBytes};')(
    async(path,{id})=>{assert.equal(path,'map/model');attempts++;return respond(id)},
    fileIds,{addEventListener(){}},Promise.resolve());
const controller=new AbortController();
const busy=()=>{throw Object.assign(Error(),{status:429})};
const load=(id,signal=controller.signal)=>api.binary('file'+id,signal);
respond=()=>attempts===1?busy():{data:buffer};
assert.equal(new TextDecoder().decode(await load(0)),'sample');
await load(0);assert.equal(attempts,2);
respond=busy;
await assert.rejects(load(1),e=>e.status===429);assert.equal(attempts,4);
respond=()=>{throw Object.assign(Error(),{status:403})};
await assert.rejects(load(1),e=>e.status===403);assert.equal(attempts,5);
respond=busy;
const abort=new AbortController(),pending=load(1,abort.signal);
await tick();abort.abort();
await assert.rejects(pending,e=>e.name==='AbortError');assert.equal(attempts,6);
respond=()=>({data:buffer});
for(let i=1;i<10;i++)await load(i);
await load(0);await load(10);
assert.equal(api.cache.size,10);assert.ok(api.cache.has(0)&&!api.cache.has(1));
api.clearCache();assert.equal(api.bytes(),0);
const large=gzipSync(Buffer.alloc(2200000),{level:0}).toString('base64');
respond=()=>({data:large});
for(let i=0;i<4;i++)await load(i);
assert.equal(api.cache.size,3);assert.ok(api.bytes()<=8*1024*1024);
console.log('PASS resume backoff, forget, explicit revocation, cross-tab identity, single command, map retry, abort and cache bounds');
