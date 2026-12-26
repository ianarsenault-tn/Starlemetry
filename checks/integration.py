"""Loopback-only end-to-end tests. Run from the project root with the simulator built.
No game required. The test never supplies a real telemetry passphrase.
"""
from pathlib import Path
from contextlib import contextmanager
from playwright.sync_api import sync_playwright,expect
import os,sys,subprocess,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[1]
from xml.etree import ElementTree
VERSION=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
PROOF=Path(os.environ.get('STARLEMETRY_PROOF',ROOT/'output'/'playwright'))
PROOF.mkdir(parents=True,exist_ok=True)
CHROME=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe')

def load_samples(page):
    # A fresh page must not carry a hidden flight simulation or review toolbar.
    assert page.locator('#rehearse,#advance,#stop,#tryShip,#compare').count()==0
    assert page.evaluate("typeof rehearsalSample==='undefined' && typeof advanceDemo==='undefined'")
    page.add_script_tag(content=(ROOT/'checks/samples.js').read_text('utf8'))

@contextmanager
def child(path,*args):
    if path=='Starlemetry.exe':
        path=os.environ.get('STARLEMETRY_EXE',path)
    p=subprocess.Popen([str(ROOT/path),*args],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                       text=True,creationflags=subprocess.CREATE_NO_WINDOW)
    try:yield p
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(timeout=5)

def bridge_url(proc,expected=VERSION):
    found=None
    for line in proc.stdout:
        if line.startswith('Starlemetry '):found=line.split()[1]
        if line.startswith('http://127.0.0.1:'):
            if found!=expected:
                raise RuntimeError(f'Expected Starlemetry {expected}, got {found} from {proc.args[0]}. Check STARLEMETRY_EXE.')
            return line.strip()
    raise RuntimeError("Bridge stopped unexpectedly")
def check_denied(url,path,headers):
    try:urllib.request.urlopen(urllib.request.Request(url+path,headers=headers),timeout=3)
    except urllib.error.HTTPError as e:
        assert e.code==403
    else:raise AssertionError('Missing access check')
def run(browser):
    pg=browser.new_page(viewport={'width':1536,'height':864})
    # Avoid starting an introduction for the developer's remembered phone.
    # Real pairing is covered in mfd.py and direct_mfd.py with isolated profiles.
    pg.route('**/api/touch',lambda r:r.fulfill(json={'hosts':[],'session':None,'remembered':False}))
    pg.set_default_timeout(6500)
    errors=[]
    pg.on('response',lambda r:errors.append((r.status,r.url.split('/')[-1])) if r.status>=400 else None)
    pg.on('pageerror',lambda e: errors.append(str(e)))
    pg.on('console',lambda e:errors.append((e.text[:200],e.location.get('url','').split('/')[-1])) if e.type=='error' else None)
    def check(id,value):
        expect(pg.locator('#'+id)).to_have_text(value,timeout=6000)
    def mode(name):
        expect(pg.locator('body')).to_have_attribute('data-mode',name,timeout=6000)
    def phase(name):
        expect(pg.locator('body')).to_have_attribute('data-phase',name,timeout=6000)
    def loaded(file):
        expect(pg.locator('#space')).to_have_attribute('data-loaded','Models/'+file+'.glb')
    def snapshot(name):
        pg.wait_for_timeout(510)
        pg.screenshot(path=str(PROOF/(name+'.jpg')),type='jpeg',quality=91)
    def click(name):
        pg.get_by_role('button',name=name,exact=True).click()
    with child('Starlemetry.exe','--no-browser') as bridge:
        url=bridge_url(bridge)
        check_denied(url,'api/stream',{})
        check_denied(url,'',{'Origin':'http://example.invalid'})
        check_denied(url,'',{'Host':'example.invalid'})
        pg.goto(url,wait_until='domcontentloaded')
        loaded('microTech')
        mode('atlas')
        assert 'Telemetry connection' in pg.locator('body').aria_snapshot()
        click('Telemetry connection')
        expect(pg.locator('#phrase')).to_have_attribute('type','password')
        expect(pg.locator('#phrase')).to_be_visible()
        snapshot('connect')
        pg.keyboard.press('Escape')
        pg.goto(url+'#Stanton/Baijini-Point')
        pg.reload(wait_until='domcontentloaded')
        loaded('Stanton/Baijini-Point')
        expect(pg.get_by_role('link',name='Station review')).to_have_count(0)
        assert pg.request.get(url+'Station-review.html').status==404
        expect(pg.locator('#source')).to_be_visible()
        click('Flyby')
        pg.keyboard.press('Escape')
        loaded('Stanton/Baijini-Point')
        pg.goto('about:blank')
    print('PASS production launcher, setup, browser access and station flyby',flush=True)
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as server,child('Starlemetry.exe','--no-browser','--simulator') as bridge:
        assert 'ready' in server.stdout.readline()
        def send(name):
            server.stdin.write(name+'\n')
            server.stdin.flush()
        pg.goto(bridge_url(bridge),wait_until='domcontentloaded')
        loaded('microTech')
        click('Telemetry connection')
        assert 'Start simulator' in pg.locator('dialog[open]').aria_snapshot()
        expect(pg.locator('#phrase')).to_be_hidden()
        click('Start simulator')
        mode('standby')
        check('title','Waiting for game')
        send('parked');phase('parked');check('systemsTag','On pad');check('healthValue','89%')
        expect(pg.locator('#genericNote')).to_be_visible()
        expect(pg.locator('#inspectShip')).to_be_hidden()
        check('weaponsReady','1 / 2');check('decoys','16');check('noise','—')
        check('power-cooling','Off');check('power-engines','On')
        send('climb');phase('takeoff')
        send('bubble');click('Ship systems');phase('systems')
        expect(pg.locator('.faceValue')).to_have_count(1)
        send('split');expect(pg.locator('.faceValue')).to_have_count(2)
        click('Auto view')
        send('defense');phase('combat');expect(pg.locator('.faceValue')).to_have_count(4)
        expect(pg.locator('#shipPlan')).to_have_attribute('data-ship','ANVL_Carrack')
        click('Inspect ship in 3D')
        expect(pg.locator('#shipViewer')).to_have_attribute('data-ship','ANVL_Carrack')
        expect(pg.locator('.faceValue')).to_have_text(['35%','63%','90%','100%'])
        send('missile');check('alert','Incoming missile')
        expect(pg.locator('#missileFrame')).to_be_visible()
        expect(pg.locator('#alert')).to_have_css('color','rgb(255, 121, 109)')
        expect(pg.locator('.shieldGlow').first).to_have_css('stroke','rgb(255, 177, 82)')
        expect(pg.locator('.shieldGlow').last).to_have_css('stroke','rgb(86, 196, 255)')
        snapshot('starlemetry-alert')
        expect(pg.locator('#hangar')).to_be_hidden()
        expect(pg.locator('#shipPlan')).to_have_attribute('data-ship','RSI_Aurora_GS_MR')
        click('Flight settings')
        pg.locator('#autoCombat').uncheck()
        pg.keyboard.press('Escape');phase('cruise')
        expect(pg.locator('#missileText')).to_be_visible()
        click('Flight settings');pg.locator('#autoCombat').check();pg.keyboard.press('Escape')
        phase('combat')
        send('station');mode('quantum')
        expect(pg.locator('#missileFrame')).to_be_hidden()
        expect(pg.locator('#missileText')).to_be_hidden()
        send('arrived');phase('arrival');check('title','Port Tressler')
        print('PASS pad state, takeoff, manual and automatic systems, shield layouts, counters, alerts and arrival',flush=True)
        send('align');mode('align');check('eta','77%');check('distance','92%')
        send('microtech');mode('quantum');check('title','microTech');check('eta','01:34')
        check('distance','1,540,039 km');loaded('microTech')
        snapshot('quantum')
        pg.keyboard.press('m')
        check('mapTarget','microTech')
        check('mapTravel','01:34 · 1,540,039 km')
        pg.locator('#mapFollow').click()
        check('mapTitle','microTech')
        send('station');check('title','Port Tressler');loaded('Stanton/Port-Tressler')
        check('mapTarget','Port Tressler')
        check('mapTitle','Port Tressler')
        expect(pg.locator('#mapFollow')).to_have_attribute('aria-pressed','true')
        expect(pg.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
        pg.keyboard.press('Escape')
        expect(pg.locator('body > #space')).to_be_visible()
        print('PASS map follows changing quantum target during SDK simulation and returns to flight')
        send('nyx');check('title','Pyro Gateway');loaded('Nyx/Pyro-Gateway')
        send('lagrange');loaded('Stanton/HUR-L1-Green-Glade-Station')
        send('pyro');loaded('Monox')
        send('city');check('title','New Babbage');loaded('microTech')
        send('early');check('eta','—');check('distance','—')
        send('unknown');check('title','<img src=x> Prospect 77')
        assert pg.locator('#title img').count()==0 and not pg.locator('#space').get_attribute('data-loaded')
        send('null');check('title','Unnamed target')
        send('aborted');mode('flight');check('type','Drive cooldown')
        expect(pg.locator('#trip')).to_be_hidden()
        print('PASS alignment, travel, aliases, system disambiguation, hidden data and aborted travel',flush=True)
        send('cruise');mode('flight')
        click('Landing instruments');mode('approach');check('trigger','Manual view')
        click('Auto view');mode('flight')
        send('descent');mode('approach');check('height','126');check('vsi','-6.5')
        check('landGear','Up');check('vtol','On');check('heading','277°')
        send('low');check('landGear','Down')
        pg.wait_for_timeout(900)
        snapshot('approach')
        send('landed');mode('landed');phase('touchdown');check('height','0.0');check('vsi','-6.5')
        check('cue','Above descent limit')
        send('climb');mode('flight')
        send('gear');mode('approach');check('height','—');check('landGear','Deploying')
        check('local','Port Tressler');loaded('Stanton/Port-Tressler')
        send('station');mode('quantum')
        send('frozen');mode('standby');check('title','Signal lost')
        expect(pg.locator('#trip')).to_be_hidden()
        send('microtech');mode('quantum')
        send('foot');mode('standby');phase('surface');check('title','microTech');check('type','On foot')
        check('h2','Unbreathable');check('cruiseA','-12.5 °C');check('cruiseB','0.75 g')
        send('rover');phase('drive');check('workValue','18.0 km/h')
        check('checkDoors','Closed');check('checkLocks','Unlocked');check('checkLights','On')
        expect(pg.locator('#pin')).to_be_hidden()
        expect(pg.locator('#shipPlan')).to_have_attribute('data-ship','GRIN_ROC')
        send('mine');phase('mining');check('systemsTag','Mining')
        send('bike');phase('gravlev')
        expect(pg.locator('#shipPlan')).to_have_attribute('data-ship','XIAN_Nox')
        send('salvage');phase('salvage');check('workSpeed','—')
        expect(pg.locator('#shipPlan')).to_have_attribute('data-ship','DRAK_Vulture')
        print('PASS vehicle door and light states, ground driving, mining, gravlev and salvage crew mode',flush=True)
        send('other');check('title','Waiting for pilot seat')
        print('PASS radar descent, gear in space, manual override, touchdown, takeoff, frozen frames and pilot gating',flush=True)
        send('auth')
        expect(pg.locator('#connect')).to_be_visible()
        expect(pg.locator('#message')).to_contain_text('rejected')
        send('version');click('Start simulator')
        check('title','SDK mismatch')
        click('Telemetry connection')
        click('Disconnect and return to atlas')
        mode('atlas')
        send('station')
        click('Telemetry connection')
        click('Start simulator');mode('quantum');loaded('Stanton/Port-Tressler')
        click('Telemetry connection');click('Disconnect and return to atlas')
        mode('atlas');loaded('microTech')
        print('PASS authorization errors, SDK mismatch, disconnect, reconnect and session reset',flush=True)
        pg.goto('about:blank')
    assert not errors,errors
    pg.close()
if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(b)
        finally:b.close()
