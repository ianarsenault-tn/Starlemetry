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
        desktop.keyboard.press('Shift+Slash')
        expect(desktop.locator('#shortcutHelp')).to_be_visible()
        desktop.screenshot(path=PROOF/'shortcut-help.png')
        desktop.keyboard.press('Escape')
        desktop.click('#flightSettings');desktop.click('#tabControls');desktop.click('#openShortcuts')
        expect(desktop.locator('#shortcutHelp')).to_be_visible()
        desktop.click('#shortcutHelp .close')
        expect(desktop.locator('#preferences')).to_be_visible()
        desktop.keyboard.press('Escape')
        desktop.click('#signal')
        desktop.get_by_role('button',name='Start simulator').click()
        phase('parked')
        for _ in range(65):
            if desktop.evaluate("online==='online' && recent?.game===3"):break
            desktop.wait_for_timeout(100)
        else:raise AssertionError('No parked frame')
        desktop.click('#flightSettings');desktop.click('#tabPersonalization');desktop.click('#openPilot');desktop.click('#pilotCurrent')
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
        phase('bubble')
        expect(desktop.locator('#combatStrip')).to_be_visible()
        expect(desktop.locator('#combatStrip')).to_contain_text('Ready 1 / 2')
        desktop.wait_for_timeout(500)
        desktop.screenshot(path=PROOF/'compact-power.jpg',quality=93,type='jpeg')
        desktop.click('#combatStrip')
        phase('defense')
        expect(desktop.locator('#cpShip')).to_have_text('Anvil Carrack')
        expect(desktop.locator('#cpPlan')).to_be_visible()
        expect(desktop.locator('#cpFaces .cpValue')).to_have_text(['35%','63%','90%','100%'])
        expect(desktop.locator('#cpAlerts')).to_be_hidden()
        expect(desktop.locator('#cpAim')).to_be_visible()
        expect(desktop.locator('#cpBus [data-channel=cooling] b')).to_have_text('Off')
        expect(desktop.locator('#cpBus [data-channel=shields] b')).to_have_text('On')
        expect(desktop.locator('#cpModes b')).to_have_text(['Lag','Off','On','Locked'])
        expect(desktop.locator('#cpMounts b')).to_have_text(['Ready','Off','Ready'])
        expect(desktop.locator('#cpMounts')).to_contain_text('Ballistic <gun>')
        expect(desktop.locator('#cpMounts gun')).to_have_count(0)
        expect(desktop.locator('#cpActions button')).to_be_disabled()
        desktop.wait_for_timeout(500)
        desktop.screenshot(path=PROOF/'combat-power.jpg',quality=94,type='jpeg')
        phase('bubble')
        expect(desktop.locator('#cpFaces .cpValue')).to_have_text(['72%'])
        expect(desktop.locator('#cpAim')).to_be_hidden()
        expect(desktop.locator('#cpPlan')).to_be_hidden()
        phase('split')
        expect(desktop.locator('#cpFaces .cpValue')).to_have_text(['83%','61%'])
        expect(desktop.locator('#cpBus [data-channel=weapons]')).to_contain_text('Major')
        expect(desktop.locator('#cpBus [data-channel=weapons] b')).to_have_text('On')
        expect(desktop.locator('#cpAlerts')).to_have_text('Proximity')
        phase('missile')
        expect(desktop.locator('#cpAlerts')).to_have_text('Incoming missile')
        expect(desktop.locator('#cpFaces .cpValue')).to_have_text(['35%','63%','90%','100%'])
        expect(desktop.locator('#cpNoise')).to_have_text('0')
        phase('split')
        expect(desktop.locator('#cpFaces .cpValue')).to_have_text(['83%','61%'])
        phase('missile')
        expect(desktop.locator('#cpAlerts')).to_have_text('Incoming missile')
        desktop.click('#mfClose')
        expect(desktop.locator('#combatAccess')).to_be_visible()
        desktop.click('#combatAccess')
        expect(desktop.locator('#mfCombat')).to_be_visible()
        desktop.click('#mfClose')
        desktop.keyboard.press('c')
        expect(desktop.locator('#mfCombat')).to_be_visible()
        desktop.click('#mfd [data-screen=map]')
        expect(desktop.locator('#starMap')).to_be_visible()
        desktop.click('#starMap [data-screen=deck]')
        expect(desktop.locator('#actionDeck')).to_be_visible()
        desktop.click('#actionDeck [data-screen=vehicle]')
        expect(desktop.locator('#mfVehicle')).to_be_visible()
        desktop.keyboard.press('m')
        expect(desktop.locator('#starMap')).to_be_visible()
        desktop.keyboard.press('c')
        expect(desktop.locator('#mfCombat')).to_be_visible()
        desktop.click('#mfd .viewFold')
        expect(desktop.locator('#mfd [data-screen=map]')).to_be_hidden()
        desktop.click('#mfClose')
        expect(desktop.locator('.top .viewFold')).to_have_attribute('aria-expanded','false')
        desktop.click('.top .viewFold')
        desktop.screenshot(path=PROOF/'nav-flight.jpg')
        phase('parked')
        assert sent.empty()
        print('PASS compact flight and combat views, power faults, weapons, shields and missile warning',flush=True)
        desktop.click('#flightSettings')
        desktop.click('#quickPair')
        expect(desktop.locator('#touchRemember')).to_be_checked()
        expect(desktop.locator('#touchTransport')).to_have_value('web')
        desktop.select_option('#touchTransport','local')
        desktop.uncheck('#touchRemember')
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
            page=browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True).new_page()
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.set_default_timeout(7500)
            assert page.request.get(url+'api/vehicle').status==403
            assert page.request.get(url+'api/hull').status==403
            assert page.request.get(url+'atlas.js').status==403
            assert page.request.post(url+'pair',data={'code':'00000000'}).status==403
            page.goto(url)
            expect(page.locator('#mfPractice')).to_have_count(0)
            assert 'starlemetry-key' not in page.content()
            page.fill('#mfCode',session['code'])
            with page.expect_response(url+'pair') as pair_reply:
                page.tap('#mfJoin')
            auth={'X-Starlemetry':pair_reply.value.json()['token']}
            expect(page.locator('#mfShip')).to_contain_text('Light freighter')
            assert page.request.post(url+'pair',data={'code':session['code']}).status==403
            for path in ['pilot','touch','flights','diagnostics','display','stream','exit','connect',
                         'settings','settings/export','updates']:
                assert page.request.get(url+'api/'+path,headers=auth).status==404
            frame=page.request.get(url+'api/vehicle',headers=auth).json()
            assert set(frame).isdisjoint({'mission','places','vitals','performance','handle'})
            return page,url,auth

        page,url,auth=pair()
        expect(page.locator('#mfLink')).to_be_hidden()
        expect(page.locator('#mfBadge')).to_have_text('View only')
        assert page.request.post(url+'api/touch/controls',headers=auth,data={'controls':True}).status==404
        assert page.request.post(url+'api/map/model',headers=auth,data={'id':-1}).status==400
        assert page.request.get(url+'api/navigation').status==403
        assert page.request.post(url+'api/map/model',data={'id':0}).status==403
        page.tap('#mfHelp')
        expect(page.locator('#mfAccess')).to_be_visible()
        old_revision=pc('touch')['revision']
        if os.environ.get('STARLEMETRY_CHECK_TRANSFERS')=='1':
            import base64, gzip, json
            root=Path(__file__).resolve().parents[1]
            index=json.loads((root/'.build/touch-index.json').read_bytes())['files']
            total=count=0
            for i,key in enumerate(index):
                if key is None:continue
                response=page.request.post(url+'api/map/model',headers=auth,data={'id':i})
                try:
                    assert response.ok,(key,response.status)
                    data=base64.b64decode(response.json()['data'],validate=True)
                    assert len(data)<=2_900_000 and gzip.decompress(data)==(root/key.lstrip('/')).read_bytes(),key
                    total+=len(data)
                    count+=1
                finally:response.dispose()
            print('PASS',count,'lossless station transfers,',total,'gzip bytes',flush=True)
        invalid={**auth,'Content-Type':'application/json'}
        for body in ['{','null','{"id":"0"}']:
            assert page.request.post(url+'api/map/model',headers=invalid,data=body).status==400
        assert page.request.post(url+'api/map/model',headers=invalid,data=' '*1100+'{}').status==413
        assert page.request.post(url+'api/map/model',headers=auth,data='no').status==415
        assert page.request.get(url+'api/vehicle',headers=auth).ok
        desktop.check('#touchAllow')
        expect(page.locator('#mfAccess')).to_be_hidden()
        expect(page.locator('#mfLink')).to_have_text('Link simulator')
        assert desktop.request.post(base+'api/touch/controls',headers={'X-Starlemetry':desktop.locator('meta[name=starlemetry-key]').get_attribute('content')},
            data={'revision':old_revision,'controls':False}).status==409
        for endpoint in ['actions/lock','actions/trigger','mfd']:
            assert page.request.post(url+'api/'+endpoint,headers=invalid,data='{').status==400
        print('PASS paired malformed JSON, size, media type and session continuity',flush=True)
        with page.expect_response(url+'api/actions/list') as unlock:
            page.tap('#mfLink')
        stale=unlock.value.json()['ticket']
        expect(page.locator('#mfBadge')).to_have_text('Simulator')
        desktop.uncheck('#touchAllow')
        expect(page.locator('#mfBadge')).to_have_text('View only')
        desktop.check('#touchAllow')
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        assert page.request.post(url+'api/actions/trigger',headers=auth,data={
            'ticket':stale,'name':'v_invoke_ping','holdMs':0,'confirmed':True}).json()['status']=='locked'
        desktop.uncheck('#touchAllow')
        expect(page.locator('#mfBadge')).to_have_text('View only')
        expect(page.locator('#mfLink')).to_be_hidden()
        page.route('**/atlas.js',lambda route:route.abort(),times=1)
        page.tap('#mfd [data-screen=map]')
        expect(page.locator('#mfMapStatus')).to_contain_text('Map unavailable')
        expect(page.locator('#mfd [data-screen=map]')).to_be_enabled()
        page.tap('#mfd [data-screen=map]')
        expect(page.locator('#mapLocation')).to_have_text('microTech')
        expect(page.locator('#mfMapStatus')).to_be_hidden()
        expect(page.locator('#mapOverlay')).to_have_attribute('data-loaded','Stanton',timeout=20000)
        expect(page.locator('#mapNotice')).to_be_empty()
        phase('unknown')
        assert 'Prospect' not in str(page.request.get(url+'api/navigation',headers=auth).json())
        phase('parked')
        page.tap('#starMap [data-screen=flight]')
        from adaptive import cockpit
        cockpit(page,phase,photos=True)
        page.tap('#mfd [data-screen=vehicle]')
        expect(page.locator('#mfBadge')).to_have_text('View only')
        assert sent.empty()
        print('PASS offline map, view only help, grant, revoke, stale dashboard and expired ticket')
        assert page.request.post(url+'api/actions/list',headers=auth,data={}).status==404
        assert page.request.post(url+'api/actions/trigger',headers=auth,data={}).status==404
        expect(page.locator('#mfPractice')).to_have_count(0)
        expect(page.locator('[data-slot="3"]')).to_be_disabled()
        phase('defense')
        expect(page.locator('#mfShip')).to_have_text('Anvil Carrack')
        page.wait_for_timeout(600)
        page.screenshot(path=PROOF/'preview-mfd-phone.jpg',quality=94,type='jpeg')
        page.tap('#mfExpand')
        expect(page.locator('#mfExpand')).to_have_attribute('aria-pressed','true')
        expect(page.locator('#mfEdit')).to_be_hidden()
        expect(page.locator('#mfBadge')).to_have_text('View only')
        for w,h in [(390,844),(320,740),(844,390),(1024,768)]:
            page.set_viewport_size({'width':w,'height':h})
            page.wait_for_timeout(220)
            assert page.locator('#mfd').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(w,h)
            assert page.locator('#mfGrid button').evaluate_all('buttons=>buttons.length===12 && buttons.every(b=>b.clientHeight>=56)')
            page.screenshot(path=PROOF/f'cockpit-{w}.jpg',quality=92,type='jpeg')
        page.set_viewport_size({'width':390,'height':844})
        page.tap('#mfDim')
        expect(page.locator('body')).to_have_class('touchMfd night')
        page.tap('#mfSwitch')
        expect(page.locator('#mfCombat')).to_be_visible()
        page.tap('#mfExpand')
        expect(page.locator('#mfExpand')).to_have_attribute('aria-pressed','false')
        page.tap('#mfDim');page.tap('#mfDim')
        expect(page.locator('body')).to_have_class('touchMfd')
        expect(page.locator('#cpPreview')).to_be_visible()
        assert page.locator('#cpPreview').evaluate('img=>img.naturalWidth===384 && img.naturalHeight===384')
        expect(page.locator('#cpActions button')).to_have_count(0)
        for w,h in [(390,844),(360,740),(844,390),(768,1024),(1024,768),(1280,800)]:
            page.set_viewport_size({'width':w,'height':h})
            page.wait_for_timeout(110)
            assert page.locator('#mfd').evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(w,h)
            assert page.locator('#mfSwitch').evaluate('e=>e.clientHeight>=44')
            if w in (390,844,1024):
                expect(page.locator('#cpBus')).to_be_in_viewport()
                assert page.locator('#cpFaces .cpValue').evaluate_all("""labels=>{
                    const box=document.querySelector('#cpScope').getBoundingClientRect();
                    return labels.length===4 && labels.every(label=>{
                        const bounds=label.getBoundingClientRect();
                        return bounds.height>=12 && bounds.left>=box.left && bounds.right<=box.right &&
                            bounds.top>=box.top && bounds.bottom<=box.bottom;
                    });
                }"""),(w,h)
                page.screenshot(path=PROOF/f'combat-power-{w}.jpg',quality=92,type='jpeg')
            if w<=900:
                page.tap('#cpTabs [data-panel=guns]')
                expect(page.locator('#cpMounts')).to_be_visible()
                expect(page.locator('#cpScope')).to_be_in_viewport()
                page.tap('#cpTabs [data-panel=power]')
        assert sent.empty()
        page.tap('#mfSwitch')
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
        expect(page.locator('#mfBadge')).to_have_text('View only')
        assert sent.empty()
        desktop.click('#touchStop')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        page.context.close()
        assert not pc('touch')['remembered']
        # A 0.9 layout used a deploy-only ID for its generic gear button.
        old=pc('mfd')['Fixture_Light']
        old[7]=dict(name='v_deploy_landing_system',label='Gear',holdMs=0,color='mint')
        old[8]=dict(name='v_deploy_landing_system',label='',holdMs=0,color='gold',directional=True)
        pc('mfd','POST',dict(ship='Fixture_Light',slots=old))
        desktop.check('#touchRemember')
        desktop.check('#touchCommands');desktop.click('#touchStart')
        expect(desktop.locator('#touchQr svg')).to_be_visible()
        expect(desktop.locator('#touchInvite')).to_contain_text('Safari may warn')
        cert=desktop.locator('#touchInvite summary')
        cert.click()
        fingerprint=pc('touch')['session']['fingerprint']
        expect(desktop.locator('#touchPrint')).to_have_text(':'.join(fingerprint[i:i+2] for i in range(0,64,2)))
        cert.click()
        page,url,auth=pair()
        expect(page.locator('#mfLink')).to_have_text('Link simulator')
        page.tap('#mfLink')
        expect(page.locator('#mfBadge')).to_have_text('Simulator')
        expect(page.locator('[data-slot="3"] strong')).to_have_text('Pulse')
        gear=page.locator('[data-slot="7"]')
        expect(gear).to_contain_text('Down')
        gear.tap()
        assert sent.get(timeout=3)=='action v_toggle_landing_system tap'
        phase('cruise')
        expect(gear).to_contain_text('Up')
        gear.tap()
        assert sent.get(timeout=3)=='action v_toggle_landing_system tap'
        phase('gear');page.wait_for_timeout(450)
        expect(gear).to_be_disabled()
        expect(gear).to_contain_text('Deploying')
        phase('low')
        expect(gear).to_be_enabled()
        expect(gear).to_contain_text('Down')
        phase('parked')
        page.tap('[data-slot="3"]')
        assert sent.get(timeout=3)=='action v_invoke_ping 500'
        expect(page.locator('#mfMessage')).to_contain_text('Accepted')
        page.wait_for_timeout(570)
        page.tap('[data-slot="1"]')
        expect(page.locator('#mfGuard')).to_be_visible()
        page.tap('#mfReject');assert sent.empty()
        page.tap('#mfSwitch')
        page.tap('#cpTabs [data-panel=controls]')
        power=page.locator('#cpActions [data-action="v_power_set_off"]')
        power.tap()
        expect(page.locator('#mfGuard')).to_be_visible()
        page.tap('#mfReject');assert sent.empty()
        power.tap()
        page.tap('#mfConfirm')
        assert sent.get(timeout=3)=='action v_power_set_off tap'
        expect(page.locator('#mfMessage')).to_contain_text('Accepted')
        expect(page.locator('#mfMessage')).to_have_attribute('data-tone','accepted')
        expect(page.locator('#cpBus [data-channel=plant] b')).to_have_text('On')
        page.wait_for_timeout(470)
        page.tap('#mfSwitch')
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
        slots=pc('mfd')['Fixture_Light']
        assert slots[6]['name']=='v_lock_all_doors'
        assert slots[7]['name']=='v_toggle_landing_system' and slots[8]['name']=='v_deploy_landing_system'
        page.wait_for_timeout(950)
        page.tap('#mfLink');expect(page.locator('#mfBadge')).to_have_text('Simulator')
        page.tap('#mfSwitch')
        power.tap()
        expect(page.locator('#mfGuard')).to_be_visible()
        phase('rover')
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        expect(page.locator('#mfGuard')).to_be_hidden()
        expect(page.locator('#cpBus b')).to_have_text(['—']*9)
        page.tap('#mfSwitch')
        expect(page.locator('#mfUnits')).to_have_text('km/h')
        expect(page.locator('#mfLayout')).to_have_text('Shared layout')
        phase('parked')
        expect(page.locator('#mfLayout')).to_have_text('Vehicle layout')
        page.wait_for_timeout(850)
        phase('directional')
        page.reload()
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        expect(page.locator('#mfLink')).to_have_text('Link simulator')
        assert page.request.get(url+'api/vehicle',headers=auth).status==403
        assert not page.evaluate('document.cookie')
        other=browser.new_page(ignore_https_errors=True)
        other.goto(url)
        expect(other.locator('#mfPairTitle')).to_have_text('Device already paired')
        assert other.request.post(url+'resume',headers={'X-Starlemetry-Resume':'open'}).status==403
        other.close()
        page.tap('#mfLink')
        expect(page.locator('#mfBadge')).to_have_text('Simulator')
        gear.tap()
        assert sent.get(timeout=3)=='action v_deploy_landing_system tap'
        phase('low');expect(gear).to_contain_text('Down')
        gear.tap()
        assert sent.get(timeout=3)=='action v_retract_landing_system tap'
        page.wait_for_timeout(880)
        fingerprint=pc('touch')['session']['fingerprint']
        page.reload()
        expect(page.locator('#mfBadge')).to_have_text('Locked')
        expect(page.locator('#mfShip')).to_contain_text('Light freighter')
        expect(page.locator('#mfPractice')).to_have_count(0)
        assert not errors and sent.empty(),errors
        print('PASS authenticated phone, reload, untrusted browser, gear toggle, directional fallback, live lock',flush=True)
        expect(desktop.locator('#touchUnpair')).to_be_visible()
        second=page.context.new_page()
        second.goto(url)
        expect(second.locator('#mfShip')).to_contain_text('Light freighter')
        expect(page.locator('#mfMessage')).to_contain_text('another tab')
        page.close()
        page=second
        desktop.click('#touchStop')
        expect(page.locator('#mfMessage')).to_contain_text('Link lost')
        expect(page.locator('#mfLink')).to_be_disabled()
        expect(page.locator('#mfBadge')).to_have_text('Offline')
        desktop.uncheck('#touchAllow')
        expect(desktop.locator('#touchAllow')).to_be_enabled()
        assert pc('touch')['allowed'] is False
    with child(launcher,'--no-browser','--simulator') as again:
        base=bridge_url(again);desktop.goto(base)
        assert pc('mfd')['Fixture_Light'][3]['label']=='Pulse'
        assert pc('touch')['session'] is None and pc('touch')['remembered']
        desktop.click('#flightSettings');desktop.click('#quickPair')
        expect(desktop.locator('#touchAllow')).not_to_be_checked()
        desktop.check('#touchAllow')
        expect(desktop.locator('#touchAllow')).to_be_enabled()
        assert pc('touch')['allowed'] is True
        desktop.click('#touchResume')
        expect(desktop.locator('#touchUrl')).to_have_text(url)
        expect(page.locator('#mfBadge')).to_have_text('Locked',timeout=12000)
        assert pc('touch')['session']['fingerprint']==fingerprint
    with child(launcher,'--no-browser','--simulator') as again:
        base=bridge_url(again);desktop.goto(base)
        saved=pc('touch')['session']
        assert saved['url']==url and saved['code'] is None and saved['fingerprint']==fingerprint
        page.reload()
        expect(page.locator('#mfd')).to_be_visible()
        expect(page.locator('#mfLink')).to_be_disabled()
        assert pc('touch')['session']['device']
        desktop.click('#flightSettings');desktop.click('#quickPair')
        desktop.click('#touchUnpair')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        expect(page.locator('#mfMessage')).to_contain_text('Link lost')
        assert not pc('touch')['remembered'] and not errors,errors
        page.context.close()
    with child(launcher,'--no-browser','--simulator') as again:
        base=bridge_url(again);desktop.goto(base)
        assert pc('touch')['session'] is None and not pc('touch')['remembered']
        print('PASS pause, resume, launcher restart, same certificate, unpair across restart')
    desktop.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.build') as folder,sync_playwright() as pw:
        os.environ['TEMP']=os.environ['TMP']=folder
        browser=pw.chromium.launch(executable_path=CHROME,headless=True)
        run(browser)
        browser.close()
