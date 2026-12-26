// A route is an ordered list of directory entries. Only the pilot advances it.
// No connection to the game action API. A write has exactly one attempt.
function mapPlanner(request,directory,state,route,visit,stopFollowing){
  const popup=$('planDialog'),open=$('planOpen'),list=$('planList');
  let data=null,tab='stops',timer,generation=0,loading=false,saving=false,problem='',notice;
  const tabs={stops:$('planRoute'),saved:$('planSaved'),favorites:$('planFavorites')};
  const names={stops:'Route',saved:'Saved',favorites:'Favorites'};
  const empty={stops:'Choose a destination on the map, then add your first stop.',
    saved:'Save a destination to find it here on both displays.',
    favorites:'Choose the star beside a saved place to keep it here.'};
  const resolve=id=>directory.byId.get(id);
  const allow=()=>data&&!saving&&!problem;
  const status=()=>{
    write('planStatus',saving?'Saving to PC…':problem||(!data?'Opening plan…':'Advisory only. Set your course in Star Citizen.'));
    visible('planRetry',!!problem);
    $('planRetry').disabled=loading;
    open.classList.toggle('planIssue',!!problem);
    $('mapPin').disabled=!allow();
    $('planShare').disabled=!allow();
    if(share.open&&data?.revision!==previewRevision)preview();
    $('mapClear').disabled=!allow();
    $('planActions').inert=list.inert=!allow();
  };
  function tell(text){
    clearTimeout(notice);
    write('planNotice',text);visible('planNotice',!!text);
    if(text)notice=setTimeout(()=>visible('planNotice',false),4500);
  }
  function accept(value){
    if(value?.version!==1||!['stops','saved','favorites'].every(key=>
      Array.isArray(value[key])&&value[key].every(id=>resolve(id)?.canPlan)))throw Error('Update map');
    const changed=value.revision!==data?.revision;
    data=value;problem='';
    if(changed){
      state.plan=resolve(data.stops[0])||null;
      route();
      draw();
    }
    status();
  }
  async function read(force=false){
    if(loading||saving||share.open||document.hidden||!$('starMap').open)return;
    const current=generation;
    loading=true;
    if(force)status();
    try{
      const value=await request('plan');
      if(current===generation)accept(value);
    }catch{
      if(current===generation)problem='Plan unavailable. Check your PC connection.';
    }finally{
      if(current===generation){loading=false;status()}
    }
  }
  async function change(mutate){
    if(!allow())return;
    const draft=structuredClone(data);
    if(mutate(draft)===false)return;
    const current=++generation;
    loading=false;saving=true;status();
    try{
      const result=await request('plan/save',draft);
      if(current===generation)accept(result);
    }catch(error){
      if(current!==generation)return;
      const conflict=error.status===409;
      problem=conflict?'Changed on the other display. Refresh to review.':'Save interrupted. Refresh to check the plan.';
      if(!popup.open)tell(problem);
    }finally{
      if(current===generation){saving=false;status()}
    }
  }
  function selection(){
    status();
    if(!data)return;
    write('planCount',String(data.stops.length));
    visible('planCount',data.stops.length>0);
    $('mapClear').querySelector('path').setAttribute('d',data.stops.length>1?'M5 12h14m-6-6 6 6-6 6':'m6 6 12 12M18 6 6 18');
  }
  function control(label,icon,fn,disabled=false){
    const button=document.createElement('button');
    button.type='button';button.title=label;button.setAttribute('aria-label',label);
    button.disabled=disabled;button.onclick=fn;
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    const path=document.createElementNS(svg.namespaceURI,'path');
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    path.setAttribute('d',icon);svg.append(path);button.append(svg);
    return button;
  }
  const icons={up:'M5 13l7-7 7 7M12 6v13',down:'M5 11l7 7 7-7M12 18V5',
    remove:'M6 6l12 12M18 6 6 18',star:'M12 3l2.8 5.8 6.4.9-4.6 4.5 1.1 6.3-5.7-3-5.7 3 1.1-6.3-4.6-4.5 6.4-.9Z',
    add:'M5 12h14M12 5v14',check:'M4 12l5 5 11-11'};
  const drop=(ids,id)=>ids.filter(key=>key!==id);
  const append=id=>change(d=>{if(d.stops.includes(id)||d.stops.length>=12)return false;d.stops.push(id)});
  function savePlace(id){
    change(d=>{
      if(d.saved.includes(id)){
        d.saved=drop(d.saved,id);
        d.favorites=drop(d.favorites,id);
      }else if(d.saved.length<64)d.saved.push(id);
      else return false;
    });
  }
  function draw(){
    if(!popup.open)return;
    const pick=state.pick;
    write('planContext',pick.canPlan?'Selected · '+pick.context:'Browsing');
    write('planPick',pick.name);
    visible('planActions',!!pick.canPlan&&!!data);
    for(const [key,button] of Object.entries(tabs)){
      button.setAttribute('aria-pressed',String(key===tab));
      button.textContent=names[key]+(data?' '+data[key].length:'');
    }
    if(!data){list.replaceChildren();return}
    const saved=data.saved.includes(pick.id),added=data.stops.includes(pick.id);
    write('planSave',saved?'Saved':data.saved.length>=64?'Saved list full':'Save place');
    $('planSave').setAttribute('aria-pressed',String(saved));
    $('planSave').disabled=!saved&&data.saved.length>=64;
    write('planAppend',added?'On route':data.stops.length>=12?'Route full':'Add stop');
    $('planAppend').disabled=added||data.stops.length>=12;
    const focus=list.contains(document.activeElement)?document.activeElement.getAttribute('aria-label'):null;
    const body=document.createDocumentFragment();
    if(!data[tab].length){
      const hint=document.createElement('p');hint.textContent=empty[tab];body.append(hint);
    }
    for(const [i,id] of data[tab].entries()){
      const n=resolve(id),row=document.createElement('div'),link=document.createElement('button');
      const number=document.createElement('small'),title=document.createElement('strong');
      row.className='planRow';
      if(id===data.stops[0])row.classList.add('currentStop');
      link.className='planPlace';
      const name=n.name+' · '+n.context;
      link.setAttribute('aria-label','Show '+name);
      link.onclick=()=>{popup.close();if($('starMap').classList.contains('showDirectory'))$('mapBrowse')?.click();visit(n)};
      number.textContent=(tab==='stops'?(i?String(i+1).padStart(2,'0'):'Active')+' · ':'')+n.context;
      title.textContent=n.name;link.append(number,title);row.append(link);
      if(tab==='stops'){
        const move=step=>change(d=>{
          const next=i+step;
          [d.stops[i],d.stops[next]]=[d.stops[next],d.stops[i]];
        });
        row.append(control('Move earlier · '+name,icons.up,()=>move(-1),i===0),
          control('Move later · '+name,icons.down,()=>move(1),i===data.stops.length-1),
          control('Remove stop · '+name,icons.remove,()=>change(d=>{d.stops.splice(i,1)})));
      }else{
        const starred=data.favorites.includes(id),queued=data.stops.includes(id);
        const star=control('Favorite · '+name,icons.star,()=>change(d=>{
          d.favorites=starred?drop(d.favorites,id):[...d.favorites,id];
        }));
        star.setAttribute('aria-pressed',String(starred));
        row.append(star,control((queued?'Already on route · ':'Add stop · ')+name,queued?icons.check:icons.add,
          ()=>append(id),queued||data.stops.length>=12),
          control('Unsave · '+name,icons.remove,()=>savePlace(id)));
      }
      body.append(row);
    }
    list.replaceChildren(body);
    if(focus)requestAnimationFrame(()=>{
      if(popup.open)([...list.querySelectorAll('button:enabled')].find(b=>b.getAttribute('aria-label')===focus)||tabs[tab]).focus({preventScroll:true});
    });
  }
  const share=$('routeShare'),input=$('routeInput'),use=$('routeAccept'),code=$('shareCode');
  let previewRevision,imported=[];
  // This portable code contains directory IDs only. Never serialize the
  // complete plan, its revision, the PC address or an active pairing URL.
  function preview(){
    previewRevision=data?.revision;
    imported=[];use.disabled=true;
    $('routePreview').replaceChildren();
    const raw=input.value.trim(),count=data?.stops.length||0;
    use.textContent=count?'Replace current route':'Use this route';
    if(!raw){write('routeResult','');return}
    try{
      if(!/^SL1-[a-zA-Z0-9_-]{1,4092}$/.test(raw))throw Error();
      const bin=atob(raw.slice(4).replaceAll('-','+').replaceAll('_','/'));
      const ids=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Uint8Array.from(bin,c=>c.charCodeAt(0))));
      if(!Array.isArray(ids)||ids.length<1||ids.length>12||new Set(ids).size!==ids.length||
         ids.some(id=>typeof id!=='string'||!resolve(id)?.canPlan))throw Error();
      for(const id of ids){
        const n=resolve(id),li=document.createElement('li');
        li.textContent=n.name+' · '+n.context;$('routePreview').append(li);
      }
      imported=ids;use.disabled=!allow();
      write('routeResult',count?'This replaces '+count+(count===1?' stop':' stops')+' in your current plan. Saved places and favorites stay as they are.':'Check the order before importing.');
    }catch{write('routeResult','Invalid route or unknown destination. Check the full code and map version.')}
  }
  function exportCode(){
    const text=JSON.stringify(data.stops),bytes=new TextEncoder().encode(text);
    return 'SL1-'+btoa(String.fromCharCode(...bytes)).replaceAll('/','_').replaceAll('+','-').replace(/=+$/,'');
  }
  $('planShare').onclick=()=>{
    if(!allow())return;
    code.value=input.value='';code.hidden=true;
    $('shareCopy').disabled=$('shareSend').disabled=!data.stops.length;
    $('shareCopy').textContent=data.stops.length?'Copy route · '+data.stops.length:'No stops to share';
    $('shareSend').hidden=!navigator.share||!data.stops.length;
    preview();share.showModal();share.querySelector('.shareInner').scrollTop=0;
  };
  $('shareCopy').onclick=async()=>{
    if(!data?.stops.length)return;
    code.value=exportCode();code.hidden=false;
    try{await navigator.clipboard.writeText(code.value);write('routeResult','Copied. Your friend can paste the code here under Import a route.')}
    catch{code.focus();code.select();write('routeResult','Copy the selected code to send it to another pilot.')}
  };
  $('shareSend').onclick=async()=>{
    if(!data?.stops.length)return;
    try{await navigator.share({text:exportCode()})}
    catch(e){if(e.name!=='AbortError')write('routeResult','Use Copy route to share this plan.')}
  };
  input.oninput=preview;
  use.onclick=async()=>{
    if(!allow()||!imported.length||previewRevision!==data.revision)return;
    const ids=imported.slice();use.disabled=true;input.disabled=true;
    await change(d=>{d.stops=ids});
    input.disabled=false;
    if(!share.open)return;
    if(problem){write('routeResult',problem);return}
    share.close();switchTab('stops');tell('Route imported · '+ids.length+' stops');
  };
  $('shareClose').onclick=()=>share.close();
  share.onkeydown=e=>e.stopPropagation();
  share.onclose=()=>{input.value=code.value='';imported=[];$('routePreview').replaceChildren()};
  function switchTab(key){tab=key;draw();list.scrollTop=0}
  for(const [key,button] of Object.entries(tabs))button.onclick=()=>switchTab(key);
  $('planSave').onclick=()=>{if(!data.saved.includes(state.pick.id))switchTab('saved');savePlace(state.pick.id)};
  $('planAppend').onclick=()=>{switchTab('stops');append(state.pick.id)};
  $('planRetry').onclick=()=>read(true);
  $('planClose').onclick=()=>popup.close();
  open.hidden=false;
  open.onclick=()=>{
    stopFollowing();popup.showModal();draw();status();read();
  };
  const advance=()=>change(d=>{d.stops.shift()});
  return {selection,advance,get hasNext(){return data?.stops.length>1},
    pin(){
      if(!state.pick.canPlan)return;
      if(state.pick===state.plan)return advance();
      change(d=>{d.stops=[state.pick.id,...drop(d.stops.slice(1),state.pick.id)]});
    },
    open(){
      generation++;loading=saving=false;
      problem='';data=null;state.plan=null;selection();
      read(true);
      clearInterval(timer);
      timer=setInterval(()=>{if(!problem)read()},2500);
    },
    close(){
      generation++;clearInterval(timer);tell('');if(share.open)share.close();if(popup.open)popup.close();
    }
  };
}
