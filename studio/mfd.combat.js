// The SDK provides switch states and independent annunciators. Neither is a power budget.
const combatChannels=[['weapons','Weapons'],['shields','Shield generators'],['engines','Engines'],
  ['plant','Power plants'],['emitters','Shield emitters'],['cooling','Cooling'],['sensors','Sensors'],
  ['life','Life support'],['gravity','Gravity']];
function combatSwitch(sys,id){
  const value=sys?.power?.[id],alarm=sys?.alerts?.[id];
  return {state:value===true?'On':value===false?'Off':'—',
    fault:alarm>=5?'Major':alarm>=3?'Minor':alarm===2?'Offline':''};
}
function combatWarnings(sys){
  const live=flightWarnings.filter(item=>item.threat&&hasAlert(sys?.alerts?.[item.id]));
  const top=vehicleWarning(sys?.alerts,false);
  if(top?.threat)live.sort((a,b)=>Number(b.id===top.id)-Number(a.id===top.id));
  return live.map(item=>item.id==='proximity'?'Proximity':item.text);
}
function combatPct(n){return Number.isFinite(n)?Math.round(n*100)+'%':'—'}
function combatReady(w){return Number.isFinite(w?.ready)&&Number.isFinite(w.total)?w.ready+' / '+w.total:'—'}
function combatStrip(node,open){
  node.innerHTML='<span class="cpMiniTitle">Combat &amp; power <i>↗</i></span><span class="cpMiniStates"></span><span class="cpMiniRead"></span>';
  const slots=combatChannels.slice(0,3).map(([,name],i)=>{
    const b=document.createElement('b');
    b.innerHTML=['WPN','SHD','ENG'][i]+' <em></em>';
    b.title=name+' power';
    node.children[1].append(b);return b;
  });
  node.onclick=open;
  let last;
  return (sys,visible,includeShield=false)=>{
    if(node.hidden===visible)node.hidden=!visible;
    if(!visible)return;
    const switches=combatChannels.slice(0,3).map(([id])=>combatSwitch(sys,id));
    // Keep shields in view when radar altitude replaces the main shield reading.
    const summary=[
      includeShield&&Number.isFinite(sys.shield)?'Shields '+combatPct(sys.shield):'',
      sys.weapons?'Ready '+combatReady(sys.weapons):''
    ].filter(Boolean).join('  ·  ');
    const signature=JSON.stringify([switches,summary]);
    if(last===signature)return;
    last=signature;
    const labels=switches.map(({state,fault},i)=>{
      const b=slots[i];
      b.dataset.state=state;b.dataset.fault=fault;
      b.firstElementChild.textContent=state+(fault?' !':'');
      b.title=combatChannels[i][1]+' power '+state+(fault?' · '+fault:'');
      return b.title;
    });
    node.children[2].textContent=summary;
    node.setAttribute('aria-label','Combat and power. '+labels.join('. ')+'. '+summary+'. Open MFD.');
    node.title=labels.join(' · ')+' — Open Combat & power (C)';
  };
}

function setupCombat({request,drawHull,invoke}){
  const el=id=>document.getElementById('cp'+id);
  const tabs=el('Tabs').querySelectorAll('button');
  for(const tab of tabs)tab.onclick=()=>{
    document.getElementById('mfCombat').dataset.page=tab.dataset.panel;
    for(const b of tabs)b.setAttribute('aria-pressed',String(b===tab));
  };
  const set=(n,v)=>{const text=String(v??'—');if(n.textContent!==text)n.textContent=text};
  const make=(type,parent,text)=>{
    const node=document.createElement(type);
    if(text!=null)set(node,text);
    parent.append(node);return node;
  };
  const svg=(type,parent,attributes)=>{
    const node=document.createElementNS('http://www.w3.org/2000/svg',type);
    for(const [k,v] of Object.entries(attributes))node.setAttribute(k,v);
    parent.append(node);return node;
  };
  const level=v=>!Number.isFinite(v)?'empty':v<.2?'critical':v<.5?'low':'normal';
  const point=(a,r)=>[Math.sin(a*Math.PI/180)*r,-Math.cos(a*Math.PI/180)*r].map(v=>+v.toFixed(2));
  el('Ticks').setAttribute('d',Array.from({length:120},(_,i)=>
    'M'+point(i*3,i%5?139:136)+'L'+point(i*3,143)).join(''));
  let arcs=[],faceKind='',lastFaces='';
  function shields(x){
    const faces=x.faces||[],n=faces.length;
    const values=[1,2,4].includes(n)?faces:[x.shield];
    const labels=n===4?['Front','Back','Left','Right']:n===2?['Front','Back']:[n===1?'Bubble':'Overall'];
    const layout=labels.join('/');
    const signature=layout+values.map(combatPct).join('/');
    if(lastFaces===signature)return;
    lastFaces=signature;
    const group=el('Faces');
    if(faceKind!==layout){
      faceKind=layout;group.replaceChildren();
      arcs=labels.map((name,i)=>{
        const angle=[0,180,270,90][i],half=180/labels.length-3;
        const d='M'+point(angle-half,128)+'A128 128 0 '+(labels.length===1?1:0)+' 1 '+point(angle+half,128);
        svg('path',group,{d,stroke:'#163951','stroke-width':7});
        const arc=svg('path',group,{d,pathLength:100,'stroke-dasharray':'100 100','stroke-width':7});
        const [px,py]=point(angle,161);
        const caption=svg('g',group,{class:i<2?'cpAxial':i===2?'cpLeft':'cpRight'});
        const t=svg('text',caption,{x:px,y:py-5});
        set(t,name.toUpperCase());
        const value=svg('text',caption,{x:px,y:py+11,class:'cpValue'});
        return {arc,value};
      });
    }
    values.forEach((v,i)=>{
      const {arc,value}=arcs[i];
      arc.dataset.level=value.dataset.level=level(v);
      arc.style.strokeDashoffset=100-Math.round(Number.isFinite(v)?Math.min(1,Math.max(0,v))*100:0);
      set(value,combatPct(v));
    });
    el('Scope').setAttribute('aria-label',labels.map((label,i)=>label+' '+combatPct(values[i])).join(', '));
  }
  let hullKey,revision=0;
  async function hull(s){
    const key=s?.shipClass||s?.ship||'';
    if(hullKey===key)return;
    hullKey=key;
    const call=++revision;
    const image=el('Preview'),canvas=el('Plan'),generic=el('Generic');
    image.hidden=canvas.hidden=true;
    generic.style.display=key?'':'none';
    if(!key)return;
    const current=()=>call===revision;
    try{
      if(drawHull){
        if(!await drawHull(s,canvas,current)||!current())return;
        canvas.hidden=false;
      }else{
        const reply=await request('hull');
        if(!current()||reply.shipClass!==s.shipClass||!reply.image?.startsWith('data:image/webp;base64,'))return;
        image.src=reply.image;await image.decode();
        if(!current())return;
        image.hidden=false;
      }
      generic.style.display='none';
    }catch{/* The labeled schematic remains usable without an image. */}
  }
  const channels=combatChannels.map(([id,name])=>{
    const row=make('div',el('Bus'));
    row.dataset.channel=id;
    make('i',row);make('span',row,name);
    return {id,row,fault:make('small',row),state:make('b',row)};
  });
  const modes=['PIP mode','Single PIP','Fading PIPs','Gimbals'].map(label=>{
    const row=make('div',el('Modes'));make('span',row,label);return make('b',row);
  });
  const meters=['Shield','Hull'].map(id=>el(id));
  let lastWarnings,gunRows=[];
  function render(s,source){
    const x=s?.systems||{},w=x.weapons,aim=w?.aim;
    set(el('Source'),source);
    set(el('Ship'),s?.ship||s?.shipClass?.replaceAll('_',' ')||'No vehicle');
    hull(s);shields(x);
    const warnings=combatWarnings(x);
    const message=warnings.join('  ·  ');
    if(message!==lastWarnings){
      lastWarnings=message;set(el('Alerts'),message);
      el('Alerts').hidden=!message;
    }
    for(const {id,row,state,fault} of channels){
      const value=combatSwitch(x,id);
      if(row.dataset.state!==value.state)row.dataset.state=value.state;
      if(row.dataset.fault!==value.fault)row.dataset.fault=value.fault;
      set(state,value.state);set(fault,value.fault);
    }
    [x.shield,x.health].forEach((v,i)=>{
      const m=meters[i],text=combatPct(v);
      if(m.textContent===text)return;
      set(m,text);m.parentNode.dataset.level=level(v);
      m.nextElementSibling.firstChild.style.transform='scaleX('+(Number.isFinite(v)?Math.min(1,Math.max(0,v)):0)+')';
    });
    set(el('Decoys'),w?.decoys);set(el('Noise'),w?.noise);
    set(el('Ready'),w?combatReady(w)+' ready':'');
    set(el('Preset'),w?.preset||'');
    const guns=w?.mounts||[];
    if(gunRows.length!==guns.length){
      const group=el('Mounts');group.replaceChildren();
      gunRows=guns.map(()=>{
        const row=make('div',group);
        return {row,slot:make('small',row),name:make('span',row),status:make('b',row)};
      });
    }
    guns.forEach((gun,i)=>{
      const {row,slot,name,status}=gunRows[i];
      const label=gun.powered===false?'Off':gun.ready===true?'Ready':gun.ready===false?'Standby':'—';
      if(row.dataset.state!==label)row.dataset.state=label;
      if(row.dataset.active!==String(!!gun.selected)){
        row.dataset.active=!!gun.selected;
        row.title=gun.selected?'In active preset':'Outside active preset';
      }
      set(slot,String(i+1).padStart(2,'0'));
      const title=gun.name||'Weapon';
      if(name.textContent!==title){set(name,title);name.title=title}
      set(status,label);
    });
    if(el('Aim').hidden===!!aim)el('Aim').hidden=!aim;
    const choice=(v,yes='On',no='Off')=>v==null?'—':v?yes:no;
    [choice(aim?.lag,'Lag','Lead'),choice(aim?.single),choice(aim?.fading),choice(aim?.locked,'Locked','Unlocked')]
      .forEach((value,i)=>set(modes[i],value));
  }
  let catalog,keys=[];
  function actions(rows,enabled){
    const area=el('Actions');
    if(rows!==catalog){
      catalog=rows;area.replaceChildren();
      const options=rows.filter(a=>/\bpower\b/i.test(actionWords(a.name+' '+(a.category||''))));
      keys=options.map(a=>{
        const b=make('button',area);
        b.title=a.name+' · Confirmation required';b.dataset.action=a.name;
        svg('svg',b,{'aria-hidden':'true'});
        mfdIcons.bind(b,a);
        make('span',b,a.title);
        b.onclick=e=>{if(e.isTrusted&&e.detail<=1)invoke(a,b)};
        return b;
      });
      const controlTab=el('Tabs').querySelector('[data-panel=controls]');
      el('Commands').hidden=controlTab.hidden=!keys.length;
      if(!keys.length&&controlTab.getAttribute('aria-pressed')==='true')tabs[0].click();
    }
    for(const b of keys)b.disabled=!enabled;
  }
  return {render,actions};
}
