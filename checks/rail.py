"""Measure the actual viewport anchor and every tab across instrument screens."""
import os
from unittest.mock import patch
from playwright.sync_api import sync_playwright
from integration import CHROME,PROOF,child,bridge_url
from portable import extracted_build

geometry="""nav=>{
  const rect=e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height].map(Math.round)};
  const hit=e=>{const [x,y,w,h]=rect(e);return !w||!h||e.contains(document.elementFromPoint(x+w/2,y+h/2))};
  const [x,y,w,h]=rect(nav);
  const elements=[...nav.closest('header,.mfTop,.mapBar').querySelectorAll('button,.brand,.mfBrand,.adHeading,#mapTrail')];
  const outside=elements.filter(e=>{
    const [a,b,c,d]=rect(e);
    return c&&d&&getComputedStyle(e).visibility!=='hidden'&&(
      a< -1||a+c>innerWidth+1||b< -1||!hit(e)||(!nav.contains(e)&&a<x+w&&a+c>x&&b<y+h&&b+d>y));
  }).map(e=>[e.id||e.className||e.dataset.screen||e.title,...rect(e)]);
  return {frame:rect(nav),buttons:[...nav.children].map(rect),outside}
}"""

def measure(p,width,height,strict=True):
    p.set_viewport_size(dict(width=width,height=height))
    head='.top'
    frames=[]
    for mode,nxt in zip(('flight','vehicle','combat','map','deck'),('vehicle','combat','map','deck','flight')):
        bar=p.locator(head+' .viewBar')
        bar.wait_for()
        p.wait_for_timeout(220)
        rect=bar.evaluate(geometry)
        if width in [2516,1440,1280,390]:
            p.screenshot(path=PROOF/f'{mode}-{width}.png',clip=dict(x=0,y=0,width=width,height=165))
        frames.append(rect)
        target=bar.locator(f'[data-screen={nxt}]')
        target.click(timeout=2500,force=not strict)
        head={'vehicle':'#mfd','combat':'#mfd','map':'#starMap','deck':'#actionDeck','flight':'.top'}[nxt]
    print(width,[r['frame'] for r in frames],[(i,r['outside']) for i,r in enumerate(frames) if r['outside']],flush=True)
    if strict:
        assert all(r['buttons']==frames[0]['buttons'] and not r['outside'] for r in frames)
        x,y,w,h=frames[0]['frame']
        assert abs(2*x+w-width)<=1 and y>=0

if __name__=='__main__':
    with extracted_build() as tmp,patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/bundle'),child(os.environ['STARLEMETRY_EXE'],'--no-browser','--simulator') as app,sync_playwright() as engine:
        browser=engine.chromium.launch(executable_path=CHROME,headless=True)
        p=browser.new_page(device_scale_factor=.7)
        p.on('pageerror',lambda e:print(e.stack,flush=True))
        p.set_default_timeout(3400)
        p.goto(bridge_url(app))
        for w,h in [(2516,938),(1920,1080),(1440,900),(1366,768),(1280,720),(1024,768),(820,1180),(667,375),(390,844),(320,640)]:
            measure(p,w,h,not os.getenv("MEASURE_ONLY"))
        browser.close()
