// Only read telemetry here. A foreground transition cancels the background
// wait, never repeats a game command and never overlaps two reads on one link.
function mobilePolling(){
  let cycle=null;
  function stop(){
    clearTimeout(cycle?.timer);
    cycle=null;
  }
  async function run(c){
    if(c!==cycle||c.busy)return;
    c.busy=true;
    const revision=c.revision;
    const current=()=>cycle===c&&revision===c.revision&&!document.hidden;
    const delay=await c.read(current);
    if(cycle!==c)return;
    c.busy=false;
    if(delay===null){stop();return}
    if(!document.hidden&&revision!==c.revision){run(c);return}
    c.timer=setTimeout(()=>run(c),document.hidden?5000:delay);
  }
  function start(read){
    stop();
    cycle={read,busy:false,revision:0};
    run(cycle);
  }
  function refresh(){
    if(!cycle||document.hidden)return;
    cycle.revision++;
    clearTimeout(cycle.timer);
    run(cycle);
  }
  document.addEventListener('visibilitychange',()=>{
    if(!document.hidden)refresh();
    else if(cycle&&!cycle.busy){
      const next=cycle;
      clearTimeout(next.timer);
      next.timer=setTimeout(()=>run(next),5000);
    }
  });
  window.addEventListener('pageshow',e=>{if(e.persisted)refresh()});
  return {start,stop};
}
