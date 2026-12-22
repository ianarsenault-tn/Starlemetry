"""Regression coverage for per-class layouts in preview, SDK and replay."""
import json, tempfile
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from integration import load_samples, CHROME, PROOF, ROOT, child
from recorder import simulated_bridge

CARRACK='ANVL_Carrack'
AURORA='RSI_Aurora_GS_MR'  # The simulator sends the older RSI_Aurora_MR alias.
CUTLASS='DRAK_Cutlass_Black'

def run(browser):
    p=browser.new_page(viewport={'width':1440,'height':900})
    p.set_default_timeout(8000)
    errors=[]
    p.on('pageerror',lambda err:errors.append(str(err)))
    def item(id):return p.locator('#'+id)
    def click(id):item(id).click()
    def choose(id):item('layoutScope').select_option(value=id)
    def show():p.keyboard.press('i')
    def done():click('closeMetrics')
    def pin(id):p.locator('.metricChoice[data-key="'+id+'"]').click()
    def saved():expect(item('layoutStatus')).to_have_text('Layout saved on this PC')
    def order(*ids):
        pins=p.locator('.readingSlot.pinned')
        expect(pins).to_have_count(len(ids))
        for i,key in enumerate(ids):expect(pins.nth(i)).to_have_attribute('data-metric',key)
    def status(ship):
        expect(item('layoutScope')).to_have_value(ship)
    p.goto((ROOT/'Starlemetry.html').as_uri())
    p.evaluate("localStorage.setItem('starlemetry.instruments.v1',JSON.stringify(['speed']))")
    p.reload()
    load_samples(p);p.evaluate('startSamples()');p.evaluate('advanceDemo()')
    order('speed');show();status('')
    expect(item('layoutAction')).to_have_text('Save for this ship')
    click('layoutAction');status(CUTLASS)
    item('readingGroups').get_by_text('Combat',exact=True).click()
    pin('weakest');pin('ready');pin('decoys')
    order('speed','weakest','ready','decoys')
    p.mouse.move(2,2)
    p.screenshot(path=PROOF/'ship-layout.jpg',type='jpeg',quality=93)
    choose('DRAK_Cutlass_Red')
    expect(item('pinCount')).to_have_text('1 / 6')
    pin('hull')
    order('speed','weakest','ready','decoys')
    choose('');pin('shield')
    for w,h in [(320,670),(390,844),(844,390),(1280,720)]:
        p.set_viewport_size(dict(width=w,height=h))
        assert item('metricPanel').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
    p.set_viewport_size(dict(width=1440,height=900))
    p.reload();load_samples(p);p.evaluate('startSamples()')
    order('speed','shield')
    p.evaluate('advanceDemo()');order('speed','weakest','ready','decoys')
    show();status(CUTLASS);choose('DRAK_Cutlass_Red')
    expect(item('pinOrder')).to_contain_text('Ship health')
    done()
    # Catalog variants with the same art must have different layout IDs.
    p.evaluate("demoShip=shipIndex.resolve({shipClass:'DRAK_Cutlass_Red'});sampleFrame()")
    order('speed','hull')
    print('PASS legacy preview, independent variant layouts, phase fallback and editing another ship',flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT/'.build') as temp:
        folder=Path(temp)
        path=folder/'Starlemetry-simulator'/'instruments.json'
        path.parent.mkdir()
        path.write_text('["speed"]','utf8')
        with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as server,simulated_bridge(folder) as url:
            assert 'ready' in server.stdout.readline()
            def send(phase):
                server.stdin.write(phase+'\n');server.stdin.flush()
            p.goto(url);show()
            expect(item('pinCount')).to_have_text('1 / 6')
            choose(AURORA)
            pin('boost')
            choose(CARRACK);pin('h2');saved()
            assert json.loads(path.read_text('utf8'))==dict(version=2,shared=['speed'],ships={
                CARRACK:['speed','h2'],AURORA:['speed','boost']})
            done();click('signal');click('submit')
            expect(item('title')).to_have_text('Waiting for game')
            send('defense');order('speed','h2')
            click('diagnose');click('recordButton')
            expect(item('recAction')).to_have_text('Stop & save')
            p.keyboard.press('Escape')
            show();status(CARRACK)
            send('missile');order('speed','boost');status(CARRACK)
            expect(item('layoutHint')).to_contain_text('Aurora')
            click('resetPins');saved();done()
            order('speed','boost')
            send('defense');order()
            show();status(CARRACK)
            expect(item('pinCount')).to_have_text('0 / 6')
            done()
            send('foot');order('speed')
            send('cruise')
            expect(item('ship')).to_contain_text('Light freighter')
            order('speed')
            show();click('layoutAction');status('Fixture_Light');pin('g');saved();done()
            order('speed','g')
            send('missile');order('speed','boost')
            click('diagnose');click('recordButton')
            expect(item('recStatus')).to_contain_text('Flight saved')
            flight=next((path.parent/'Flights').glob('*.ndjson'))
            p.goto('about:blank')
            print('PASS cross-ship writes, open editor, explicit automatic layout, unknown class and on foot',flush=True)
        with simulated_bridge(folder) as url:
            p.goto(url)
            expect(item('layoutScope')).to_be_enabled()
            click('diagnose')
            item('flightFile').set_input_files(str(flight))
            expect(item('transport')).to_be_visible()
            p.evaluate('setRunning(false);seekRecording(0)');order()
            p.evaluate('seekRecording(playback.duration)');order('speed','boost')
            show();status(AURORA)
            click('layoutAction');expect(item('layoutAction')).to_have_text('Remove layout?')
            click('layoutAction');saved();status('')
            order('speed')
            store=json.loads(path.read_text('utf8'))
            assert store['ships']=={CARRACK:[],'Fixture_Light':['speed','g']}
            assert store['shared']==['speed']
            # Malformed IDs or pins must not corrupt settings.
            for target,keys in [('../oops',[]),('',[]),('A',['1']*2),('A',['bad/key']),('A',list('1234567'))]:
                result=p.evaluate("""async ([ship,keys])=>(await fetch('/api/instruments?ship='+encodeURIComponent(ship),
                  {method:'POST',headers:{'X-Starlemetry':key,'Content-Type':'application/json'},body:JSON.stringify(keys)})).status""",[target,keys])
                assert result==400,(target,result)
            assert store==json.loads(path.read_text('utf8'))
            done();path.write_text('{"broken":','utf8')
            p.reload();show()
            expect(item('layoutStatus')).to_contain_text('Could not load')
            expect(item('layoutScope')).to_be_disabled()
            assert path.read_text('utf8')=='{"broken":'
            print('PASS new launcher port, recorded ship changes, independent removal and damaged storage',flush=True)
            p.goto('about:blank')
    assert not errors,errors
    p.close()

if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(b)
        finally:b.close()
