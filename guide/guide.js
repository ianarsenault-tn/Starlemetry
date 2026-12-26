// Each chapter and heading has a real fragment link. Without JS, the full manual stays readable.
(()=>{
  const manual=document.querySelector('.manual');
  const chapters=Array.from(manual.querySelectorAll('.chapter'));
  const directory=manual.querySelector('.directory');
  const list=document.getElementById('chapters');
  const links=Array.from(list.querySelectorAll('a'));
  const topics=document.getElementById('topics');
  const scroller=document.getElementById('topic-list');
  const field=document.getElementById('query');
  const matches=document.getElementById('matches');
  const results=document.getElementById('results');
  const status=document.getElementById('match-count');
  const small=matchMedia('(max-width:860px)');
  const lowMotion=matchMedia('(prefers-reduced-motion: reduce)');
  let active=null;

  function expand(show){
    directory.classList.toggle('expanded',show);
    topics.setAttribute('aria-expanded',String(show));
  }
  function revealCurrent(){
    const item=list.querySelector('[aria-current]');
    if(!item||!scroller.clientHeight||list.hidden)return;
    const bounds=scroller.getBoundingClientRect(),row=item.getBoundingClientRect();
    if(row.top<bounds.top||row.bottom>bounds.bottom){
      scroller.scrollTop+=row.top-bounds.top-scroller.clientHeight/2;
    }
  }
  function clear(){
    field.value='';
    list.hidden=false;
    matches.hidden=true;
    results.replaceChildren();
    revealCurrent();
  }

  // Search the rendered instructions locally. Link straight to the matching subsection.
  const norm=text=>text.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  // Phrases players see on screen, plus common names for the same tasks.
  const aliases={
    install:['install','installation','download','first launch','update','uninstall'],
    connect:['connect','connection','telemetry passphrase','local only'],
    'finish-a-session':['exit','quit','close','shut down'],
    pair:['pairing','pair','pair iphone','pair phone','pair tablet','qr code','android','pair ipad'],
    'phone-controls':['view only','allow game controls','enable controls','phone controls','buttons locked'],
    'landing-setup':['landing','touchdown','gear','landing gear','altitude callouts'],
    'star-map':['map','starmap','waypoint','pois','navigation'],
    'read-the-displays':['power pips','pip counts','shields','weapons'],
    'mining-and-salvage-timers':['mining','salvage','mining timer'],
    'record-a-flight':['record','recording','start recording','flight recorder'],
    'replay-a-session':['playback','play back','replay'],
    'cockpit-mode-and-button-layout':['edit buttons','move buttons','button layout','customize mfd'],
    'action-deck':['actions','game telemetry actions'],
    'add-a-character-portrait':['portrait','headshot','photo'],
    'missing-server-fps-or-ping':['debug info','server fps','ping','fps'],
    'unlock-live-is-unavailable':['unlock live','controls locked'],
    troubleshooting:['diagnostics','help']
  };
  const index=[];
  for(const chapter of chapters){
    const title=chapter.querySelector('h2').textContent;
    let part={id:chapter.id,title,heading:title,text:[]};
    index.push(part);
    for(const node of chapter.querySelector('.instructions').children){
      if(node.matches('h3')){
        part={id:node.id,title,heading:node.textContent,text:[]};
        index.push(part);
      }else if(!node.matches('figure')){
        const rows=node.querySelectorAll('tr,li');
        for(const row of rows.length?rows:[node]){
          part.text.push(row.textContent.replace(/\s+/g,' ').trim());
        }
      }
    }
  }
  function search(){
    const q=norm(field.value);
    if(!q){clear();return}
    expand(true);
    const tokens=q.split(' ');
    const found=[];
    for(const part of index){
      const title=norm(part.title),heading=norm(part.heading),content=norm(part.text.join(' '));
      const keywords=aliases[part.id]||[];
      const full=title+' '+heading+' '+content+' '+keywords.join(' ');
      if(!tokens.every(word=>full.includes(word)))continue;
      let rank=heading===q?120:heading.includes(q)?90:title===q?70:content.includes(q)?35:0;
      if(keywords.includes(q))rank+=115;
      for(const word of tokens)rank+=heading.includes(word)?10:content.includes(word)?3:0;
      const excerpt=part.text.find(line=>norm(line).includes(q))||part.text.find(line=>tokens.some(word=>norm(line).includes(word)));
      found.push({part,rank,excerpt});
    }
    list.hidden=true;
    matches.hidden=false;
    results.replaceChildren();
    status.textContent=found.length+' result'+(found.length===1?'':'s');
    if(!found.length){
      const tip=document.createElement('p');
      tip.textContent='Try a shorter term like “pair”, “gear” or “FPS”.';
      results.append(tip);
    }
    for(const {part,excerpt} of found.sort((a,b)=>b.rank-a.rank)){
      const link=document.createElement('a');
      link.href='#'+part.id;
      if(part.title!==part.heading){
        const parent=document.createElement('small');
        parent.textContent=part.title;
        link.append(parent);
      }
      link.append(part.heading);
      if(excerpt){
        const summary=document.createElement('small');
        const lower=excerpt.toLowerCase();
        const word=lower.includes(q)?q:tokens.find(t=>lower.includes(t));
        const at=word?lower.indexOf(word):0;
        const start=Math.max(0,at-28),end=Math.min(excerpt.length,start+100);
        if(start)summary.append('…');
        summary.append(excerpt.slice(start,at));
        const match=document.createElement('b');
        match.textContent=excerpt.slice(at,at+(word?.length||0));
        summary.append(match,excerpt.slice(at+(word?.length||0),end));
        if(end<excerpt.length)summary.append('…');
        link.append(summary);
      }
      results.append(link);
    }
    scroller.scrollTop=0;
  }
  field.addEventListener('input',search);
  field.addEventListener('keydown',e=>{
    if(e.key==='Enter'||e.key==='ArrowDown'){
      e.preventDefault();
      const link=results.querySelector('a');
      if(e.key==='Enter')link?.click();
      else (link||list.querySelector('[aria-current]'))?.focus();
    }
  });
  topics.addEventListener('click',()=>{
    const open=directory.classList.contains('expanded');
    clear();
    expand(!open);
    revealCurrent();
  });
  const viewer=document.getElementById('example-view');
  document.addEventListener('keydown',e=>{
    if(e.metaKey||e.altKey||e.ctrlKey||viewer.open)return;
    if(e.key==='/'&&e.target!==field){
      e.preventDefault();
      field.focus();
      field.select();
    }else if(e.key==='Escape'&&directory.contains(e.target)){
      e.preventDefault();
      clear();
      expand(false);
      (small.matches?topics:field).focus();
    }
  });
  document.addEventListener('click',e=>{
    if(small.matches&&!directory.contains(e.target))expand(false);
  });
  small.addEventListener('change',()=>{clear();expand(false)});

  function show(initial=false){
    const target=document.getElementById(location.hash.slice(1));
    if(target&&!target.closest('.chapter')&&active)return;
    const next=target?.closest('.chapter')||chapters[0];
    const changed=active!==next;
    active=next;
    for(const chapter of chapters)chapter.hidden=chapter!==active;
    for(const link of links){
      if(link.hash==='#'+active.id)link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    }
    expand(false);
    clear();
    const title=active.querySelector('h2').textContent;
    document.title=active===chapters[0]?'User guide | Starlemetry':title+' | Starlemetry user guide';
    if(!initial&&changed&&!lowMotion.matches){
      active.animate([{opacity:.3,transform:'translateY(7px)'},{opacity:1,transform:'none'}],{duration:210,easing:'ease-out'});
    }
    if(!initial){
      const destination=target?.matches('h3')?target:active;
      destination.tabIndex=-1;
      destination.focus({preventScroll:true});
    }
    if(target&&target!==active&&active.contains(target)){
      target.scrollIntoView({block:'start',behavior:'instant'});
    }else if(!initial||target===active){
      window.scrollTo({top:0,behavior:'instant'});
    }
  }
  manual.classList.add('enhanced');
  show(true);
  addEventListener('hashchange',()=>show());
  manual.addEventListener('click',e=>{
    const a=e.target.closest('a[href^="#"]');
    if(a&&a.hash===location.hash&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){
      e.preventDefault();
      show();
    }
  });

  // Keep normal image links for open-in-new-tab, keyboard modifiers and older browsers.
  const full=viewer.querySelector('img');
  if(viewer.showModal){
    for(const a of manual.querySelectorAll('.example a')){
      a.setAttribute('aria-haspopup','dialog');
      a.addEventListener('click',e=>{
        if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
        e.preventDefault();
        full.src=a.href;
        full.alt=a.querySelector('img').alt;
        viewer.querySelector('p').textContent=full.alt;
        viewer.querySelector('a').href=a.href;
        viewer.showModal();
        viewer.querySelector('button').focus();
      });
    }
    viewer.querySelector('button').onclick=()=>viewer.close();
    viewer.addEventListener('click',e=>{if(e.target===viewer||e.target===full)viewer.close()});
  }
})();
