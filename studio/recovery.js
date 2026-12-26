// PC only. Keep the selected File immutable between preview and confirmation.
// No uploads to external hosts, no replay or automatic retry of a restore.
function setupRecovery(){
  const guide=$('setupGuide'),dialog=$('recovery'),start=$('guideStart');
  const input=$('settingsFile'),preview=$('reviewBackup'),choices=$('backupChoices');
  const headers={'X-Starlemetry':key,'Content-Type':'application/json'};
  const max=64*1024*1024;
  let initial=false,busy=false,review=null,session=0;
  function message(text='',error=false){
    $('backupResult').textContent=text;
    $('backupResult').classList.toggle('warn',error);
  }
  function first(show){
    initial=show;
    start.hidden=!show;
    $('fly').classList.toggle('primary',!show);
    $('fly').classList.toggle('plain',show);
    $('guideSkip').hidden=!show;
  }
  async function request(action='',body,method='POST'){
    const response=await fetch('/api/settings'+action,{headers,method,body,cache:'no-store'});
    if(!response.ok)throw Object.assign(Error(),{status:response.status});
    return response;
  }
  async function finish(){
    if(!initial)return;
    first(false);
    try{await request('/started')}
    catch{$('guideResult').textContent='Could not save setup progress on this PC.'}
  }
  function checkLive(){
    if(initial&&online==='online'&&!playback)finish();
  }
  function status(){
    return request('',undefined,'GET').then(r=>r.json());
  }
  function showGuide(){
    $('guideConnect').textContent=online==='online'?'Manage connection':'Connect to game';
    guide.showModal();guide.scrollTop=0;
  }
  $('pcTools').hidden=false;
  $('openSetup').onclick=start.onclick=showGuide;
  $('guideSkip').onclick=()=>{finish();guide.close()};
  $('guideConnect').onclick=()=>{guide.close();$('preferences').close();$('signal').click()};
  $('guidePair').onclick=()=>{guide.close();$('openTouch').click()};
  status().then(data=>{
    first(data.first);checkLive();
    if(initial)new MutationObserver(checkLive).observe($('signal'),{attributeFilter:['data-color']});
  }).catch(()=>{}); // The PC settings and connection controls still work.

  function controls(lock){
    busy=lock;
    for(const button of dialog.querySelectorAll('button'))button.disabled=lock;
    if(!lock&&review&&!review.changed)$('applyBackup').disabled=true;
    dialog.setAttribute('aria-busy',String(lock));
  }
  function reset(){
    preview.hidden=true;choices.hidden=false;input.value='';review=null;
    $('backupRows').replaceChildren();$('backupSource').textContent='';
    message();controls(false);dialog.scrollTop=0;
  }
  function open(){
    const id=++session;
    reset();dialog.showModal();
    $('restoreUndo').hidden=$('undoNote').hidden=true;
    status().then(s=>{
      if(id===session)$('restoreUndo').hidden=$('undoNote').hidden=!s.undo;
    }).catch(()=>{if(id===session)message('Could not check for an undo copy. Is the launcher running?',true)});
  }
  $('openRecovery').onclick=$('guideRestore').onclick=open;
  dialog.addEventListener('cancel',event=>{if(busy)event.preventDefault()});
  dialog.addEventListener('click',event=>{if(busy&&event.target===dialog)event.stopImmediatePropagation()},true);
  dialog.addEventListener('close',()=>{session++;reset()});
  $('saveBackup').onclick=async()=>{
    if(busy)return;
    controls(true);message('Preparing your settings…');
    try{
      const blob=await (await request('/export',undefined,'GET')).blob();
      const link=document.createElement('a');
      link.href=URL.createObjectURL(blob);
      link.download='Starlemetry-settings-'+new Date().toISOString().slice(0,10)+'.json';
      link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
      message('Check your browser downloads for '+link.download+'.');
    }catch{message('Could not read your settings. Check the launcher and try again.',true)}
    finally{controls(false)}
  };
  const rows=[['Graphics','quality'],['Motion','motion'],['Shared pins','shared'],['Ship layouts','layouts'],
    ['Action pins','buttons'],['MFD profiles','vehicles'],['MFD pages','pages'],['Saved places','saved'],
    ['Favorites','favorites'],['Route stops','stops']];
  async function inspect(file){
    if(busy)return;
    if(file&&(!file.size||file.size>max)){message('Choose a nonempty Starlemetry settings file up to 64 MiB.',true);return}
    if(playback){message('Close the replay before restoring settings.',true);return}
    controls(true);message('Checking backup…');
    const source=file?'?source=file':'?source=previous';
    try{
      const info=await (await request('/preview'+source,file)).json();
      review={source,file,token:info.token,changed:!!info.changes.length};
      $('backupSource').textContent=file?file.name:'Before your last restore';
      $('backupAreas').textContent=info.changes.length?'Changes to '+info.changes.join(', ')+'.':'This backup matches your current settings.';
      for(const [label,field] of rows){
        const tr=document.createElement('tr'),name=document.createElement('th');
        name.textContent=label;name.scope='row';tr.append(name);
        for(const entry of [info.before,info.after]){
          const td=document.createElement('td');td.textContent=entry[field];tr.append(td);
        }
        if(info.after[field]!==info.before[field])tr.classList.add('changed');
        $('backupRows').append(tr);
      }
      choices.hidden=true;preview.hidden=false;message();
      $('backupSource').focus({preventScroll:true});dialog.scrollTop=0;
    }catch(e){
      message(e.status===400||e.status===413?'This file is invalid or belongs to a different backup format. Your settings are unchanged.':
        'Could not compare the settings. Check your PC profile and launcher.',true);
    }finally{controls(false)}
  }
  $('loadBackup').onclick=()=>{input.value='';input.click()};
  input.onchange=()=>{if(input.files.length)inspect(input.files[0])};
  $('restoreUndo').onclick=()=>inspect();
  $('backBackup').onclick=()=>{const file=review?.file;reset();$(file?'loadBackup':'restoreUndo').focus()};
  $('applyBackup').onclick=async e=>{
    if(!e.isTrusted||busy||!review?.changed||e.detail>1)return;
    if(playback||online!=='off'){
      message('End replay or disconnect from the game before restoring. Save any recording first.',true);return;
    }
    controls(true);message('Restoring settings…');
    try{
      await request('/restore'+review.source+'&preview='+encodeURIComponent(review.token),review.file);
      message('Settings restored. Reloading…');location.reload();
    }catch(err){
      reset();
      const reason=err.status===409?'Settings changed since you opened the preview. Review the backup again.':
        err.status===423?'Save any recording and disconnect from the game before restoring.':
        'Restore could not be confirmed. Check available disk space and reopen Starlemetry before trying again.';
      message(reason,true);
    }
  };
}
