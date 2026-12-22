"""Render a synthetic trip, one frame at a time, using the shipping WebGL and DOM.
No telemetry or live game is used for this video.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess,os
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Starlemetry-flight.mp4'
assert not OUT.exists(),'Choose a new output name to keep the previous render'
fps=24
# Use a deterministic clock inside a private, offline render of the page.
frame="""seconds=>{
  if(seconds>=3){simTime=Math.min(seconds-3,66); sampleFrame();}
  clock=seconds;
  shift=.03+seconds*.006;
  angle=.44+seconds*.061;
  const fly=Math.sin(Math.PI*Math.min(1,seconds/20))**2;
  zoom=1+.22*fly;
  pitch=.49+.16*fly;
  light=.61+.22*fly;
  engine.draw(model,camera());
}"""
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
          headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
    page=browser.new_page(viewport={'width':1920,'height':1080})
    page.on('pageerror',lambda e:print(e,flush=True))
    page.add_init_script("window.requestAnimationFrame=()=>1;")
    page.goto((ROOT/'Starlemetry.html').as_uri()+'#Stanton/Port-Tressler')
    page.add_script_tag(content=(ROOT/'checks/samples.js').read_text('utf8'))
    page.wait_for_function('!!model&&!!orbit',polling=70)
    page.add_style_tag(content='*{animation:none!important;transition:none!important}')
    assert page.locator('h1').inner_text()=='Port Tressler'
    proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-f','image2pipe','-framerate',str(fps),
       '-vcodec','mjpeg','-i','-','-an','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p',
       '-movflags','+faststart','-n',str(OUT)],stdin=subprocess.PIPE)
    try:
        for i in range(72*fps):
            page.evaluate(frame,i/fps)
            proc.stdin.write(page.screenshot(type='jpeg',quality=96,timeout=8000))
            if i%(fps*6)==0:print('Rendered second',i//fps,flush=True)
    finally:
        proc.stdin.close()
        rc=proc.wait()
        browser.close()
    assert rc==0
