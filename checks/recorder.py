"""Exercise the real launcher with fake SDK frames and an isolated local folder."""
from contextlib import contextmanager
from pathlib import Path
import json, os, re, tempfile, time, uuid
from playwright.sync_api import sync_playwright, expect
from exit_launcher import header
from integration import ROOT, PROOF, CHROME, bridge_url, child, check_denied

@contextmanager
def simulated_bridge(folder):
    original={key:os.environ.get(key) for key in ['TMP','TEMP']}
    try:
        os.environ['TMP']=os.environ['TEMP']=str(folder)
        with child('Starlemetry.exe','--simulator','--no-browser') as proc:
            yield bridge_url(proc)
    finally:
        for key,value in original.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value

def run(browser):
    tmp=ROOT/'.build'/'recorder-tests'/uuid.uuid4().hex
    tmp.mkdir(parents=True)
    folder=tmp/'Starlemetry-simulator'/'Flights'
    pg=browser.new_page(viewport={'width':1440,'height':900})
    pg.set_default_timeout(9000)
    errors=[]
    pg.on('pageerror',lambda e:errors.append(str(e)))
    def item(key):return pg.locator('#'+key)
    def click(key):item(key).click()
    def check(key,value):expect(item(key)).to_have_text(value,timeout=8000)
    def mode(value):expect(pg.locator('body')).to_have_attribute('data-mode',value,timeout=8000)
    def shot(name):pg.screenshot(path=str(PROOF/(name+'.jpg')),quality=92,type='jpeg')
    def jump(name):
        opts=item('jumpEvent').locator('option').all_text_contents()
        matches=[i for i,v in enumerate(opts) if name in v]
        assert matches,(name,opts)
        item('jumpEvent').select_option(index=matches[0])
    def fits():
        assert item('diagnostics').evaluate("""d=>d.scrollWidth<=d.clientWidth+2&&
            Array.from(d.querySelectorAll('section')).every(s=>s.scrollWidth<=s.clientWidth+2)""")
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as server,simulated_bridge(tmp) as url:
        assert 'ready' in server.stdout.readline()
        def phase(name):
            server.stdin.write(name+'\n');server.stdin.flush()
        for path in ['api/diagnostics','api/flights','api/flights/flight.ndjson']:
            check_denied(url,path,{})
        pg.goto(url,wait_until='domcontentloaded')
        click('diagnose')
        expect(item('diagWelcome')).to_be_visible()
        expect(item('recordButton')).to_be_hidden()
        click('diagConnect');click('submit')
        mode('standby')
        phase('minor');mode('flight')
        check('sceneNote','Cooling warning')
        click('flightSettings');click('tabFlight')
        item('minorAlerts').uncheck()
        pg.keyboard.press('Escape')
        expect(item('sceneNote')).not_to_have_text('Cooling warning')
        phase('incoming');mode('approach');check('cue','Incoming missile')
        phase('cruise');mode('flight')
        pg.keyboard.press('d')
        check('meterShip','Fixture • Light freighter')
        expect(item('meterRate')).to_have_text(re.compile(r'^[1-9][0-9].*Hz$'))
        assert not folder.exists(), 'Unrequested recording'
        pg.keyboard.press('Escape')
        assert pg.request.post(url+'api/record/bookmark').status==403
        expect(item('quickBookmark')).to_be_hidden()
        click('quickRecord')
        check('quickRecText','Stop & save')
        expect(item('diagnostics')).to_be_hidden()
        expect(item('quickBookmark')).to_be_enabled()
        pg.keyboard.press('Shift+B')
        expect(item('recNotice')).to_contain_text('Moment marked')
        header(pg)
        pg.set_viewport_size({'width':1440,'height':900})
        pg.keyboard.press('d')
        check('recAction','Stop & save')
        expect(item('diagnoseText')).to_contain_text('REC')
        phase('defense');check('vessel','Anvil Carrack')
        expect(item('shipPlan')).to_have_attribute('data-ship','ANVL_Carrack')
        phase('align');mode('align')
        phase('station');mode('quantum')
        check('meterTarget','Port Tressler')
        click('diagMark')
        expect(item('recStatus')).to_contain_text('Moment marked')
        check('meterMatch','Port Tressler · Stanton')
        check('meterId','Port_Tressler')
        check('meterETA','01:34 / 1,540,039.0 km')
        expect(item('recScope')).to_be_visible()
        check('scopeReading','91.0 m/s')
        pg.wait_for_function("""() => {
            const c=document.getElementById('recTrace');
            return c.width>300 && c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(v=>v);
        }""")
        fits();shot('recorder-live')
        pg.keyboard.press('Escape')
        expect(item('diagnostics')).to_be_hidden()
        expect(item('recMini')).to_be_visible()
        shot('recording-flight')
        # Simulate an absent browser. No UI heartbeat drives persistence.
        pg.goto('about:blank')
        phase('pyro')
        pg.wait_for_timeout(380)
        phase('station')
        pg.goto(url,wait_until='domcontentloaded')
        mode('quantum')
        expect(item('diagnoseText')).to_contain_text('REC')
        click('flightSettings');click('tabFlight')
        expect(item('minorAlerts')).not_to_be_checked()
        pg.keyboard.press('Escape')
        click('diagnose')
        phase('unknown');check('unmatchedOnly','Unmatched (1)')
        click('unmatchedOnly')
        expect(item('eventLog')).to_contain_text('<img src=x> Prospect 77')
        assert not item('eventLog').locator('img').count()
        click('unmatchedOnly')
        phase('early')
        expect(item('meterAlert')).to_contain_text('ETA absent')
        phase('null');check('meterTarget','Unnamed target')
        check('unmatchedOnly','Unmatched (1)')
        phase('wiley');mode('quantum');check('title','Wiley Flats')
        expect(item('meterMatch')).to_contain_text('Wala')
        check('unmatchedOnly','Unmatched (1)')
        phase('stride');mode('flight')
        pg.wait_for_timeout(650)
        check('meterGaps','0')
        expect(item('eventLog')).not_to_contain_text('Sequence gap')
        phase('gap');mode('flight');check('meterGaps','1')
        phase('frozen');mode('standby');check('meterLosses','1');check('meterGaps','1')
        expect(item('meterRepeats')).not_to_have_text('0')
        expect(item('meterRate')).to_have_text('0.0 Hz')
        check('meterShip','—')
        phase('gear');mode('approach');check('meterRadar','—')
        phase('no-instruments');check('meterGear','Down / Off');check('meterSpeed','—')
        expect(item('meterAlert')).to_contain_text('Flight instruments absent')
        check('height','—');check('vsi','—');check('landGear','Down');mode('approach')
        phase('descent');check('meterRadar','126.0 m')
        phase('landed');mode('landed')
        pg.set_viewport_size({'width':390,'height':844})
        fits();shot('recorder-narrow')
        pg.set_viewport_size({'width':1440,'height':900})
        pg.keyboard.press('Escape')
        pg.keyboard.press('Shift+r')
        expect(item('recNotice')).to_contain_text('Flight saved')
        click('quickFlights')
        expect(item('flightsPanel')).to_be_visible()
        expect(item('recMini')).to_be_hidden()
        expect(item('recScope')).to_be_hidden()
        expect(pg.locator('.flightRow')).to_have_count(1)
        expect(pg.locator('.flightRow strong')).not_to_have_text('Invalid Date')
        shot('recorder-library')
        path,=folder.glob('flight-*.ndjson')
        raw=path.read_text(encoding='utf8')
        assert 'starlemetry-test-fixture' not in raw and 'NOT_PART_OF_FLIGHT_DATA' not in raw
        assert not any(k in raw.lower() for k in ['authorization','passphrase','starlemetry-key','bearer '])
        assert pg.locator('meta[name=starlemetry-key]').get_attribute('content') not in raw
        rows=[json.loads(line) for line in raw.splitlines()]
        assert rows[0]['format']=='starlemetry-flight'
        assert rows[0]['source']=='simulator' and rows[-1]['finish']=='stopped'
        marks=[r['bookmark'] for r in rows if 'bookmark' in r]
        assert len(marks)==2 and 0<=marks[0]<marks[1]<=rows[-1]['t'],marks
        records=rows[1:-1]
        assert all(a['t']<=b['t'] for a,b in zip(records,records[1:]))
        frames=[r['sample'] for r in records if r['sample']['status']=='online']
        assert len(frames)==len(set(f['seq'] for f in frames))==rows[-1]['frames']
        assert any((f['qt']['dest'] or {}).get('name')=='Monox' for f in frames)
        assert any(f.get('shipClass')=='ANVL_Carrack' and f['systems']['weapons']['decoys']==16 for f in frames)
        assert sum(r['sample']['status']=='stale' for r in records)==1
        assert all(b['streamFrame']==a['streamFrame']+1 for a,b in zip(frames,frames[1:]))
        assert sum((s['intervalMs'] or 0)>=250 for s in frames)==1
        assert all(f['gameTimeMs']==1800000000000+50*int(f['seq']) for f in frames)
        print('PASS opt-in, distinct SDK frames, absent viewer, measurements, safe missing values and filtered file',flush=True)
        pg.get_by_role('button',name='Disconnect & replay').click()
        expect(item('transport')).to_be_visible()
        check('signalText','Sim replay')
        click('openActions')
        expect(item('actionLink')).to_be_disabled()
        check('actionMode','Replay')
        expect(item('actionStage')).to_contain_text('Replay is read-only')
        expect(item('actionControls')).to_be_hidden()
        pg.keyboard.press('Escape')
        expect(item('transport')).to_be_visible()
        expect(item('quickBookmark')).to_be_hidden()
        expect(pg.locator('#flightTicks i')).to_have_count(2)
        jump('Bookmark 2')
        expect(item('playFlight')).to_have_attribute('aria-label','Play replay')
        assert int(item('seekFlight').input_value())==marks[1]
        check('title','Port Tressler')
        click('diagnose')
        item('debrief').locator('summary').click()
        expect(item('debriefFacts')).to_contain_text('Top speed outside QT')
        expect(item('bookmarkLinks').locator('button')).to_have_count(2)
        for width,height in [(390,844),(1024,768),(1440,960)]:
            pg.set_viewport_size({'width':width,'height':height})
            item('debrief' if width>=1024 else 'flightMoments').evaluate("el=>el.scrollIntoView({block:'start',behavior:'instant'})")
            pg.wait_for_timeout(220)
            fits()
            pg.screenshot(path=PROOF/f'moments-{width}.png',animations='disabled')
        item('momentLinks').get_by_text('Steepest touchdown').click()
        mode('landed')
        expect(item('playFlight')).to_have_attribute('aria-label','Play replay')
        click('diagnose')
        item('bookmarkLinks').locator('button').first.click()
        assert int(item('seekFlight').input_value())==marks[0]
        mode('flight')
        jump('Combat');check('vessel','Anvil Carrack')
        pg.keyboard.press('c')
        expect(item('mfBadge')).to_have_text('Replay')
        expect(item('cpShip')).to_have_text('Anvil Carrack')
        expect(item('cpSource')).to_contain_text('Replay')
        expect(item('cpModes').locator('b')).to_have_text(['Lag','Off','On','Locked'])
        expect(item('mfLink')).to_be_hidden()
        click('mfClose')
        expect(item('shieldFX')).to_be_hidden()
        expect(item('shipPlan')).to_have_attribute('data-ship','ANVL_Carrack')
        expect(item('inspectShip')).to_be_visible()
        check('weaponsReady','1 / 2');check('decoys','16')
        pg.wait_for_timeout(510);shot('hangar-replay')
        jump('Quantum travel · Wiley Flats')
        expect(item('space')).to_have_attribute('data-loaded','Models/Wala.glb')
        jump('Quantum travel · Port Tressler')
        mode('quantum');check('title','Port Tressler')
        expect(item('space')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
        pg.wait_for_timeout(510);shot('recorder-playback')
        jump('Signal lost');mode('standby');check('title','Signal lost')
        jump('Touchdown');mode('landed');check('height','0.0')
        check('vsi','-6.5');check('cue','Above descent limit')
        assert float(item('point').get_attribute('cy'))>65
        click('flightSettings')
        expect(item('touchHistory')).to_contain_text('-6.5 m/s')
        pg.keyboard.press('Escape')
        jump('Unmatched target');check('title','<img src=x> Prospect 77')
        click('diagnose');click('unmatchedOnly')
        expect(item('eventLog')).to_contain_text('Prospect 77')
        pg.keyboard.press('Escape')
        item('seekFlight').press('Home');mode('flight')
        item('flightSpeed').select_option('8')
        click('playFlight');mode('landed')
        expect(item('playFlight')).to_have_attribute('aria-label','Play replay')
        click('exitFlight');mode('atlas')
        assert not errors,errors
        phase('station');click('signal');click('submit');mode('quantum')
        click('diagnose');click('recordButton');check('recAction','Stop & save')
        phase('offline')
        check('title','Waiting')
        phase('station');mode('quantum')
        check('recAction','Stop & save')
        pg.keyboard.press('Escape')
        click('signal');click('leave');mode('atlas')
        click('diagnose');click('diagLibrary')
        expect(pg.locator('.flightRow')).to_have_count(2)
        second=next(p for p in folder.glob('*.ndjson') if p!=path)
        rows=[json.loads(line) for line in second.read_text(encoding='utf8').splitlines()]
        assert rows[-1]['finish']=='disconnect'
        assert any(row.get('sample',{}).get('status')=='waiting' for row in rows)
        pg.goto('about:blank')
        print('PASS pause, seek, event navigation, speed, automatic reconnect and save on disconnect',flush=True)
    # A user may also have flown before the rename. Model a same-name
    # collision across folders and verify each entry opens its own recording.
    archived=tmp/'Downlink-simulator'/'Flights'/second.name
    archived.parent.mkdir(parents=True)
    archived.write_text(raw.replace('"starlemetry-flight"','"downlink-flight"',1),encoding='utf8')
    prior=archived.read_bytes()
    with simulated_bridge(tmp) as fresh:
        pg.goto(fresh,wait_until='domcontentloaded')
        click('diagnose');click('diagLibrary')
        expect(pg.locator('.flightRow')).to_have_count(3)
        expect(item('folderHint')).to_contain_text('Starlemetry-simulator')
        pg.locator('.flightRow').filter(has_text='Downlink archive').get_by_role('button').click()
        expect(item('transport')).to_be_visible()
        jump('Touchdown');mode('landed')
        click('exitFlight');mode('atlas')
        click('diagnose');click('diagLibrary')
        pg.locator('.flightRow').filter(has_text=second.name,has_not_text='Downlink archive').get_by_role('button').click()
        expect(item('transport')).to_be_visible()
        assert not any('Touchdown' in v for v in item('jumpEvent').locator('option').all_text_contents())
        click('exitFlight');mode('atlas')
    assert archived.read_bytes()==prior
    pg.goto((ROOT/'Starlemetry.html').as_uri(),wait_until='domcontentloaded')
    click('diagnose')
    item('flightFile').set_input_files(str(archived))
    expect(item('transport')).to_be_visible()
    jump('Combat');check('vessel','Anvil Carrack')
    click('exitFlight');mode('atlas')
    print('PASS read-only Downlink archive, duplicate filenames and offline legacy replay',flush=True)
    click('diagnose')
    bad=tmp/'bad.ndjson';bad.write_text('{"format":"unrelated"}\n')
    item('flightFile').set_input_files(str(bad))
    expect(item('recStatus')).to_contain_text('valid Starlemetry')
    expect(item('transport')).to_be_hidden()
    partial=tmp/'incomplete.ndjson'
    partial.write_text(raw[:raw.rfind('{"finish"')]+'{"sam',encoding='utf8')
    item('flightFile').set_input_files(str(partial))
    expect(item('transport')).to_be_visible()
    expect(item('recNotice')).to_contain_text('Recovered')
    jump('Touchdown');mode('landed')
    click('exitFlight');mode('atlas')
    print('PASS persistent library, offline playback, invalid file handling and interrupted recording recovery',flush=True)
    # Simulate an hour at the standard 20 Hz. Use the actual filtered SDK sample
    # shapes so the browser is indexing data comparable to a flight.
    with tempfile.NamedTemporaryFile(dir=tmp,suffix='.ndjson',delete_on_close=False) as long:
        def append(row):long.write((json.dumps(row,separators=(',',':'))+'\n').encode())
        append(json.loads(raw.splitlines()[0]))
        coast=next(f for f in frames if f['qt']['state']==2 and not f['flight']['landed'])
        jump_frame=next(f for f in frames if (f['qt']['dest'] or {}).get('name')=='Port Tressler')
        landed=next(f for f in frames if f['flight']['landed'])
        for n in range(72000):
            f=coast if n<12000 else jump_frame if n<71700 else coast if n<71800 else landed
            append(dict(t=n*50,sample={**f,'seq':str(n+1),'gameTimeMs':1800000000000+n*50}))
        append(dict(finish='stopped',t=3600000,frames=72000))
        mb=long.tell()/1048576
        long.close()
        click('diagnose')
        start=time.monotonic()
        item('flightFile').set_input_files(long.name)
        expect(item('lengthFlight')).to_have_text('01:00:00',timeout=35000)
        seconds=time.monotonic()-start
        jump('Touchdown');mode('landed')
        jump('Quantum travel');check('elapsedFlight','10:00');mode('quantum')
        click('diagnose');check('meterCount','12,001')
        pg.keyboard.press('Escape');click('exitFlight');mode('atlas')
        print(f'PASS one hour, 72000 samples, {mb:.1f} MiB, indexed in {seconds:.1f} s, backward and forward seeks',flush=True)
    assert not errors,errors
    pg.close()

if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(browser)
        finally:browser.close()
