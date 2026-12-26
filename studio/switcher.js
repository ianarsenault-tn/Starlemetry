// Native dialogs have their own top layer. Mount the same set of shortcuts
// in each header so keyboard focus and touch targets stay in the active layer.
function instrumentBars(remote=false){
  const bars=[],preference='starlemetry.nav.compact';
  let compact=false;
  try{compact=localStorage.getItem(preference)==='yes'}catch{}
  const screens={
    flight:['Flight','Flight instruments','M12 2 3 21l9-5 9 5zM12 16V8'],
    vehicle:['MFD','Vehicle MFD','M3 4h18v13H3zM7 21h10M12 17v4M6 11h3l2-4 3 7 2-3h2'],
    combat:['Combat','Combat & power','m12 2 9 4v6q0 5-9 10-9-5-9-10V6zM7 12h3l2-4 2 8 1-4h2'],
    map:['Star map','Star map','M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 2v5M3.5 4.5h5M17 19h4m-2-2v4M21 5C17-1-3 15 3 19S25 11 21 5Z'],
    deck:['Deck','Action deck','M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM17.5 14v7M14 17.5h7']
  };
  function fold(){
    for(const bar of bars){
      bar.classList.toggle('folded',compact);
      const b=bar.lastElementChild;
      b.title=compact?'Expand navigation':'Collapse navigation';
      b.setAttribute('aria-label',b.title);
      b.setAttribute('aria-expanded',String(!compact));
    }
  }
  function mount(host,active,go,{map=true,reuse={}}={}){
    const nav=document.createElement('nav');
    nav.className='viewBar';
    nav.setAttribute('aria-label','Instrument views');
    const items={};
    for(const [key,[short,label,path]] of Object.entries(screens)){
      if(remote&&key==='deck'||!map&&key==='map')continue;
      const b=items[key]=reuse[key]||document.createElement('button');
      b.dataset.screen=key;
      b.title=b.title||label;
      b.setAttribute('aria-label',label);
      b.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+path+'"/></svg><span>'+short+'</span>';
      b.onclick=()=>{
        if(key==='map'&&document.body.classList.contains('streamer'))return;
        if(!b.hasAttribute('aria-current'))go(key);
      };
      nav.append(b);
    }
    const toggle=document.createElement('button');
    toggle.className='viewFold';
    toggle.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="m14 7-5 5 5 5M5 5v14"/></svg>';
    toggle.onclick=()=>{
      compact=!compact;fold();
      if(!remote)document.dispatchEvent(new Event('navchoice'));
      try{localStorage.setItem(preference,compact?'yes':'no')}catch{}
    };
    nav.append(toggle);
    host.prepend(nav);
    bars.push(nav);fold();
    function update(current,busy=false){
      for(const [key,b] of Object.entries(items)){
        if(key===current)b.setAttribute('aria-current','page');
        else b.removeAttribute('aria-current');
        b.disabled=busy;
      }
    }
    update(active);
    return {nav,update,items};
  }
  return {mount,get compact(){return compact},restore(value){compact=value;fold()}};
}

function setupInstrumentNavigation({mfd,map,deck}){
  const bars=mfd.bars;
  function go(key){
    if($('mfd').open){
      if(!mfd.leave())return;
      $('mfd').close();
    }
    if($('starMap').open)$('starMap').close();
    if($('actionDeck').open)$('actionDeck').close();
    if(key==='map')map.open();
    else if(key==='deck')deck.open();
    else if(key==='flight')$('flightSettings').focus({preventScroll:true});
    else mfd.open(key);
  }
  mfd.onNavigate=go;
  bars.mount($('openMap').parentElement,'flight',go,{reuse:{map:$('openMap'),deck:$('openActions')}});
  bars.mount(document.querySelector('.mapBar'),'map',go);
  bars.mount(document.querySelector('#actionDeck header'),'deck',go,{reuse:{vehicle:$('deckMfd')}});
  // Shortcuts work across instrument panels, never inside a text editor,
  // settings, a confirmation or a pending action.
  document.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||e.repeat||!e.target.closest||e.target.closest('input,select,textarea,[contenteditable]'))return;
    const dialog=e.target.closest('dialog');
    if(!dialog||!['starMap','mfd','actionDeck'].includes(dialog.id))return;
    const key=({m:'map',c:'combat',v:'vehicle',a:'deck'})[e.key.toLowerCase()];
    if(!key||dialog.id==='starMap'&&key==='map'||!$('actionGuard').hidden)return;
    const button=dialog.querySelector('.viewBar [data-screen="'+key+'"]');
    if(button&&!button.closest('[hidden]')){
      e.preventDefault();e.stopPropagation();button.click();
    }
  },true);
}
