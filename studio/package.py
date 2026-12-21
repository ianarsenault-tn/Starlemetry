"""Embed the four GLBs and the front end into a single file for offline use."""
import base64, os
from branding import branded
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
NAMES=['Hurston','Crusader','ArcCorp','microTech']
ROMAN=['I','II','III','IV']
def text(name):return (HERE/name).read_text(encoding='utf8')
def package():
    html=branded(text('atlas.html')).replace('/*RENDERER*/',text('renderer.js')).replace('/*VIEWER*/',text('viewer.js'))
    nav,blocks=[],[]
    with sync_playwright() as p:
        path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        browser=p.chromium.launch(executable_path=path,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        pg=browser.new_page()
        pg.set_content('<canvas width="144" height="144"></canvas>')
        pg.add_script_tag(content=text('renderer.js')+text('viewer.js').split('const $=')[0])
        pg.evaluate("window.c=document.querySelector('canvas');window.r=makeRenderer(c);void(0)")
        for i,name in enumerate(NAMES):
            data=base64.b64encode((ROOT/'Models'/(name+'.glb')).read_bytes()).decode()
            blocks.append(f'<script type="application/octet-stream" id="world-{i}">{data}</script>')
            thumb=pg.evaluate("""async ([i,data])=>{
              const m=await r.readModel(data),w=worlds[i];
              r.draw(m,{k:i,angle:w.yaw,haze:w.haze,pitch:w.pitch,tilt:w.tilt,radius:.465,cx:.5,cy:.5,light:w.sun+.13,shift:.05,zoom:1,clouds:1});
              const url=c.toDataURL('image/webp',.91);
              r.dispose(m);return url
            }""",[i,data])
            nav.append(f'<button type="button" class="world" aria-pressed="false"><img src="{thumb}" alt=""><span><span class="label">Stanton {ROMAN[i]}</span><b>{name}</b></span></button>')
        browser.close()
    target=ROOT/'Stanton-preview.html'
    target.write_text(html.replace('<!--WORLDS-->',''.join(nav)).replace('<!--MODELS-->',''.join(blocks)),encoding='utf8')
    print(target,target.stat().st_size)

if __name__=='__main__':
    package()
