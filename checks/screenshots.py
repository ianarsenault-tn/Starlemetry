"""Capture the public gallery from the launcher using isolated simulated readings.
No live connection, personal flight, portrait, HTML or style overrides.
"""
import os, tempfile
from unittest.mock import patch
from playwright.sync_api import expect, sync_playwright
from integration import load_samples, ROOT, CHROME, PROOF, child, bridge_url

def capture(browser, url):
    page=browser.new_page(viewport={'width':1600,'height':900})
    page.set_default_timeout(9000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def el(id):return page.locator('#'+id)
    def shoot(name,hover=None):
        if hover:
            page.locator(hover).hover()
            expect(el('flightTip')).to_be_visible()
        else:page.mouse.move(5,450)
        page.wait_for_timeout(650)
        assert not errors, errors
        page.screenshot(type='jpeg',quality=95,path=PROOF/('preview-'+name+'.jpg'))
        print('Captured',name,flush=True)

    page.goto(url)
    load_samples(page)
    expect(el('signalText')).to_have_text('Simulator')
    expect(el('space')).to_have_attribute('data-loaded','Models/microTech.glb')
    page.evaluate("pause(true)")
    el('openActions').click()
    expect(el('actionSetup')).to_be_visible()
    shoot('action-setup')
    # The connected, locked catalog is captured against the SDK fixture in actions.py.
    page.keyboard.press('Escape')
    el('flightSettings').click()
    el('shareStarlemetry').click()
    expect(el('shareUrl')).to_have_value('https://starlemetry.com/')
    shoot('share')
    page.keyboard.press('Escape')
    page.locator('#browseShips').click()
    el('shipSearch').fill('M60')
    expect(el('shipViewer')).to_have_attribute('data-ship','ORIG_M60')
    el('shipSearch').fill('')
    page.evaluate("document.querySelector('#hangar [aria-current=true]')?.scrollIntoView({block:'center'})")
    page.locator('#hangar [aria-current=true]').click()
    page.wait_for_timeout(900)
    shoot('fleet')
    el('fleetType').select_option('2')
    page.locator('#shipList [data-ship="ANVL_Centurion"]').click()
    expect(el('shipViewer')).to_have_attribute('data-ship','ANVL_Centurion')
    expect(el('editShipLayout')).to_be_enabled()
    shoot('ground')
    page.keyboard.press('Escape')

    def fly(name,ship,t,phase):
        page.evaluate("""([scene,ship,t])=>{
          if(!fixture||online!=='off'||playback)throw Error('Simulator only');
          director.reset();flightFx.reset();pause(true);historyV.length=0;
          demoShip=shipIndex.resolve({shipClass:ship});
          selected=catalog.find(e=>e.name===(scene==='quantum'?'Port Tressler':'Wala'));
          for(let n=0;n<=10*t;n++){
            const now=n/10,s=rehearsalSample(now),f=s.flight;
            if(scene==='quantum'||scene==='surface'){
              if(n===10*t){
                s.qt.eta=103;s.qt.meters=1795000000;
                if(scene==='surface'){
                  s.qt.dest={name:'Wiley Flats'};
                  s.places=[{name:'Stanton'},{name:'microTech'}];
                  s.mission.objective='Deliver cargo to Wiley Flats';
                }
              }
            }
            if(scene==='approach'&&now>=39){
              const height=86+5.8*(t-now);
              Object.assign(f,{radar:height,msl:428+height,speed:12.1,vsi:-5.8});
              s.places=[{name:'Stanton'},{name:'Wala'},{name:'Wiley Flats'}];
              s.mission.objective='Land at Wiley Flats';
            }
            if(scene==='combat'&&now>=17.8){
              s.systems.alerts={hit:6,shields:3};
              s.systems.health=.82;
            }
            if(scene==='mining'&&now>=12){
              f.speed=3.6;
              s.mission=null;
            }
            if(scene!=='combat'&&s.systems)Object.assign(s.systems.weapons,{noise:30,decoys:36});
            if(n===10*t||(scene==='touchdown'&&now>=46))dataFrame(s,n*100);
            else director.step(s,n*100);
          }
        }""",[name,ship,t])
        expect(page.locator('body')).to_have_attribute('data-phase',phase)
        if phase in ('combat','parked','mining'):
            expect(el('shipPlan')).to_have_attribute('data-ship',ship)
        if name=='quantum':
            expect(el('space')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
            for _ in range(100):
                if page.evaluate('!!orbit'):break
                page.wait_for_timeout(50)
            else:raise AssertionError('Missing microTech background')
        if name=='surface':expect(el('space')).to_have_attribute('data-loaded','Models/Wala.glb')
        if name=='approach':
            expect(el('gearReady')).to_be_visible()
            expect(el('sinkDelta')).to_have_text('1.8 m/s')
        if name=='combat':
            expect(el('master')).to_have_text('Weapon type unknown')
            expect(el('deltaHealth')).to_have_text('−11 pts')
        if name!='layout':
            expect(el('signalText')).to_have_text('Simulator')
            expect(el('exitLauncher')).to_be_visible()
            expect(el('flightSettings')).to_be_visible()
            expect(el('diagnose')).to_have_css('opacity','0')
            expect(el('statusBar').locator('.readingSlot')).to_have_count(6)
            shoot(name,'.dial' if name=='touchdown' else None)
            page.mouse.move(800,24)
            expect(el('diagnose')).to_have_css('opacity','1')
            page.mouse.move(800,726)
            if name in ('combat','preflight'):
                expect(el('combatDetail')).to_be_visible()
                expect(el('options')).to_have_css('opacity','1')
            page.mouse.move(5,450)

    fly('quantum','ORIG_M60',27,'quantum')
    fly('surface','ORIG_M60',27,'quantum')
    el('openMap').click()
    def map_shot(name,asset):
        expect(el('mapOverlay')).to_have_attribute('data-loaded',asset,timeout=16000)
        expect(el('mapNotice')).to_be_empty()
        shoot(name)
    el('mapSearch').fill('Lorville')
    el('mapSearch').press('Enter')
    expect(el('mapTitle')).to_have_text('Lorville')
    el('mapPin').click()
    el('mapSystems').get_by_text('Stanton').click()
    map_shot('star-map','Stanton')
    el('mapFollow').click()
    expect(el('mapTitle')).to_have_text('Wiley Flats')
    map_shot('surface-map','Models/Wala.glb')
    el('mapSearch').fill('Area18')
    el('mapSearch').press('Enter')
    expect(el('mapCoverage')).to_have_text('7 of 11 mapped')
    map_shot('area18','Models/ArcCorp.glb')
    el('mapSearch').fill('Port Tressler')
    el('mapSearch').press('Enter')
    map_shot('station-map','Models/Stanton/Port-Tressler.glb')
    el('mapTrail').get_by_text('microTech',exact=True).click()
    el('mapFilters').get_by_text('Lagrange').click()
    map_shot('lagrange','Models/microTech.glb')
    el('mapClear').click()
    page.keyboard.press('Escape')
    expect(page.locator('body > #space')).to_be_visible()
    page.mouse.click(5,450)
    fly('approach','ORIG_M60',58,'approach')
    fly('touchdown','ORIG_M60',66,'touchdown')
    el('flightSettings').click()
    shoot('settings')
    el('tabDisplay').click()
    shoot('display-settings')
    page.keyboard.press('Escape')
    page.mouse.click(5,450)
    fly('preflight','ORIG_M60',5,'parked')
    fly('mining','MISC_Prospector',15,'mining')
    fly('compact-power','RSI_Perseus',14,'cruise')
    fly('combat','RSI_Perseus',18,'combat')
    page.evaluate(r"""async()=>{
        const rows=[{format:'starlemetry-flight',version:1,startedUtc:'2026-12-21T00:00:00Z',source:'simulator'}];
        for(let n=0;n<=40;n++){
            const frame=rehearsalSample(16+n/20);
            frame.seq=String(n+1);
            frame.systems.weapons.aim={lag:false,single:true,fading:true,locked:false};
            rows.push({t:n*50,sample:frame});
        }
        rows.push({t:2000,frames:41,finish:'complete'});
        const bytes=new Blob([rows.map(r=>JSON.stringify(r)).join('\n')+'\n']);
        startReplay(await readFlight(bytes.stream(),index));
        setRunning(false);seekRecording(2000);
    }""")
    page.keyboard.press('c')
    expect(el('cpPlan')).to_be_visible()
    expect(el('cpShip')).to_have_text('RSI Perseus')
    shoot('combat-power')
    page.keyboard.press('Escape')
    el('exitFlight').click()
    fly('layout','DRAK_Cutlass_Black',5,'parked')
    page.keyboard.press('i')
    el('layoutAction').click()
    for group,fields in [('Flight',['speed']),('Combat',['weakest','ready','decoys'])]:
        el('readingGroups').get_by_text(group,exact=True).click()
        for field in fields:
            page.locator('.metricChoice[data-key="'+field+'"]').click()
    expect(el('layoutStatus')).to_have_text('Layout saved on this PC')
    expect(el('pinCount')).to_have_text('4 / 6')
    shoot('ship-layout')
    page.keyboard.press('Escape')
    page.evaluate(r"""async()=>{
      const rows=[{format:'starlemetry-flight',version:1,startedUtc:'2026-12-21T00:00:00Z',source:'simulator'}];
      for(let n=0;n<=1320;n++){
        const s=rehearsalSample(n/20);
        s.seq=String(n+1);
        if(n>=356&&n<420)s.systems.health=.82;
        rows.push({t:n*50,sample:s});
      }
      rows.push({t:66000,frames:1321,finish:'complete'});
      const bytes=new Blob([rows.map(r=>JSON.stringify(r)).join('\n')+'\n']);
      startReplay(await readFlight(bytes.stream(),index,()=>{}));
      setRunning(false);seekRecording(66000);openDiagnostics();
    }""")
    el('debrief').locator('summary').click()
    expect(el('debriefFacts')).to_contain_text('Last touchdown')
    shoot('debrief')
    assert not errors, errors
    page.close()

def companion_gallery(browser,url):
    """Only use the isolated, unpaired launcher. Never photograph a pairing invite."""
    page=browser.new_page(viewport={'width':1440,'height':960},device_scale_factor=1.5)
    page.set_default_timeout(7500)
    page.goto(url)
    status=page.locator('#signalText')
    expect(status).to_have_text('Simulator')
    def shot(name):
        page.mouse.move(6,480)
        page.wait_for_timeout(400)
        page.screenshot(type='jpeg',quality=94,path=PROOF/('preview-'+name+'.jpg'),animations='disabled')
        print('Captured',name,flush=True)
    page.click('#flightSettings')
    page.click('#quickPair')
    expect(page.locator('#touchAddress')).to_have_value('127.0.0.1')
    expect(page.locator('#touchSession')).to_be_hidden()
    expect(page.locator('#touchQr svg')).to_have_count(0)
    shot('mfd-pairing')
    page.keyboard.press('Escape')
    if not page.locator('#preferences').is_visible():page.click('#flightSettings')
    page.click('#tabFlight')
    page.click('#openAssist')
    expect(page.locator('#assistOptions')).to_be_enabled()
    shot('flight-assistant')
    page.keyboard.press('Escape')
    if page.locator('#preferences').is_visible():page.keyboard.press('Escape')
    page.click('#openMap')
    for name,note in [
        ('Area18','Meet the crew here before the run to Wala.'),
        ('Wiley Flats','Bring the ROC on our next visit. Check fuel before leaving the outpost.')]:
        page.fill('#mapSearch',name)
        page.press('#mapSearch','Enter')
        expect(page.locator('#mapTitle')).to_have_text(name)
        page.click('#mapJournal')
        page.fill('#journalNote',note)
        page.click('#noteSave')
        expect(page.locator('#noteResult')).to_contain_text('Saved')
        if name=='Wiley Flats':
            expect(page.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/Wala.glb')
            shot('exploration-journal')
        page.keyboard.press('Escape')
    page.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,
            args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        with patch.dict(os.environ,TEMP=tmp,TMP=tmp), child(os.environ.get('STARLEMETRY_EXE','Starlemetry.exe'),'--simulator','--no-browser') as proc:
            url=bridge_url(proc)
            if not os.environ.get('STARLEMETRY_EXTRAS_ONLY'):capture(browser,url)
            companion_gallery(browser,url)
        browser.close()
