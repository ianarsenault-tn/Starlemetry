"""Build the paired MFD's top-down WebP scans. Only the current hull goes over the network."""
import base64
import json
import math
import os
from zipfile import ZipFile, ZipInfo

from playwright.sync_api import sync_playwright
from build_live import bundle, HERE, ROOT, read


def render():
    refs = json.loads(read('ship-references.json'))
    scans = {name: refs['sharedScans'].get(scan, scan) for name, scan in refs['classes'].items()}
    angles = dict.fromkeys(scans.values(), [0, math.pi / 2])
    for row in json.loads(read('ground-vehicles.json')):
        angles[row['scan']] = row['angle']
        scans[row['id']] = row['scan']
    result = HERE / 'touch-hulls.zip'
    draft = ROOT / '.build' / 'touch-hulls.zip'
    script = bundle()
    with sync_playwright() as pw, ZipFile(draft, 'w') as archive:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROME', r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                                     headless=True, args=['--enable-unsafe-swiftshader', '--disable-background-networking'])
        page = browser.new_page()
        page.set_content('<canvas></canvas>')
        page.add_script_tag(content=script)
        page.evaluate("""()=>{
            const renderer=window.createHangar(),stage=document.querySelector('canvas');
            const out=document.createElement('canvas');
            out.width=out.height=384;
            const ctx=out.getContext('2d');
            ctx.imageSmoothingQuality='high';
            window.scan=([data,angle])=>{
                renderer.render(Uint8Array.from(atob(data),v=>v.charCodeAt(0)),stage,...angle,1,true);
                ctx.clearRect(0,0,384,384);
                ctx.drawImage(stage,0,0,384,384);
                return out.toDataURL('image/webp',.88);
            };
        }""")
        archive.writestr(ZipInfo('classes.json'),json.dumps(scans,sort_keys=True))
        for key,angle in sorted(angles.items()):
            data = (ROOT / 'Models' / 'Fleet' / (key+'.glb')).read_bytes()
            url = page.evaluate('args=>scan(args)',[base64.b64encode(data).decode('ascii'),angle])
            assert url.startswith('data:image/webp;base64,') and len(url)>850, key
            archive.writestr(ZipInfo(key+'.webp'),base64.b64decode(url.split(',')[1]))
        browser.close()
    draft.replace(result)
    print(len(scans),'vehicle classes,',len(angles),'distinct hulls,',result.stat().st_size,'bytes')


if __name__ == '__main__':
    render()
