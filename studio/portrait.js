// These choices used to reset on each new localhost port. Keep commands,
// active sessions, pilot details and credentials out of this record.
async function setupFlightChoices(bars,motion){
  const headers={'X-Starlemetry':key,'Content-Type':'application/json'};
  const path='/api/flight-settings';
  const message=()=>write('preferenceError','Could not save flight settings on this PC.');
  let pending=null,saving=false,edited=false;
  async function save(){
    edited=true;
    pending=JSON.stringify({sink:+$('sinkLimit').value,calls:$('calls').checked,
      sound:$('voiceType').value,combat:$('autoCombat').checked,motion:motion.choice,compact:bars.compact,hideMinor:!$('minorAlerts').checked});
    if(saving)return;
    saving=true;
    try{
      while(pending){
        const body=pending;pending=null;
        try{if(!(await fetch(path,{headers,body,method:'POST',keepalive:true})).ok)message()}
        catch{message()}
      }
    }finally{saving=false}
  }
  for(const id of ['sinkLimit','calls','voiceType','autoCombat','minorAlerts','motionLevel'])$(id).addEventListener('change',save);
  document.addEventListener('navchoice',save);
  try{
    const result=await fetch(path,{headers,signal:AbortSignal.timeout(5000)});
    if(result.status===204)return;
    if(!result.ok)throw Error();
    const value=await result.json();
    if(edited)return;
    $('sinkLimit').value=value.sink;
    $('calls').checked=value.calls;
    $('voiceType').value=value.sound;
    $('autoCombat').checked=value.combat;
    $('minorAlerts').checked=!value.hideMinor;
    motion.restore(value.motion);bars.restore(value.compact);
    setLimit();updateVoices();redrawDeck();
    if(value.calls)document.addEventListener('click',()=>{
      if($('calls').checked)enableAudio();
    },{once:true,capture:true});
  }catch{write('preferenceError','Could not load flight settings from this PC.')}
}

// The browser decodes the chosen screenshot. Only the confirmed square JPEG
// can cross the loopback connection, independently of any telemetry session.
function setupDisplayPreferences(applyQuality){
  const store='starlemetry.display.v1',dialog=$('preferences');
  const show=$('showPortrait'),level=$('quality'),final=$('autoFinal'),file=$('portraitFile');
  const choose=$('choosePortrait'),remove=$('removePortrait'),save=$('savePortrait');
  const note=text=>write('displayNote',text);
  const night=$('nightMode'),light=$('brightness');
  let current={quality:'balanced',finalApproach:true,showPortrait:false,portrait:null};
  let dayBrightness=100,nightBrightness=65;
  function lighting(){
    const amount=night.checked?nightBrightness:dayBrightness;
    light.value=amount;
    write('brightnessValue',amount+'%');
    body.classList.toggle('night',night.checked);
    body.style.setProperty('--shade-level',(100-amount)/100);
  }
  function render(value){
    current=value;
    night.checked=!!value.nightMode;
    dayBrightness=bounded(value.dayBrightness??100,40,100);
    nightBrightness=bounded(value.nightBrightness??65,40,100);
    lighting();
    if(level.value!==value.quality){
      level.value=Object.hasOwn(qualityPresets,value.quality)?value.quality:'balanced';
      applyQuality();
    }
    if(final.checked!==value.finalApproach){
      final.checked=value.finalApproach;
      redrawDeck();
    }
    show.checked=!!(value.showPortrait&&value.portrait);
    for(const id of ['portraitPreview','portraitSurface','portraitCockpit']){
      if(show.checked)$(id).src='data:image/jpeg;base64,'+value.portrait;
      else $(id).removeAttribute('src');
      visible(id,show.checked);
    }
    write('choosePortrait',value.portrait?'Replace image':'Choose image');
    visible('removePortrait',!!value.portrait);
  }
  function busy(active){
    for(const el of [choose,remove,level,final,save,night,light])el.disabled=active;
    show.disabled=active||!current.portrait;
  }
  async function persist(action='',portrait=null){
    const loading=action==='load';
    const settings={quality:level.value,finalApproach:final.checked,portrait,nightMode:night.checked,dayBrightness,nightBrightness,
      showPortrait:action==='replace'||(!action&&show.checked)};
    busy(true);
    note('');
    write('preferenceError','');
    try{
      if(key){
        const headers={'X-Starlemetry':key,'Content-Type':'application/json'};
        const url='/api/display'+(!loading&&action?'?picture='+action:'');
        const result=await fetch(url,loading?{headers}:{method:'POST',headers,body:JSON.stringify(settings)});
        if(!result.ok)throw Error();
        render(await result.json());
      }else{
        const saved=JSON.parse(localStorage.getItem(store)||'null');
        if(loading)render(saved||current);
        else{
          if(!action)settings.portrait=saved?.portrait||null;
          localStorage.setItem(store,JSON.stringify(settings));
          render(settings);
        }
      }
      if(action==='replace'||action==='remove'){
        closeEditor();
        note(action==='replace'?'Portrait saved on this device.':'Saved portrait removed.');
      }
    }catch{
      if(!action)current={...current,quality:settings.quality,finalApproach:settings.finalApproach};
      render(current);
      write('preferenceError',loading?'Could not load display preferences.':'Could not save display preferences on this device.');
    }finally{busy(false);}
  }
  level.onchange=()=>{applyQuality();persist();};
  night.onchange=()=>{lighting();persist()};
  light.oninput=()=>{
    if(night.checked)nightBrightness=Number(light.value);
    else dayBrightness=Number(light.value);
    lighting();
  };
  light.onchange=()=>persist();
  final.onchange=()=>{redrawDeck();persist();};
  show.onchange=()=>persist();
  choose.onclick=()=>file.click();
  remove.onclick=()=>persist('remove');

  const canvas=$('portraitCrop'),zoom=$('portraitZoom'),size=canvas.width;
  const ctx=canvas.getContext('2d',{alpha:false});
  let image=null,url='',x=0,y=0,drag=null;
  function closeEditor(){
    if(url)URL.revokeObjectURL(url);
    url='';image=null;drag=null;
    ctx.clearRect(0,0,size,size);
    visible('portraitEditor',false);
    visible('portraitActions',true);
  }
  function draw(){
    if(!image)return;
    const span=Math.min(image.naturalWidth,image.naturalHeight)/Number(zoom.value);
    x=bounded(x,span/2,image.naturalWidth-span/2);
    y=bounded(y,span/2,image.naturalHeight-span/2);
    ctx.fillStyle='#081524';ctx.fillRect(0,0,size,size);
    ctx.imageSmoothingQuality='high';
    ctx.drawImage(image,x-span/2,y-span/2,span,span,0,0,size,size);
  }
  function move(dx,dy){
    if(!image)return;
    const unit=Math.min(image.naturalWidth,image.naturalHeight)/(Number(zoom.value)*canvas.clientWidth);
    x-=dx*unit;y-=dy*unit;
    draw();
  }
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);
    drag=e;
  };
  canvas.onpointermove=e=>{
    if(drag?.pointerId!==e.pointerId)return;
    move(e.clientX-drag.clientX,e.clientY-drag.clientY);
    drag=e;
  };
  canvas.onlostpointercapture=canvas.onpointercancel=canvas.onpointerup=()=>{drag=null;};
  canvas.onkeydown=e=>{
    const dir={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];
    if(!dir)return;
    e.preventDefault();
    const step=e.shiftKey?12:3;
    move(dir[0]*step,dir[1]*step);
  };
  zoom.oninput=draw;
  async function openImage(source){
    if(!source||choose.disabled)return;
    closeEditor();
    if(!['image/png','image/jpeg','image/webp'].includes(source.type)||source.size>32*1024**2){
      note('Choose a PNG, JPG or WebP screenshot up to 32 MB. A .chf preset has no picture.');
      return;
    }
    note('');
    const candidate=new Image();
    candidate.src=url=URL.createObjectURL(source);
    try{
      await candidate.decode();
      if(candidate.src!==url)return;
      if(candidate.naturalWidth*candidate.naturalHeight>40000000)throw Error();
      image=candidate;
      x=image.naturalWidth/2;y=image.naturalHeight/2;zoom.value='1';
      visible('portraitEditor',true);
      visible('portraitActions',false);
      draw();
      canvas.focus({preventScroll:true});
      $('portraitEditor').scrollIntoView({block:'nearest'});
    }catch{
      if(candidate.src!==url)return;
      closeEditor();
      note('Could not read that image. Choose a screenshot up to 40 megapixels.');
    }
  }
  file.onchange=()=>{const source=file.files[0];file.value='';openImage(source);};
  dialog.addEventListener('paste',e=>{
    const source=[...e.clipboardData.files].find(f=>f.type.startsWith('image/'));
    if(source){e.preventDefault();openImage(source);}
  });
  save.onclick=()=>{if(image)persist('replace',canvas.toDataURL('image/jpeg',.9).split(',')[1]);};
  $('cancelPortrait').onclick=()=>{closeEditor();choose.focus();};
  dialog.addEventListener('close',closeEditor);
  persist('load');
}
