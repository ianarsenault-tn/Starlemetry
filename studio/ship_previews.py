"""Refresh the top-down Fleet thumbnails using the active holograms."""
import json, os
from playwright.sync_api import sync_playwright
from catalog import ROOT, HERE

def render():
    refs=json.loads((HERE/'ship-references.json').read_bytes())
    scans=[key for key in refs['models'] if key not in refs['sharedScans']]
    previews={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
            headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking'])
        page=browser.new_page()
        page.goto((ROOT/'Starlemetry.html').as_uri())
        page.evaluate("""()=>{
          pause(true);
          const renderer=window.createHangar(),stage=document.createElement('canvas');
          const out=document.createElement('canvas');
          out.width=out.height=112;
          document.body.append(stage);
          stage.style.cssText='width:350px;height:350px;position:fixed;inset:0';
          const ctx=out.getContext('2d');
          ctx.imageSmoothingQuality='high';
          window.thumbnail=async scan=>{
            renderer.render(await getScan({scan}),stage,0,Math.PI/2,1,true);
            ctx.clearRect(0,0,112,112);
            ctx.drawImage(stage,0,0,112,112);
            return out.toDataURL('image/webp',.85);
          };
        }""")
        for scan in scans:
            image=page.evaluate('scan=>thumbnail(scan)',scan)
            assert image.startswith('data:image/webp') and len(image)>540,scan
            previews[scan]=image
        browser.close()
    (HERE/'ship-previews.json').write_text(json.dumps(previews,indent=2)+'\n',encoding='ascii')
    print('Rendered',len(previews),'ship thumbnails')

if __name__=='__main__':render()
