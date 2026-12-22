"""Exercise the desktop and paired MFD against loopback fixture data only."""
import os, tempfile, ssl, hashlib, socket
from pathlib import Path
from queue import Queue
from threading import Thread
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, PROOF, child, bridge_url

launcher=os.environ.get('STARLEMETRY_EXE','Starlemetry.exe')

def run(browser):
    errors=[]
    desktop=browser.new_page(viewport={'width':1440,'height':900})
    desktop.on('pageerror',lambda e:errors.append(str(e)))
    desktop.set_default_timeout(6500)
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(launcher,'--no-browser','--simulator') as app:
        assert 'ready' in sim.stdout.readline()
        sent=Queue()
        Thread(target=lambda:[sent.put(line.strip()) for line in sim.stdout],daemon=True).start()
        def phase(p):
            sim.stdin.write(p+'\n');sim.stdin.flush()
            desktop.wait_for_timeout(280)
        base=bridge_url(app)
        desktop.goto(base)
        def pc(path,method='GET',data=None):
            response=desktop.request.fetch(base+'api/'+path,method=method,data=data,headers={'X-Starlemetry':desktop.locator('meta[name=starlemetry-key]').get_attribute('content')})
            assert response.ok,(path,response.status)
            return response.json() if response.status!=204 else None
        assert pc('touch')['session'] is None
        assert desktop.request.get(base+'api/touch').status==403
        desktop.click('#signal')
        desktop.get_by_role('button',name='Start simulator').click()
        phase('parked')
        desktop.wait_for_function("online==='online' && recent?.game===3")
        desktop.click('#flightSettings');desktop.click('#openPilot');desktop.click('#pilotCurrent')
        expect(desktop.locator('#pilotInput')).to_have_value('FixturePilot')
        assert desktop.evaluate("!JSON.stringify(recent).includes('FixturePilot')")
        desktop.keyboard.press('Escape');desktop.keyboard.press('Escape')
        desktop.keyboard.press('v')
        expect(desktop.locator('#mfLink')).to_have_text('Link simulator')
        expect(desktop.locator('#mfSpeed')).to_have_text('0')
        desktop.click('#mfEdit')
        desktop.select_option('#mfScope',value='Fixture_Light')
        desktop.fill('#mfLabel','Pulse')
        desktop.select_option('#mfHue','mint');desktop.select_option('#mfTime','500')
        desktop.click('#mfMove');desktop.click('[data-slot="3"]')
        desktop.click('[data-slot="1"]')
        desktop.select_option('#mfAssign','v_eject')
        desktop.click('#mfSave')
        expect(desktop.locator('#mfEditor')).to_be_hidden()
        expect(desktop.locator('[data-slot="3"] strong')).to_have_text('Pulse')
        assert pc('mfd')['Fixture_Light'][3]['holdMs']==500 and sent.empty()
        desktop.click('#mfClose')
        desktop.click('#flightSettings')
        desktop.click('#openTouch')
        desktop.click('#touchStart')
        expect(desktop.locator('#touchQr svg')).to_be_visible()
        print('PASS desktop, pilot handle isolation, per-ship edit, QR',flush=True)

        def pair():
            session=pc('touch')['session']
            url=session['url']
            assert url.startswith('https://127.0.0.1:')
            # Trust this one ephemeral simulator certificate after matching it to the PC.
            with socket.create_connection(('127.0.0.1',urlparse(url).port),timeout=5) as sock:
                with ssl._create_unverified_context().wrap_socket(sock,server_hostname='127.0.0.1') as tls:
                    assert hashlib.sha256(tls.getpeercert(True)).hexdigest().upper()==session['fingerprint']
            page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True)
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.set_default_timeout(7500)
            assert page.request.get(url+'api/vehicle').status==403
            assert page.request.post(url+'pair',data={'code':'00000000'}).status==403
            page.goto(url)
            assert 'starlemetry-key' not in page.content()
            page.fill('#mfCode',session['code'])
            with page.expect_response(url+'pair') as pair_reply:
                page.tap('#mfJoin')
            auth={'X-Starlemetry':pair_reply.value.json()['token']}
            expect(page.locator('#mfShip')).to_contain_text('Light freighter')
            assert page.request.post(url+'pair',data={'code':session['code']}).status==403
            for path in ['pilot','touch','flights','diagnostics','display','stream','exit','connect']:
                assert page.request.get(url+'api/'+path,headers=auth).status==404
            frame=page.request.get(url+'api/vehicle',headers=auth).json()
            assert set(frame).isdisjoint({'mission','places','vitals','performance','handle'})
            return page,url,auth

        page,url,auth=pair()
        expect(page.locator('#mfLink')).to_be_hidden()
        assert page.request.post(url+'api/actions/list',headers=auth,data={}).status==404
        assert page.request.post(url+'api/actions/trigger',headers=auth,data={}).status==404
        page.tap('#mfPractice');page.tap('[data-slot="3"]')
        expect(page.locator('#mfMessage')).to_contain_text('Simulated')
        phase('defense')
        expect(page.locator('#mfShip')).to_have_text('Anvil Carrack')
        page.wait_for_timeout(600)
        page.screenshot(path=PROOF/'preview-mfd-phone.jpg',quality=94,type='jpeg')
        page.set_viewport_size({'width':1600,'height':900})
        page.wait_for_timeout(350)
        page.screenshot(path=PROOF/'preview-touch-mfd.jpg',quality=94,type='jpeg')
        page.tap('#mfEdit')
        page.select_option('#mfScope','ANVL_Carrack')
        page.fill('#mfLabel','Scan pulse')
        page.select_option('#mfHue','mint')
        page.select_option('#mfTime','2500')
        page.screenshot(path=PROOF/'preview-mfd-layout.jpg',quality=94,type='jpeg')
        page.tap('#mfCancel')
        phase('parked')
        page.tap('#mfLink')
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        assert sent.empty()
        desktop.click('#touchStop')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        page.close()
        desktop.check('#touchCommands');desktop.click('#touchStart')
        expect(desktop.locator('#touchQr svg')).to_be_visible()
        page,url,auth=pair()
        expect(page.locator('#mfLink')).to_have_text('Link simulator')
        page.tap('#mfLink')
        expect(page.locator('#mfBadge')).to_have_text('Simulator')
        expect(page.locator('[data-slot="3"] strong')).to_have_text('Pulse')
        page.tap('[data-slot="3"]')
        assert sent.get(timeout=3)=='action v_invoke_ping 500'
        expect(page.locator('#mfMessage')).to_contain_text('Accepted')
        page.wait_for_timeout(570)
        page.tap('[data-slot="1"]')
        expect(page.locator('#mfGuard')).to_be_visible()
        page.tap('#mfReject');assert sent.empty()
        for w,h in [(390,844),(360,740),(844,390),(768,1024),(1024,768),(1280,800)]:
            page.set_viewport_size({'width':w,'height':h})
            page.wait_for_timeout(160)
            assert page.locator('#mfd').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(w,h)
            assert page.locator('#mfGrid button').evaluate_all('a=>a.length===12 && a.every(b=>b.clientWidth>=44 && b.clientHeight>=44)')
            if w in (390,844,1024):
                assert page.locator('#mfd').evaluate('e=>e.scrollHeight<=e.clientHeight+1'),(w,h)
                page.screenshot(path=PROOF/f'mfd-{w}.jpg',quality=91,type='jpeg')
        page.tap('#mfEdit')
        page.set_viewport_size({'width':390,'height':844})
        assert page.locator('#mfd').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        page.screenshot(path=PROOF/'mfd-editor.jpg',quality=91,type='jpeg')
        page.tap('[data-slot="4"]');page.tap('#mfMove');page.tap('[data-slot="6"]')
        page.tap('#mfSave')
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        assert pc('mfd')['Fixture_Light'][6]['name']=='v_lock_all_doors'
        page.wait_for_timeout(950)
        page.tap('#mfLink');expect(page.locator('#mfBadge')).to_have_text('Simulator')
        phase('rover')
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        expect(page.locator('#mfUnits')).to_have_text('km/h')
        expect(page.locator('#mfLayout')).to_have_text('Shared layout')
        phase('parked')
        expect(page.locator('#mfLayout')).to_have_text('Vehicle layout')
        desktop.click('#touchStop')
        expect(page.locator('#mfMessage')).to_contain_text('Link lost')
        assert not errors and sent.empty(),errors
        page.close()
        print('PASS paired TLS, restricted endpoints, view-only, hold, confirmation, layout swap, automatic lock, stop',flush=True)
    with child(launcher,'--no-browser','--simulator') as again:
        base=bridge_url(again);desktop.goto(base)
        assert pc('mfd')['Fixture_Light'][3]['label']=='Pulse' and pc('touch')['session'] is None
        print('PASS launcher restart persistence and sharing off by default')
    desktop.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.build') as folder,sync_playwright() as pw:
        os.environ['TEMP']=os.environ['TMP']=folder
        browser=pw.chromium.launch(executable_path=CHROME,headless=True)
        run(browser)
        browser.close()
