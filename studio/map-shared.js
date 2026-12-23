const bounded=(x,a,b)=>Math.max(a,Math.min(b,x));
const valid=Number.isFinite;
function write(id,text){
  const node=$(id),value=String(text??'—');
  if(node.textContent!==value)node.textContent=value;
}
function writeAttr(node,key,value){
  const text=String(value);
  if(node.getAttribute(key)!==text)node.setAttribute(key,text);
}
const visible=(id,on)=>{if($(id).hidden===!!on)$(id).hidden=!on;};
const percent=v=>valid(v)?Math.round(bounded(v,0,1)*100)+'%':'—';
const numberFormats=[];
function num(v,digits=0){
  if(!valid(v))return '—';
  const format=numberFormats[digits]??=new Intl.NumberFormat('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
  return format.format(Number(v.toFixed(digits)));
}
const measure=(v,unit,d=0)=>valid(v)?num(v,d)+' '+unit:'—';
function eta(v){
  if(!valid(v))return '—';
  const t=Math.ceil(v),mins=Math.floor(t/60),pad=n=>String(n).padStart(2,'0');
  return (mins>=60?Math.floor(mins/60)+':':'')+pad(mins%60)+':'+pad(t%60);
}
const sceneProfiles={
  'Port Tressler':{yaw:1.08,pitch:.60,tilt:-.9,scale:1.47,sun:.84},
  Wala:{scale:1.09,sun:.19,terrain:1},
  microTech:{terrain:2},ArcCorp:{terrain:3},Crusader:{terrain:4},Hurston:{terrain:5}
};
function sceneProfile(e){return sceneProfiles[e?.name]||{};}
function prepareMapCatalog(catalog){
  catalog.forEach((e,i)=>{
    e.number=i;
    e.art=e.view||worlds[i]||{};
    e.haze=e.art.haze||(e.color||(e.system==='Pyro'?'eb7749':e.system==='Nyx'?'50a5ab':'69a3cf')).match(/../g).map(x=>parseInt(x,16)/255);
    e.search=[e.name,...e.alias,e.system,e.kind,e.parent,e.status].map(normalize);
  });
}
