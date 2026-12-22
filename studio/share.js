// Only the fixed public landing page may leave this view.
function setupShare(){
  const toggle=$('shareStarlemetry'),panel=$('sharePanel'),field=$('shareUrl');
  const url=field.defaultValue,payload={title:'Starlemetry',url};
  $('visitStarlemetry').href=url;
  $('sendStarlemetry').hidden=!navigator.share||(navigator.canShare&&!navigator.canShare(payload));
  function expand(open){
    panel.hidden=!open;
    toggle.setAttribute('aria-expanded',String(open));
    write('shareResult','');
    if(open)panel.scrollIntoView({block:'nearest'});
  }
  toggle.onclick=()=>expand(panel.hidden);
  $('preferences').addEventListener('close',()=>expand(false));
  field.onclick=()=>field.select();
  $('copyStarlemetry').onclick=async()=>{
    try{
      await navigator.clipboard.writeText(url);
      write('shareResult','Link copied. Paste it into a message to your friend.');
    }catch{
      field.focus();field.select();
      write('shareResult','Link selected. Press Ctrl+C or use Copy to share it.');
    }
  };
  $('sendStarlemetry').onclick=async()=>{
    write('shareResult','');
    try{await navigator.share(payload)}
    catch(error){
      if(error.name!=='AbortError')write('shareResult','Sharing unavailable. Use Copy link instead.');
    }
  };
}
