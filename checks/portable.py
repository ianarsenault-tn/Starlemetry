"""Check every asset, then run a sample extraction with no game or shared runtime."""
import hashlib, json, os, subprocess, tempfile, zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from integration import ROOT, PROOF, CHROME, bridge_url

archive=ROOT/'dist/Starlemetry-Windows-x64.zip'
prefix='Starlemetry/Resources/'
def check_files(tmp):
    with archive.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==archive.with_suffix('.zip.sha256').read_text().split()[0]
    expected={prefix+name:sha for sha,name in (row.split('  ',1) for row in
        (ROOT/'tools/assets.sha256').read_text('utf8').splitlines())}
    ref=json.loads((ROOT/'studio/ship-references.json').read_text('utf8'))
    hull=ref['classes']['DRAK_Cutlass_Black']
    sample={prefix+'Models/Hurston.glb',prefix+'Models/microTech.glb',prefix+f'Models/Fleet/{hull}.glb'}
    with zipfile.ZipFile(archive) as z:
        assert len(set(z.namelist()))==len(z.namelist())
        assert prefix+'Ship-review.html' not in z.namelist()
        assert b'Compare models' not in z.read(prefix+'Starlemetry.html')
        scans=set(ref['classes'].values())-set(ref['sharedScans'])
        scans.update(row['scan'] for row in json.loads((ROOT/'studio/ground-vehicles.json').read_bytes()))
        assert {prefix+f'Models/Fleet/{key}.glb' for key in scans}=={
            n for n in z.namelist() if n.startswith(prefix+'Models/Fleet/')}
        assert set(expected)=={n for n in z.namelist() if n.endswith('.glb')}
        assert sample<=set(expected)
        for n in z.namelist():
            assert n.startswith('Starlemetry/') and '..' not in Path(n).parts
            assert not n.lower().endswith(('.ctm','.ndjson','instruments.json','display.json','action-pins.json','.tmp','.log','.env'))
            if n in expected:
                with z.open(n) as model:
                    assert hashlib.file_digest(model,'sha256').hexdigest()==expected[n],n
                if n not in sample:continue
            z.extract(n,tmp)
        print('PASS ZIP digest, all',len(expected),'models and CRCs, resources and notices',flush=True)

def run():
    with tempfile.TemporaryDirectory(dir=ROOT/'.build') as tmp:
        check_files(tmp)
        home=Path(tmp)/'Starlemetry'
        env=dict(os.environ,TMP=tmp,TEMP=tmp,DOTNET_ROOT=tmp,DOTNET_ROOT_X64=tmp,
                 DOTNET_MULTILEVEL_LOOKUP='0',DOTNET_BUNDLE_EXTRACT_BASE_DIR=str(Path(tmp)/'runtime'))
        # The working directory is intentionally different from the folder containing the EXE.
        proc=subprocess.Popen([str(home/'Starlemetry.exe'),'--simulator','--no-browser'],env=env,cwd=tmp,
                              stdout=subprocess.PIPE,stdin=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            url=bridge_url(proc)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
                p=browser.new_page(viewport=dict(width=1366,height=768))
                errors=[]
                p.on('pageerror',lambda e:errors.append(str(e)))
                p.on('response',lambda r:errors.append((r.status,r.url)) if r.status>=400 else None)
                p.goto(url)
                assert p.request.get(url+'Ship-review.html').status==404
                expect(p.locator('#space')).to_have_attribute('data-loaded','Models/microTech.glb')
                p.locator('#flightSettings').click()
                with p.expect_popup() as popup:p.locator('#playerGuide').click()
                help=popup.value
                help.wait_for_load_state()
                expect(help.locator('h1')).to_have_count(3)
                assert help.evaluate('[...document.images].every(i=>i.naturalWidth>0) && [...document.querySelectorAll("nav a")].every(a=>document.getElementById(a.hash.slice(1)))')
                for label,anchor in [('First launch','first-launch'),('Connect','connect-to-star-citizen'),('Exit','close-starlemetry')]:
                    help.locator('nav').get_by_text(label,exact=True).click()
                    expect(help.locator('#'+anchor)).to_be_in_viewport()
                expect(help.locator('main')).to_contain_text('Save & exit')
                help.get_by_role('link',name='Action deck',exact=True).click()
                expect(help.locator('#use-the-action-deck')).to_be_in_viewport()
                help.get_by_role('link',name='Share',exact=True).click()
                expect(help.locator('#share-starlemetry')).to_be_in_viewport()
                help.get_by_text('Ship layouts',exact=True).click()
                expect(help.locator('#give-each-ship-its-own-instruments')).to_be_in_viewport()
                help.screenshot(path=PROOF/'help.jpg',type='jpeg',quality=91)
                help.close()
                p.keyboard.press('Escape')
                p.locator('#rehearse').click();p.locator('#pause').click();p.locator('#advance').click()
                expect(p.locator('#shipPlan')).to_have_attribute('data-ship','DRAK_Cutlass_Black')
                p.keyboard.press('i')
                p.locator('#layoutAction').click()
                expect(p.locator('#layoutStatus')).to_have_text('Layout saved on this PC')
                p.keyboard.press('Escape')
                p.locator('#exitLauncher').click()
                p.locator('#confirmExit').click()
                assert proc.wait(timeout=6)==0
                p=browser.new_page()
                p.goto((home/'START HERE.html').as_uri())
                p.set_viewport_size(dict(width=360,height=740))
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth && [...document.images].every(i=>i.naturalWidth>0)')
                assert not errors,errors
                browser.close()
                print('PASS isolated portable launcher, dashboard, in-app and offline help, hull and ship layout',flush=True)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)

if __name__=='__main__':run()
