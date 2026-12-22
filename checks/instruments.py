"""Verify the adaptive strip, persistence and optional SDK readings end to end."""
import json,re,tempfile
from pathlib import Path
from playwright.sync_api import expect,sync_playwright
from integration import load_samples, ROOT,PROOF,CHROME,child,check_denied
from recorder import simulated_bridge

def run(browser):
    page=browser.new_page(viewport=dict(width=1440,height=900))
    page.set_default_timeout(7000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def item(id):return page.locator('#'+id)
    def text(id,value):expect(item(id)).to_have_text(value)
    def click(id):item(id).click()
    def press():page.keyboard.press('i')
    def section(group):item('readingGroups').get_by_text(group,exact=True).click()
    def pin(id):page.locator('.metricChoice[data-key="'+id+'"]').click()
    def snap(name):
        page.screenshot(path=PROOF/('instruments-'+name+'.jpg'),type='jpeg',quality=93)
    def keys():return page.locator('.readingSlot').evaluate_all('slots=>slots.map(s=>s.dataset.metric)')
    def fits():
        assert item('metricPanel').evaluate('p=>p.scrollWidth<=p.clientWidth+1')
        assert item('readingScroll').evaluate('p=>p.scrollWidth<=p.clientWidth+1')
    def layout(width,height):
        page.set_viewport_size(dict(width=width,height=height))
        assert item('statusBar').evaluate("""bar=>bar.scrollWidth<=bar.clientWidth+1 &&
          bar.getBoundingClientRect().bottom<=innerHeight+1 &&
          [...bar.querySelectorAll('.readingSlot')].every(s=>s.getBoundingClientRect().width>50)""")
    page.goto((ROOT/'Starlemetry.html').as_uri())
    click('flightSettings');click('configureMetrics')
    text('pinCount','0 / 6')
    expect(item('metricPanel')).to_be_visible()
    pin('speed');pin('g');pin('endurance');section('Mission');pin('after')
    section('Vitals');pin('oxygen');section('Performance');pin('fps')
    text('pinCount','6 / 6')
    expect(page.locator('[data-key="gpu"]')).to_be_disabled()
    click('closeMetrics');page.keyboard.press('Escape')
    page.reload()
    load_samples(page);page.evaluate('startSamples()')
    order=['speed','g','endurance','after','oxygen','fps']
    assert keys()==order,keys()
    text('h2','—');text('val5','98%')
    for _ in range(3):page.evaluate('advanceDemo()')
    assert keys()==order
    text('h2','375 m/s');text('val3','31 min')
    press();snap('pinned');click('resetPins')
    section('Flight');pin('speed');pin('boost')
    section('Performance');pin('fps');pin('ping')
    section('Mission');pin('deadline')
    for w,h in [(320,670),(390,844),(844,390),(1024,768),(1440,900)]:
        page.set_viewport_size(dict(width=w,height=h))
        for g in ('Mission','Flight','Combat','Performance','Vitals'):
            section(g);fits()
        if w==390:snap('mobile')
    section('Performance');snap('performance')
    click('closeMetrics')
    assert keys()[:5]==['speed','boost','fps','ping','deadline']
    page.evaluate('advanceDemo()')
    click('weaponDetails')
    text('reading-gun0','Ready')
    snap('weapons')
    pin('gun0');text('pinCount','6 / 6')
    item('pinOrder').get_by_role('button',name='Unpin Weapon 1').click()
    text('pinCount','5 / 6')
    click('resetPins');click('closeMetrics')
    page.evaluate('advanceDemo()');page.evaluate('advanceDemo()')
    assert keys()==['qfuel','h2','speed','shield','hull','boost'],keys()
    text('arrivalBalance','08:40')
    text('missionTime','Due in 08:50')
    expect(item('space')).to_have_attribute('data-loaded','Models/microTech.glb')
    page.wait_for_timeout(450)
    for w,h in [(320,680),(390,844),(720,844),(844,390),(1024,768),(1280,720),(1440,900),(2100,900)]:
        layout(w,h)
        if w==390:snap('quantum-mobile')
        if w==1440:snap('quantum')
    layout(1440,900)
    page.evaluate('choose(selected)')
    expect(item('statusBar')).to_be_hidden()
    print('PASS pinned order, automatic layout, offline reload, sizing, clocks and weapon pins',flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT/'.build') as temp:
        tmp=Path(temp)
        with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as server,simulated_bridge(tmp) as url:
            assert 'ready' in server.stdout.readline()
            def send(phase):
                server.stdin.write(phase+'\n');server.stdin.flush()
            check_denied(url,'api/instruments',{})
            page.goto(url)
            click('signal');click('submit')
            text('title','Waiting for game')
            send('metrics')
            text('missionBrief','Deliver to Port Tressler')
            click('missionLine')
            text('reading-title','Priority <cargo>');text('reading-progress','2 / 3')
            expect(item('readingGrid').locator('cargo')).to_have_count(0)
            expect(item('reading-after')).not_to_have_text('—')
            section('Flight')
            for id,val in [('g','3.4 G'),('peak','6.1 G'),('safe','On'),('cruise','Off'),('limiter','On')]:text('reading-'+id,val)
            pin('peak')
            section('Performance')
            for id,val in [('fps','85'),('server','27.5'),('gpu','9.4 ms'),('ping','35 ms'),('loss','0.15%'),('vram','75%'),('used','6144 MiB'),('budget','8192 MiB')]:
                text('reading-'+id,val)
            pin('server')
            text('layoutStatus','Layout saved on this PC')
            click('closeMetrics')
            text('missionBrief','Deliver to Port Tressler')
            assert keys()[:2]==['peak','server']
            click('diagnose');click('recordButton');text('recAction','Stop & save')
            page.keyboard.press('Escape')
            send('revision');expect(item('missionLine')).to_be_hidden()
            send('late');text('missionBrief','Deliver to Port Tressler')
            expect(page.locator('[data-metric="after"] b')).to_have_text(re.compile('^−'))
            send('missile')
            expect(item('missionLine')).to_be_hidden()
            text('qf','—')
            expect(item('resourceAlert')).to_contain_text('Boost locked')
            expect(item('resourceAlert')).to_contain_text('Noise empty')
            click('weaponDetails')
            text('reading-gun0','Ready');text('reading-gun1','Off');text('reading-gun2','Ready')
            text('reading-weakest','Front 35%')
            section('Performance');text('reading-fps','—')
            expect(item('readingHint')).to_contain_text('Game Telemetry Debug Info')
            section('Flight');text('reading-boostState','Locked')
            click('closeMetrics')
            send('foot');text('h2','—')
            expect(page.locator('body')).to_have_attribute('data-phase','surface')
            press()
            for id,val in [('oxygen','96%'),('food','50%'),('water','85%'),('health','75%'),('core','37.1 °C'),('pulse','92 bpm'),('radiation','0.015')]:text('reading-'+id,val)
            click('closeMetrics')
            click('diagnose');click('recordButton')
            expect(item('recStatus')).to_contain_text('Flight saved')
            raw=next((tmp/'Starlemetry-simulator'/'Flights').glob('*.ndjson')).read_text('utf8')
            assert 'NOT_PART_OF_FLIGHT_DATA' not in raw and 'authorization' not in raw
            frames=[json.loads(line)['sample'] for line in raw.splitlines()[1:-1]]
            assert frames[0]['mission']['title']=='Priority <cargo>'
            assert frames[0]['performance']['server']==27.5
            assert any((f.get('vitals') or {}).get('health')==.75 for f in frames)
            assert any((f.get('systems') or {}).get('weapons',{}).get('mounts') for f in frames if (f.get('systems') or {}).get('weapons'))
            page.goto('about:blank')
            print('PASS SDK fields, one-shot contract details, revision expiry, optional debug and recorded snapshots',flush=True)
        with simulated_bridge(tmp) as url:
            page.goto(url)
            press();text('pinCount','2 / 6')
            click('closeMetrics');click('diagnose')
            item('flightFile').set_input_files(str(next((tmp/'Starlemetry-simulator'/'Flights').glob('*.ndjson'))))
            expect(item('transport')).to_be_visible()
            page.evaluate('setRunning(false); seekRecording(0)')
            text('h2','6.1 G');text('qf','27.5')
            press();section('Mission');text('reading-title','Priority <cargo>')
            click('closeMetrics')
            page.evaluate('seekRecording(playback.duration)')
            text('h2','—');text('qf','—')
            press();section('Vitals');text('reading-oxygen','96%')
            click('resetPins');text('layoutStatus','Layout saved on this PC')
            assert json.loads((tmp/'Starlemetry-simulator'/'instruments.json').read_text('utf8'))==[]
            page.goto('about:blank')
            print('PASS launcher restart, pinned layout and backward and forward replay seeks',flush=True)
    assert not errors,errors
    page.close()

if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(browser)
        finally:browser.close()
