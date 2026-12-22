function setupSettings(){
  const dialog=$('preferences'),nav=dialog.querySelector('nav'),tabs=[...nav.children];
  function activate(tab,focus=false){
    hideFlightHelp();
    if(!$('sharePanel').hidden)$('shareStarlemetry').click();
    for(const button of tabs){
      const selected=button===tab,pane=$(button.getAttribute('aria-controls'));
      button.setAttribute('aria-selected',String(selected));
      button.tabIndex=selected?0:-1;
      pane.hidden=!selected;
      if(selected)pane.scrollTop=0;
    }
    if(focus)tab.focus();
  }
  for(const button of tabs)button.onclick=()=>activate(button);
  nav.onkeydown=e=>{
    const i=tabs.indexOf(e.target),n=tabs.length;
    const to={ArrowUp:i-1,ArrowLeft:i-1,ArrowRight:i+1,ArrowDown:i+1,Home:0,End:n-1}[e.key];
    if(!Number.isInteger(to))return;
    e.preventDefault();activate(tabs[(to+n)%n],true);
  };
  const small=matchMedia('(max-width:700px),(max-height:520px)');
  const orient=()=>nav.setAttribute('aria-orientation',small.matches?'horizontal':'vertical');
  orient();small.addEventListener('change',orient);
  $('quickPair').setAttribute('aria-label','Manage paired display');
  $('quickPair').onclick=()=>$('openTouch').click();
  $('prefsActions').onclick=()=>{dialog.close();actionDeck.open()};
  $('prefsSignal').onclick=()=>{dialog.close();$('signal').click()};
  dialog.addEventListener('close',()=>activate(tabs[0]));
  dialog.addEventListener('paste',e=>{
    if([...e.clipboardData.files].some(f=>f.type.startsWith('image/')))activate($('tabPersonalization'));
  },true);
}
