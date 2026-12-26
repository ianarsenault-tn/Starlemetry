// The browser can request a preselected release. URLs, hashes and file paths
// never come from the UI. Only the Windows process can stage or run setup.
function setupUpdates(){
  const dialog=$('updates'),notice=$('updateNotice'),manage=$('manageUpdates');
  const action=$('updateAction'),alt=$('updateAlternate'),auto=$('autoUpdates');
  const text=(id,value)=>{const n=$(id);if(n.textContent!==value)n.textContent=value};
  let current,timer,declined=false,busy=false,epoch=0;
  function banner(){
    notice.hidden=declined||!current?.available||!['available','manual','ready'].includes(current.state)||
      !!playback||online!=='off'||!!document.querySelector('dialog[open]');
  }
  function warn(message){
    text('updateError',message||'');$('updateError').hidden=!message;
  }
  function button(b,label,command){
    b.hidden=!label;b.disabled=!command||busy;text(b.id,label||'');b.dataset.command=command||'';
  }
  function render(data){
    current=data;
    const {state,available,installed,size,received,enabled,kind,simulator}=data;
    const next=available?'Starlemetry '+available:'';
    const mib=Math.ceil((size||0)/1048576);
    const patch=kind==='patch',type=patch?'Patch':'Full installer';
    const desc=patch?'Reuses your existing 3D models.':'Includes all 3D models.';
    const kept='Saved pairings, settings, layouts and recordings stay on this PC.';
    const pct=size?Math.min(100,Math.floor(received*100/size)):0;
    text('updateBuild','Installed version '+installed);
    text('updateHeadline',state==='ready'?next+' is ready':next);
    const notes=$('updateNotes');
    text('updateNotes','Patch notes ↗');
    notes.href=available?'https://github.com/ianarsenault-tn/Starlemetry/releases/tag/v'+available:'https://starlemetry.com/patch-notes/';
    manage.toggleAttribute('data-new',!!available);
    auto.checked=enabled;auto.disabled=busy||simulator;
    const progress=$('updateProgress');
    progress.hidden=state!=='downloading';progress.value=pct;
    button(action,'Check now','check');button(alt);
    const info=(title,description)=>{text('updateState',title);text('updateDescription',description)};
    if(simulator){
      info('Simulator session','Update checks and installations are disabled during simulation.');
      button(action,'Check now');
    }else if(state==='checking'){
      info('Checking for updates…','Contacting GitHub for the latest stable release.');button(action,'Checking…');
    }else if(state==='current'){
      info('You’re up to date','This PC is running the latest release or a newer build.');
    }else if(state==='manual'){
      info(next+' available','Open the release notes to download the official package. Automatic installation is unavailable for this release.');
      text('updateNotes','Open release ↗');
    }else if(state==='available'||state==='failed'){
      info(next+' available',type+' · '+mib+' MiB. '+desc+' '+kept);
      button(action,state==='failed'?'Retry download':'Download '+(patch?'patch':'setup'),'download?choice='+kind);
      if(patch&&data.full)button(alt,'Full installer','download?choice=setup');
    }else if(state==='models'){
      info('Checking 3D models…','Checking your local files before downloading the smaller patch.');
      button(action,'Cancel','cancel');
    }else if(state==='downloading'){
      info('Downloading · '+pct+'%',type+' · '+mib+' MiB. You can close this panel while the download finishes.');
      button(action,'Cancel download','cancel');
    }else if(state==='ready'){
      const recover=data.canReveal?'Choose Show file to locate this download in File Explorer.':kept;
      info(next+' is ready',data.error?recover:'Download verified. Starlemetry will close, install for this Windows account and reopen. '+kept+' Reconnect to the game after restarting.');
      if(data.error)text('updateNotes','Open release ↗');
      if(data.waitingForShell){
        if(data.canReveal)button(action,'Show file','reveal');
        else if(patch&&data.full)button(action,'Full installer','download?choice=setup');
        else button(action,'Waiting for Windows');
      }else{
        button(action,'Install & restart','install');
        if(data.canReveal)button(alt,'Show file','reveal');
        else if(patch&&data.full)button(alt,'Full installer','download?choice=setup');
      }
    }else if(state==='verifying'){
      info('Verifying download…','Checking the saved file against the release.');
      button(action,'Cancel','cancel');
    }else if(state==='launching'){
      info('Waiting for Windows…','Check the taskbar or press Alt+Tab for a Windows prompt. Match the filename below. Cancel if you’re unsure.');
      button(action,'Cancel','cancel');
    }else if(state==='starting'){
      info('Setup is open','Starlemetry will restart after the update.');button(action,'Please wait');
    }else info(state==='offline'?'Unable to check':'Check for a newer version','Starlemetry keeps working offline.');
    const filename=$('updateFilename');
    filename.hidden=!data.package||!['launching','ready'].includes(state);
    text('updateFilename',filename.hidden?'':data.package);
    warn(data.error);
    banner();
  }
  async function refresh(command=''){
    clearTimeout(timer);
    const call=++epoch;
    busy=!!command;
    if(busy)action.disabled=alt.disabled=auto.disabled=true;
    const invoke=path=>fetch('/api/updates'+(path?'/'+path:''),{
      method:path?'POST':'GET',headers:{'X-Starlemetry':key},signal:AbortSignal.timeout(['install','reveal'].includes(path)?120000:8000)
    });
    try{
      let failed=false;
      if(command){
        if(command==='install'||command==='reveal'){
          // Keep the status and Cancel control responsive during Windows shell prompts.
          render({...current,state:'verifying',error:''});
          timer=setTimeout(()=>refresh(),450);
          const result=await invoke(command);
          if(command==='install'&&result.status===204){finishExit();return}
          return refresh();
        }
        const response=await invoke(command);
        failed=!response.ok;
      }
      const result=await invoke('');
      if(!result.ok)throw Error();
      const data=await result.json();
      if(call!==epoch)return;
      busy=false;
      if(data.state==='ready'&&['models','downloading'].includes(current?.state))declined=false;
      render(data);
      if(failed&&!data.error)warn('Could not apply the change. Please try again.');
      if((data.waitingForShell&&data.state==='ready'&&dialog.open)||['checking','models','downloading','verifying','launching'].includes(data.state))timer=setTimeout(()=>refresh(),data.state==='checking'?850:1100);
    }catch{
      if(command==='install'||command==='reveal')return refresh();
      if(call!==epoch)return;
      busy=false;
      if(current)render(current);
      else button(action,'Refresh','status');
      warn('Cannot reach the launcher. Check that Starlemetry is running.');
    }
  }
  function open(){
    declined=true;notice.hidden=true;
    dialog.showModal();if(!busy)refresh();
  }
  manage.hidden=false;
  manage.onclick=$('reviewUpdate').onclick=open;
  $('hideUpdate').onclick=()=>{declined=true;banner()};
  auto.onchange=()=>refresh('automatic?enabled='+auto.checked);
  for(const b of [action,alt])b.onclick=e=>{
    if(!e.isTrusted||e.detail>1||busy||!b.dataset.command)return;
    refresh(b.dataset.command==='status'?'':b.dataset.command);
  };
  document.addEventListener('close',banner,true);
  const observer=new MutationObserver(banner);
  observer.observe($('signal'),{attributeFilter:['data-color']});
  for(const d of document.querySelectorAll('dialog'))observer.observe(d,{attributeFilter:['open']});
  refresh();
}
