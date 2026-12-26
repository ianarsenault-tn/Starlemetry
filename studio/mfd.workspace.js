// Shared layouts are plain data. Never accept or export a transport, a vehicle
// identifier, a grant, or an instruction to run an action.
function mfdLayoutFile(value){
  const require=ok=>{if(!ok)throw Error('Invalid control layout')};
  const record=(obj,keys)=>{
    require(obj&&typeof obj==='object'&&!Array.isArray(obj));
    require(Object.keys(obj).every(k=>keys.includes(k)));
  };
  const text=(s,max)=>typeof s==='string'&&s.length<=max&&!/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(s);
  const titles=new Set();
  record(value,['format','version','pages']);
  require(value.format==='starlemetry.mfd'&&value.version===1);
  require(Array.isArray(value.pages)&&value.pages.length>=1&&value.pages.length<=6);
  const pages=value.pages.map(p=>{
    record(p,['title','slots']);
    require(text(p.title,24)&&p.title.trim()===p.title&&p.title.length);
    const title=p.title.toUpperCase();
    require(!titles.has(title));titles.add(title);
    require(Array.isArray(p.slots)&&p.slots.length===12);
    const slots=p.slots.map(item=>{
      if(item===null)return null;
      record(item,['name','label','color','holdMs','directional']);
      const {name,label,color,holdMs,directional=false}=item;
      require(text(name,160)&&/^[A-Za-z0-9_][A-Za-z0-9_.:/-]*$/.test(name));
      require(text(label,24)&&['cyan','mint','violet','gold'].includes(color));
      require(Number.isInteger(holdMs)&&holdMs>=0&&holdMs<=10000&&holdMs%100===0);
      require(typeof directional==='boolean');
      return {name,label,color,holdMs,directional};
    });
    return {title:p.title,slots};
  });
  const file={format:'starlemetry.mfd',version:1,pages};
  require(new TextEncoder().encode(JSON.stringify(file)).length<=47000);
  return file;
}

function mfdWorkspaces({el,set,slot,defaults,info,turn,apply}){
  const dialog=el('Pages');
  const actions={
    flight:['v_flightready','v_toggle_landing_system','v_lights','v_toggle_docking_request',
      'v_ifcs_speed_limiter_toggle','v_ifcs_cruise_mode_toggle','v_ifcs_toggle_vector_decoupling','v_toggle_qdrive_engagement',
      'v_invoke_ping','v_target_hail','v_close_all_doors','v_lock_all_doors'],
    landing:['v_toggle_landing_system','v_toggle_docking_request','v_lights','v_ifcs_speed_limiter_toggle',
      'v_target_hail','v_ifcs_cruise_mode_toggle','v_close_all_doors','v_lock_all_doors'],
    industry:['v_invoke_ping','v_scanning_trigger_scan','v_toggle_mining_laser_type','v_salvage_toggle_gimbal_mode',
      'v_lights','v_toggle_landing_system','v_ifcs_speed_limiter_toggle','v_toggle_docking_request'],
    ground:['v_lights','v_invoke_ping','v_lock_all_doors','v_unlock_all_doors',
      'v_close_all_doors','v_open_all_doors','v_flightready','v_power_set_on']
  };
  const titles={landing:'Landing',flight:'Flight',ground:'Ground',industry:'Industry',general:'General',empty:'Page'};
  let snapshot,page=0,review,next,sequence=0;
  function pager(pages,position,editing,disabled){
    const enabled=!!pages&&(editing||pages.length>1);
    el('Pager').hidden=!enabled;
    el('Grid').parentElement.classList.toggle('mfWithPages',enabled);
    if(!enabled)return;
    const list=el('Page');
    if(list.options.length!==pages.length||pages.some((p,i)=>list.options[i].text!==p.title))
      list.replaceChildren(...pages.map((p,i)=>new Option(p.title,String(i))));
    list.value=String(position);
    list.title=pages[position].title;
    set(el('PageNumber'),(position+1)+' / '+pages.length);
    for(const id of ['Prev','Next','Page'])el(id).disabled=disabled||pages.length===1;
    el('Manage').hidden=!editing;el('Manage').disabled=disabled;
  }
  el('Prev').onclick=()=>turn(-1);
  el('Next').onclick=()=>turn(1);
  el('Page').onchange=()=>turn(0,Number(el('Page').value));
  const error=message=>{
    set(el('PagesError'),message||'');
    el('PagesError').hidden=!message;
  };
  const line=(tag,name)=>{
    const node=document.createElement(tag);
    node.textContent=name;return node;
  };
  function nameValid(){
    const input=el('PageName'),name=input.value.trim();
    const unique=!snapshot.some((p,i)=>page!==i&&p.title.toUpperCase()===name.toUpperCase());
    const valid=name&&unique&&!/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(name);
    input.setAttribute('aria-invalid',String(!valid));
    if(!valid){
      error(!unique?'Choose a different name for each page.':'Enter a short page name.');
      return false;
    }
    snapshot[page].title=name;error();
    set(el('PagesList').children[page].querySelector('b'),name);
    return true;
  }
  el('PageName').oninput=nameValid;
  function organize(focusName=false){
    review=null;next=null;error();sequence++;
    el('Preview').replaceChildren();
    el('Review').hidden=el('Back').hidden=true;el('Organize').hidden=false;
    set(el('PagesTitle'),'Control pages');set(el('Apply'),'Done');
    el('PagesList').replaceChildren(...snapshot.map((p,i)=>{
      const b=document.createElement('button');
      b.append(line('small',String(i+1).padStart(2,'0')),line('b',p.title),line('span',p.slots.filter(Boolean).length+' / 12'));
      b.setAttribute('aria-pressed',String(i===page));
      b.onclick=()=>{if(nameValid()){page=i;organize();el('PagesList').children[page].focus()}};
      return b;
    }));
    el('PageName').value=snapshot[page].title;el('PageName').removeAttribute('aria-invalid');
    el('Earlier').disabled=page===0;el('Later').disabled=page===snapshot.length-1;
    el('Delete').disabled=snapshot.length<2;
    el('AddPage').disabled=el('Template').disabled=el('Duplicate').disabled=snapshot.length===6;
    set(el('PageCount'),snapshot.length+' of 6 pages · 12 buttons per page');
    if(focusName){el('PageName').focus();el('PageName').select()}
  }
  function open(edit){
    snapshot=structuredClone(edit.pages);page=edit.page;
    set(el('PagesScope'),edit.ship==='shared'?'All vehicles':edit.ship.replaceAll('_',' '));
    el('Template').value='empty';organize();dialog.showModal();dialog.scrollTop=0;
  }
  function add(copy){
    if(!nameValid()||snapshot.length>=6)return;
    const template=el('Template').value;
    const title=copy?snapshot[page].title:titles[template];
    let n=1,unique=title;
    while(snapshot.some(p=>p.title.toUpperCase()===unique.toUpperCase())){
      const suffix=' '+(++n);
      unique=Array.from(title).slice(0,24-suffix.length).join('');
      while(unique.length+suffix.length>24)unique=Array.from(unique).slice(0,-1).join('');
      unique=unique.trimEnd()+suffix;
    }
    const slots=copy?structuredClone(snapshot[page].slots):template==='general'?defaults():
      Array.from({length:12},(_,i)=>actions[template]?.[i]?slot(actions[template][i]):null);
    snapshot.splice(++page,0,{title:unique,slots});organize(true);
  }
  function reorder(step){
    if(!nameValid()||!snapshot[page+step])return;
    const [entry]=snapshot.splice(page,1);
    page+=step;snapshot.splice(page,0,entry);organize();
    el('PagesList').children[page].focus();
  }
  el('Earlier').onclick=()=>reorder(-1);
  el('Later').onclick=()=>reorder(1);
  el('Duplicate').onclick=()=>add(true);
  el('AddPage').onclick=()=>add(false);
  function preview(title,note,button,pages,onConfirm,onBack){
    error();
    review=onConfirm;next=onBack;
    set(el('PagesTitle'),title);set(el('ReviewNote'),note);set(el('Apply'),button);
    el('Review').hidden=el('Back').hidden=false;el('Organize').hidden=true;
    el('Preview').replaceChildren();
    for(const p of pages){
      const row=document.createElement('details');row.open=pages.length===1;
      row.append(line('summary',p.title+'  ·  '+p.slots.filter(Boolean).length+' / 12'));
      p.slots.forEach((item,i)=>{
        if(!item)return;
        const a=info(item);
        const entry=document.createElement('div');
        entry.append(line('b',String(i+1).padStart(2,'0')+'   '+(item.label||a.title)),
          line('span',a.title+' · '+item.name+(item.holdMs?' · '+item.holdMs+' ms':'')));
        row.append(entry);
      });
      el('Preview').append(row);
    }
    dialog.scrollTop=0;el('Back').focus();
  }
  function conflict(ship,pages,onConfirm){
    set(el('PagesScope'),ship==='shared'?'All vehicles':ship.replaceAll('_',' '));
    dialog.showModal();
    preview('Saved layout changed','Another display saved a layout. Review the saved pages below. Go back to keep editing or export your draft before reloading.',
      'Load saved pages',pages,()=>{dialog.close();onConfirm()},()=>dialog.close());
  }
  el('Delete').onclick=()=>{
    if(snapshot.length<2)return;
    preview('Remove this page?','This changes your draft. Save the layout to keep the change.','Remove page',[snapshot[page]],()=>{
      snapshot.splice(page,1);page=Math.min(page,snapshot.length-1);organize();
    },()=>organize());
  };
  el('Apply').onclick=()=>{
    if(review){review();return}
    if(!nameValid())return;
    dialog.close();apply(snapshot,page);
  };
  el('Back').onclick=()=>next?.();
  el('PagesClose').onclick=()=>dialog.close();
  dialog.addEventListener('close',()=>{sequence++;review=next=null});
  el('Export').onclick=()=>{
    if(!nameValid())return;
    try{
      const file=mfdLayoutFile({format:'starlemetry.mfd',version:1,pages:snapshot});
      const blob=new Blob([JSON.stringify(file)],{type:'application/json'});
      const url=URL.createObjectURL(blob),link=document.createElement('a');
      link.href=url;link.download='Starlemetry-layout.json';
      dialog.append(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }catch{error('Could not export these button settings. Check the names and action IDs.')}
  };
  el('Import').onclick=()=>el('ImportFile').click();
  el('ImportFile').onchange=async()=>{
    const input=el('ImportFile'),file=input.files[0];input.value='';
    if(!file)return;
    const call=++sequence;
    try{
      if(file.size>49152)throw Error();
      const {pages}=mfdLayoutFile(JSON.parse(await file.text()));
      if(call!==sequence||!dialog.open)return;
      preview('Review layout','Check the actions under each label. Using these pages replaces your draft here. Your saved layout stays unchanged until you select Save layout.',
        'Use these pages',pages,()=>{snapshot=pages;page=0;organize()},()=>organize());
    }catch{
      if(call===sequence&&dialog.open)error('Choose a valid Starlemetry layout file up to 48 KiB. Your draft is unchanged.');
    }
  };
  return {open,pager,conflict};
}
