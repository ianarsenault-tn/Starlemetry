"""Check every asset, then run a sample extraction with no game or shared runtime."""
import hashlib, json, os, re, struct, subprocess, tempfile, zipfile
from pathlib import Path
import argparse, time
from contextlib import contextmanager
from playwright.sync_api import sync_playwright, expect
from integration import ROOT, PROOF, CHROME, VERSION, bridge_url

DEFAULT_ARCHIVE=ROOT/'dist'/VERSION/'Starlemetry-Windows-x64.zip'
prefix='Starlemetry/Resources/'
def check_files(tmp,archive=DEFAULT_ARCHIVE,full=False,version=VERSION):
    with archive.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=archive.with_suffix('.zip.sha256').read_text().split()[0]:
        raise ValueError('Archive checksum mismatch')
    print(f'Checking against Starlemetry {version} | {archive} | SHA-256 {digest}',flush=True)
    expected={prefix+name:sha for sha,name in (row.split('  ',1) for row in
        (ROOT/'tools/assets.sha256').read_text('utf8').splitlines())}
    ref=json.loads((ROOT/'studio/ship-references.json').read_text('utf8'))
    first=next(row['id'] for row in json.loads((ROOT/'studio/ships.json').read_bytes()) if not row.get('extra'))
    sample={prefix+'Models/'+name+'.glb' for name in ('Hurston','Crusader','ArcCorp','microTech','Wala','Stanton/Port-Tressler')}
    for ship in [first,'DRAK_Cutlass_Black']:
        hull=ref['classes'][ship]
        sample.add(prefix+'Models/Fleet/'+ref['sharedScans'].get(hull,hull)+'.glb')
    with zipfile.ZipFile(archive) as z:
        assert len(set(z.namelist()))==len(z.namelist())
        assert prefix+'Ship-review.html' not in z.namelist()
        assert prefix+'Station-review.html' not in z.namelist()
        for file in (prefix+'Starlemetry.html','Starlemetry/START HERE.html'):
            raw=z.read(file)
            marker=(f'<title>Starlemetry {version} ' if file.startswith(prefix) else
                    f'<meta name="starlemetry-version" content="{version}">')
            if marker.encode() not in raw:raise ValueError(f'Expected version {version} in {file}')
            if full and file.startswith(prefix) and raw!=(ROOT/'Starlemetry.html').read_bytes():
                raise ValueError('Dashboard differs from the build used by the offline flight checks')
            content=raw.lower()
            # Check the retired label without flagging "fastest flight" or "latest flight".
            assert not re.search(rb'\btest flight',content),(file,'Test flight')
            for obsolete in (b'compare models', b'station review', b'end test',
                             b'test this ship', b'test vehicle', b'next phase', b'rehearsalsample', b'advancedemo', b'mfpractice', b'actionpractice'):
                assert obsolete not in content,(file,obsolete)
        scans=set(ref['classes'].values())-set(ref['sharedScans'])
        scans.update(row['scan'] for row in json.loads((ROOT/'studio/ground-vehicles.json').read_bytes()))
        assert {prefix+f'Models/Fleet/{key}.glb' for key in scans}=={
            n for n in z.namelist() if n.startswith(prefix+'Models/Fleet/')}
        assert set(expected)=={n for n in z.namelist() if n.endswith('.glb')}
        assert sample<=set(expected)
        for n in z.namelist():
            assert n.startswith('Starlemetry/') and '..' not in Path(n).parts
            assert 'touch-keys/' not in n.lower()
            assert not n.lower().endswith(('touch-device.bin','.ctm','.ndjson','instruments.json','display.json','action-pins.json','pilot.json','mfd.json','workspaces.json','flight-settings.json','companion.json','journal.json','updates.json','.tmp','.log','.env'))
            if n in expected:
                with z.open(n) as model:
                    assert hashlib.file_digest(model,'sha256').hexdigest()==expected[n],n
                if not full and n not in sample:continue
            z.extract(n,tmp)
        print('PASS ZIP digest, all',len(expected),'models and CRCs, resources and notices',flush=True)

@contextmanager
def extracted_build():
    folder=tempfile.TemporaryDirectory(prefix='starlemetry-',dir=os.environ.get('STARLEMETRY_TEST_TEMP') or ROOT/'.build')
    try:
        yield folder.name
    finally:
        # The last workerd child can still hold its SQLite file just after
        # Wrangler exits on Windows. Never ignore a persistent cleanup error.
        for attempt in range(30):
            try:
                folder.cleanup()
                break
            except PermissionError as error:
                if getattr(error,'winerror',0)!=32 or attempt==29:raise
                time.sleep(.2)

def run(archive=DEFAULT_ARCHIVE,after=None):
    (ROOT/'.build').mkdir(exist_ok=True)
    with extracted_build() as tmp:
        check_files(tmp,archive,full=after is not None)
        home=Path(tmp)/'Starlemetry'
        with (home/'Starlemetry.exe').open('rb') as app:
            app.seek(0x3c)
            header,=struct.unpack('<I',app.read(4))
            app.seek(header)
            assert app.read(4)==b'PE\0\0'
            app.seek(header+24+68)  # Subsystem in the PE optional header
            assert struct.unpack('<H',app.read(2))[0]==2, 'Expected a GUI launcher without a console window'
        print('PASS Windows GUI subsystem, no console window',flush=True)
        print('Launcher:',home/'Starlemetry.exe',flush=True)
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
                assert p.request.get(url+'Station-review.html').status==404
                expect(p.locator('#rehearse,#advance,#stop,#tryShip,#compare')).to_have_count(0)
                expect(p.locator('#space')).to_have_attribute('data-loaded','Models/microTech.glb')
                p.keyboard.press('v')
                expect(p.locator('#mfGrid button')).to_have_count(12)
                expect(p.locator('#mfPractice,#actionPractice')).to_have_count(0)
                p.locator('#mfClose').click()
                p.locator('#quickFlights').click()
                expect(p.locator('#flightsPanel')).to_be_visible()
                p.keyboard.press('Escape')
                p.locator('#openMap').click()
                expect(p.locator('#mapOverlay')).to_have_attribute('data-loaded','Stanton',timeout=15000)
                for place,asset in [('Wiley Flats','Wala'),('Port Tressler','Stanton/Port-Tressler')]:
                    p.locator('#mapSearch').fill(place)
                    p.locator('#mapSearch').press('Enter')
                    expect(p.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/'+asset+'.glb',timeout=15000)
                    expect(p.locator('#mapNotice')).to_be_empty()
                p.keyboard.press('Escape')
                p.locator('#flightSettings').click()
                version=VERSION
                expect(p.locator('#appVersion')).to_have_text('Starlemetry '+version)
                assert p.title().startswith('Starlemetry '+version+' · ')
                with p.expect_popup() as popup:p.locator('#playerGuide').click()
                help=popup.value
                help.wait_for_load_state()
                expect(help.locator('h1')).to_have_count(3)
                assert help.evaluate('[...document.images].every(i=>i.naturalWidth>0) && [...document.querySelectorAll("nav a")].every(a=>document.getElementById(a.hash.slice(1)))')
                for label,anchor in [('First launch','first-launch'),('Backup','back-up-and-restore-settings'),('Connect','connect-to-star-citizen'),('Exit','close-starlemetry'),
                                     ('Vehicle MFD','use-the-vehicle-mfd'),('Pair a device','pair-a-phone-or-tablet'),('RSI profile','load-an-rsi-profile')]:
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
                # A selection made before startup settings arrive must stay on that ship.
                pending=[]
                p.route('**/api/instruments',lambda route:pending.append(route),times=1)
                p.reload(wait_until='domcontentloaded')
                p.locator('#browseShips').click()
                p.locator('#shipSearch').fill('DRAK_Cutlass_Black')
                expect(p.locator('#shipViewer')).to_have_attribute('data-ship','DRAK_Cutlass_Black')
                p.locator('#editShipLayout').click()
                expect(p.locator('#layoutScope')).to_be_disabled()
                pending.pop().continue_()
                expect(p.locator('#layoutScope')).to_be_enabled()
                expect(p.locator('#layoutScope')).to_have_value('DRAK_Cutlass_Black')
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

        if after:
            after(home)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path,default=DEFAULT_ARCHIVE)
    run(parser.parse_args().archive.resolve())
