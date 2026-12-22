// Only the live receiver calls this. The SDK omits the whole debug block
// when disabled. Missing network, server or GPU values alone are normal.
function setupPerformanceNotice(){
  const card=$('debugNotice'),dismiss=$('dismissDebug');
  dismiss.insertAdjacentHTML('beforeend',closeIcon);
  let missingSince=null,shownAt=null,dismissed=false;
  function hide(){
    dismissed=true;
    card.hidden=true;
  }
  dismiss.onclick=hide;
  return (sample,now)=>{
    if(sample.status!=='online'||sample.performance!=null){
      missingSince=shownAt=null;
      if(!card.hidden)card.hidden=true;
      if(sample.performance!=null||sample.status==='off'||sample.status==='connecting')dismissed=false;
      return;
    }
    if(dismissed)return;
    missingSince??=now;
    if(now-missingSince<2000)return;
    // Keep setup help out of critical flight views and the recorder's notices.
    if(body.classList.contains('landing')||lastDecision?.phase==='combat'||!$('recNotice').hidden||
        document.hidden||document.querySelector('dialog[open]')){
      if(!card.hidden)card.hidden=true;
      return;
    }
    shownAt??=now;
    if(now-shownAt>=16000&&!card.matches(':hover,:focus-within'))hide();
    else if(card.hidden)card.hidden=false;
  };
}

const debugHint='In Star Citizen, open Options → Comms, FOIP, VR & Head Tracking and set Game Telemetry Debug Info to Yes.';
const touchdownRateHelp='Vertical speed in the last airborne sample. Negative means descending. Amber means the descent exceeded your alert setting.';
const touchdownHelp={
  h2:'Hydrogen remaining for conventional flight and thrusters.',
  qfuel:'Fuel remaining for quantum travel.',
  peak:'Peak acceleration reported by the ship, in multiples of Earth gravity.',
  density:'Mass of the surrounding air in kilograms per cubic metre. Low density means thinner air.',
  hull:'Overall ship health reported by the game. This does not identify damage to individual parts.',
  shield:'Overall shield charge remaining across the ship’s shield faces.'
};

// The same tooltip follows the active dialog into the top layer. A fixed
// position keeps it outside scrolling panels and their clipping boundaries.
function setupFlightHelp(){
  const tip=document.createElement('div');
  tip.id='flightTip';
  tip.setAttribute('role','tooltip');
  tip.setAttribute('popover','manual');
  tip.hidden=true;
  let anchor=null,focus=null,timer;
  function hide(){
    clearTimeout(timer);
    if(!anchor)return;
    if(focus){
      const ids=focus.getAttribute('aria-describedby')?.split(' ').filter(id=>id!==tip.id);
      if(ids?.length)focus.setAttribute('aria-describedby',ids.join(' '));
      else focus.removeAttribute('aria-describedby');
    }
    tip.hidePopover?.();
    tip.hidden=true;
    anchor=focus=null;
  }
  function show(){
    if(!anchor?.isConnected||!anchor.getClientRects().length)return hide();
    const text=body.dataset.phase==='touchdown'&&anchor.dataset.touchdownHelp||anchor.dataset.help;
    if(!text)return hide();
    tip.textContent=text;
    const panel=anchor.closest('dialog');
    (panel||body).append(tip);
    tip.hidden=false;
    tip.showPopover?.();
    place();
    if(focus){
      const before=focus.getAttribute('aria-describedby');
      focus.setAttribute('aria-describedby',before?before+' '+tip.id:tip.id);
    }
  }
  function place(){
    const panel=anchor.closest('dialog')?.getBoundingClientRect();
    const r=anchor.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;
    if(panel&&(r.bottom<=panel.top||r.top>=panel.bottom))return hide();
    const gap=10,below=r.bottom+gap,above=r.top-h-gap;
    let x=r.left+(r.width-w)/2,y=below;
    if(panel&&panel.right+gap*2+w<=innerWidth){
      x=panel.right+gap;
      y=r.top+(r.height-h)/2;
    }else if(below+h>innerHeight-gap||(above>=gap&&anchor.matches('.dial,.trend'))){
      y=above;
      if(above<gap){
        // A large gauge may fill the vertical space on a short display.
        x=r.left>innerWidth-r.right?r.left-w-gap:r.right+gap;
        y=r.top+(r.height-h)/2;
      }
    }
    tip.style.left=bounded(x,gap,innerWidth-w-gap)+'px';
    tip.style.top=bounded(y,gap,innerHeight-h-gap)+'px';
  }
  function target(node){
    if(!(node instanceof Element))return null;
    return node.closest('[data-help]');
  }
  function start(item,keyboardTarget){
    hide();
    if(!item)return;
    anchor=item;focus=keyboardTarget;
    if(focus)show();
    else timer=setTimeout(show,340);
  }
  document.addEventListener('pointermove',event=>{
    if(event.pointerType==='touch'||event.buttons)return;
    const item=target(event.target);
    if(item!==anchor)start(item,null);
  });
  document.addEventListener('pointerout',event=>{
    if(anchor&&!focus&&target(event.relatedTarget)!==anchor)hide();
  });
  document.addEventListener('focusin',event=>{
    start(event.target.matches(':focus-visible')?target(event.target):null,event.target);
  });
  document.addEventListener('keydown',event=>{
    if(event.key==='Escape'&&anchor){
      hide();
      // Preserve the usual Escape shortcut for closing a dialog.
      if(!document.querySelector('dialog[open]'))event.stopPropagation();
    }
  },true);
  // Keyboard focus can scroll a dialog just after focusin. Follow the
  // focused control, but hide a mouse tip once it moves out from under it.
  document.addEventListener('scroll',()=>{
    if(focus)return place();
    if(anchor&&(!tip.hidden||!anchor.matches(':hover')))hide();
  },true);
  for(const type of ['pointerdown','focusout','close','visibilitychange'])
    document.addEventListener(type,hide,true);
  window.addEventListener('resize',hide);
  window.addEventListener('blur',hide);
  return hide;
}
