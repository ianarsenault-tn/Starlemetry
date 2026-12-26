"""Isolated two-browser MFD. Set SL_MFD_LIVE=1 to use the deployed introduction service."""
from pathlib import Path
from threading import Thread
from queue import Queue
import os, re, tempfile
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, ROOT, PROOF, child, bridge_url

LIVE = os.environ.get('SL_MFD_LIVE')=='1'
ORIGIN = 'https://mfd.starlemetry.com'
LOCAL = 'http://127.0.0.1:52789'
launcher = os.environ.get('STARLEMETRY_EXE','Starlemetry.exe')

def local(route):
    serve_local(route)

def serve_local(route,source=None):
    # Keep the actual Worker, WebSocket and WebRTC exchange. Only change the
    # service origin for Wrangler's local HTTP emulator.
    res=route.fetch()
    headers=dict(res.headers)
    for name in ('content-encoding','content-length'):headers.pop(name,None)
    host='ws://127.0.0.1:52789'
    headers['content-security-policy']=headers['content-security-policy'].replace('wss://mfd.starlemetry.com',host)
    body=res.body() if source is None else source.read_bytes()
    route.fulfill(response=res,headers=headers,body=body.replace(b'wss://mfd.starlemetry.com',host.encode()))

def run(pc_browser,phone_browser):
    failures=[]
    signals=[]
    desktop=pc_browser.new_page(viewport={'width':1360,'height':900})
    gallery=not LIVE and os.getenv('STARLEMETRY_GALLERY')=='1'
    phone=phone_browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,
        device_scale_factor=2 if gallery else 1)
    def public_photo(name):
        if gallery:
            phone.screenshot(path=PROOF/('preview-'+name+'.jpg'),quality=94,type='jpeg')
    def watch(ws):
        if '/signal/v1/' not in ws.url:return
        ws.on('framesent',lambda data:signals.append((type(data),len(data))))
    phone.on('request',lambda r:failures.append('Unexpected remote API') if '/api/' in r.url else None)
    for pg in [desktop,phone]:
        pg.on('websocket',watch)
        pg.set_default_timeout(16000)
        pg.on('pageerror',lambda err:failures.append(str(err)[:120]))
        if os.environ.get('SL_MFD_DEBUG'):
            name='PC' if pg==desktop else 'phone'
            pg.on('console',lambda e,n=name:print(n,re.sub('[0-9a-fA-F]{32,}', '[id]', e.text)[:160],flush=True) if e.type=='error' or e.text.startswith('TEST') else None)
            pg.add_init_script("""{
              const Real=window.RTCPeerConnection;
              window.RTCPeerConnection=class extends Real {
                constructor(...args){
                  super(...args);
                  this.addEventListener('iceconnectionstatechange',()=>console.log('TEST ICE',this.iceConnectionState));
                  this.addEventListener('icecandidate',e=>console.log('TEST gathered',e.candidate?.type,e.candidate?.protocol));
                }
                async setRemoteDescription(sdp){
                  console.log('TEST remote',sdp.type);
                  return super.setRemoteDescription(sdp).catch(e=>{console.log('TEST',e.name);throw e});
                }
              }
            }""")
    if not LIVE:
        desktop.route('http://127.0.0.1:*/',local)
        phone.route(LOCAL+'/',local)
        phone.route(LOCAL+'/app.js',local)
    def state():
        return desktop.evaluate("""async()=> (await fetch('/api/touch',{headers:{'X-Starlemetry':key}})).json()""")
    def invite():
        sess=state()['session']
        assert sess['link'] and sess['url']==ORIGIN+'/' and sess['fingerprint'] is None
        return (ORIGIN if LIVE else LOCAL)+'/#v1.'+sess['link']['seed'], sess['code']
    def begin(app):
        desktop.goto(bridge_url(app))
        # Optionally exercise the real adapter's private IP while keeping
        # the simulator, test profile and game commands isolated.
        if ip := os.environ.get('SL_MFD_TEST_ADDRESS'):
            import ipaddress
            assert ipaddress.IPv4Address(ip).is_private
            desktop.evaluate("""ip=>{
              const original=directMfd;
              directMfd=opts=>original({...opts,address:ip});
            }""",ip)
        desktop.click('#flightSettings')
        desktop.click('#quickPair')
    def check_page():
        try:expect(phone.locator('#mfInvite')).to_be_visible(timeout=23000)
        except AssertionError:
            print('PC',desktop.locator('#touchNote').inner_text(),'Phone',phone.locator('#mfPairNote').inner_text(),'errors',failures,flush=True)
            raise
        assert phone.evaluate('!location.hash && isSecureContext')
        assert phone.evaluate('document.body.scrollWidth<=innerWidth')
    def launch():return child(launcher,'--no-browser','--simulator')
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,launch() as app:
        assert 'ready' in sim.stdout.readline()
        sent=Queue()
        Thread(target=lambda:[sent.put(line.strip()) for line in sim.stdout],daemon=True).start()
        begin(app)
        assert state()['session'] is None
        desktop.keyboard.press('Escape');desktop.keyboard.press('Escape')
        desktop.click('#signal');desktop.get_by_role('button',name='Start simulator').click()
        sim.stdin.write('parked\n');sim.stdin.flush()
        for _ in range(50):
            if desktop.evaluate("online==='online' && recent?.game===3"):break
            desktop.wait_for_timeout(100)
        else: raise AssertionError("No simulator data")
        desktop.click('#flightSettings');desktop.click('#quickPair')
        desktop.check('#touchCommands');desktop.click('#touchStart')
        expect(desktop.locator('#touchQr svg')).to_be_visible()
        expect(desktop.locator('#touchLocal')).to_be_hidden()
        url,pin=invite()
        phone.goto(url)
        check_page()
        print('PASS trusted MFD page, fragment removed, direct data channel established',flush=True)
        if not LIVE:
            headers={'X-Starlemetry':desktop.locator('meta[name=starlemetry-key]').get_attribute('content'),
                     'X-Mfd-Link':state()['session']['link']['id'],'X-Mfd-Operation':'pair','Content-Type':'application/json'}
            reply=desktop.request.post(desktop.evaluate('location.origin')+'/api/touch/link',headers=headers,data='{')
            assert reply.status==400,reply.status
        phone.fill('#mfCode','00000000');phone.click('#mfJoin')
        expect(phone.locator('#mfPairNote')).to_contain_text('eight digits')
        phone.fill('#mfCode',pin);phone.click('#mfJoin')
        expect(phone.locator('#mfd')).to_be_visible()
        assert state()['remembered'] and invite()[0]!=url
        expect(phone.locator('#mfSpeed')).to_have_text('0')
        expect(phone.locator('#mfLink')).to_be_enabled()
        if gallery:
            sim.stdin.write('illuminated\n');sim.stdin.flush()
            expect(phone.locator('#mfShip')).to_have_text('Anvil Carrack')
            phone.set_viewport_size(dict(width=844,height=390))
            expect(phone.locator('[data-slot="1"]')).to_have_attribute('data-reading','Down')
            expect(phone.locator('[data-slot="2"]')).to_have_attribute('data-reading','On')
            expect(phone.locator('#mfd [data-screen=map]')).to_be_visible()
            phone.wait_for_timeout(1000)
            public_photo('mfd-lights')
            phone.set_viewport_size(dict(width=390,height=844))
            sim.stdin.write('parked\n');sim.stdin.flush()
            expect(phone.locator('#mfSpeed')).to_have_text('0')
        assert sent.empty()
        phone.tap('#mfLink')
        expect(phone.locator('#mfBadge')).to_have_text('Simulator')
        phone.tap('[data-slot="0"]')
        assert sent.get(timeout=6).startswith("action ")
        assert len(signals)==2 and all(t is bytes and 64<=n<=16384 for t,n in signals),signals
        print('PASS rejected wrong code, rotated invitation, simulator telemetry, explicit unlock and one action',flush=True)
        expect(desktop.locator('#touchAllow')).to_be_checked()
        desktop.uncheck('#touchAllow')
        expect(phone.locator('#mfBadge')).to_have_text('View only')
        expect(phone.locator('#mfLink')).to_be_hidden()
        phone.tap('#mfHelp')
        expect(phone.locator('#mfAccess')).to_contain_text('Allow game controls')
        phone.screenshot(path=PROOF/'paired-help.png')
        public_photo('mobile-help')
        phone.tap('#mfAccess button')
        busy=[]
        # Measure real request intervals without emitting any frame or credential.
        desktop.evaluate("""()=>{
          const original=window.fetch;
          window.mapPolls=[];
          window.fetch=(path,init)=>{
            if(init?.headers?.['X-Mfd-Operation']==='navigation')mapPolls.push(performance.now());
            return original(path,init);
          };
        }""")
        def busy_once(route):
            if route.request.headers.get('x-mfd-operation')=='map/model':
                busy.append(route.request.post_data_json['id'])
                if len(busy)==1:return route.fulfill(status=429)
            route.continue_()
        if not LIVE:desktop.route('**/api/touch/link',busy_once)
        phone.tap('#mfSwitch')
        phone.tap('#mfd [data-screen=map]')
        expect(phone.locator('#mapLocation')).to_have_text('microTech')
        expect(phone.locator('#mapOverlay')).to_have_attribute('data-loaded','Stanton',timeout=25000)
        expect(phone.locator('#mapNotice')).to_be_empty()
        if not LIVE:
            phone.tap('#mineOpen')
            phone.fill('#mineSearch','Quantainium')
            phone.select_option('#mineRegion','Belt')
            expect(phone.locator('#mineList')).to_contain_text('Aaron Halo')
            phone.tap('#mineClose')
            expect(phone.locator('#mineLabel')).to_have_text('Mining')
            desktop.unroute('**/api/touch/link',busy_once)
            assert len(busy)>1 and busy[0]==busy[1],busy
            assert phone.evaluate("performance.getEntriesByType('resource').some(e=>e.name.includes('/atlas-'))")
            phone.tap('#mapBrowse')
            preview=phone.locator('#mapResults img[src]').first
            expect(preview).to_have_attribute('src',re.compile('^data:image/webp;base64,'),timeout=12000)
            assert preview.evaluate('async img=>{await img.decode();return img.naturalWidth}')>0
            phone.tap('#mapBrowse')
        phone.screenshot(path=PROOF/'paired-system.png')
        sim.stdin.write('station\n');sim.stdin.flush()
        expect(phone.locator('#mapTarget')).to_have_text('Port Tressler')
        phone.tap('#mapJump')
        expect(phone.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
        expect(phone.locator('#mapNotice')).to_be_empty()
        phone.wait_for_timeout(750)
        phone.screenshot(path=PROOF/'paired-station.png')
        public_photo('mobile-station')
        phone.fill('#mapSearch','Wiley Flats')
        expect(phone.locator('#mapResults')).to_be_visible()
        phone.press('#mapSearch','Enter')
        expect(phone.locator('#mapTitle')).to_have_text('Wiley Flats')
        expect(phone.locator('#mapInfo')).to_contain_text('Wala')
        expect(phone.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/Wala.glb')
        expect(phone.locator('#mapNotice')).to_be_empty()
        phone.tap('#mapPin')
        expect(phone.locator('#mapPlanName')).to_have_text('Wala / Wiley Flats')
        if not LIVE:
            phone.tap('#planOpen')
            phone.tap('#planSave')
            expect(phone.locator('#planSaved')).to_have_text('Saved 1')
            phone.tap('#planClose')
            print('PASS direct WebRTC flight plan save in View only')
        phone.wait_for_timeout(850)
        for w,h in [(390,844),(320,640),(844,390),(768,1024),(1024,768)]:
            phone.set_viewport_size(dict(width=w,height=h))
            phone.wait_for_timeout(250)
            phone.screenshot(path=PROOF/f'paired-map-{w}.png')
            if w in (390,1024):public_photo('mobile-map' if w==390 else 'mobile-map-wide')
            bounds=phone.evaluate("""()=>['starMap','mapOverlay','mapPin','mapPois','mapSearch'].filter(id=>{
                const b=document.getElementById(id).getBoundingClientRect()
                return !(b.top>=0&&b.bottom<=innerHeight+1&&b.right<=innerWidth+1&&b.left>=0&&b.height>=36)
            })""")
            assert not bounds,(w,h,bounds)
        phone.set_viewport_size(dict(width=390,height=844))
        phone.tap('#mapBrowse')
        expect(phone.locator('#mapResults')).to_be_visible()
        phone.tap('#mapBrowse')
        phone.tap('#mapPois')
        expect(phone.locator('#mapPois')).to_have_attribute('aria-checked','false')
        phone.tap('#starMap [data-screen=flight]')
        expect(phone.locator('#mfGrid')).to_be_hidden()
        def phase(name):
            sim.stdin.write(name+'\n');sim.stdin.flush()
            phone.wait_for_timeout(260)
        expect(phone.locator('#mfDestination')).to_have_text('Port Tressler')
        phase('parked')
        expect(phone.locator('#mfFlight')).to_be_visible()
        phone.wait_for_timeout(400)
        assert phone.locator('.mfDial').evaluate('e=>e.clientHeight>160 && e.clientWidth>240')
        times=desktop.evaluate('mapPolls')
        assert len(times)>2,'No navigation updates during map use'
        intervals=sorted(b-a for a,b in zip(times,times[1:]))
        print('Map poll intervals (ms) median',round(intervals[len(intervals)//2]),'max',round(intervals[-1]),flush=True)
        phone.screenshot(path=PROOF/'paired-flight.png')
        public_photo('mobile-flight')
        if not LIVE:
            from adaptive import cockpit
            cockpit(phone,phase)
        phone.tap('#mfd [data-screen=map]')
        expect(phone.locator('#mapPlanName')).to_have_text('Wala / Wiley Flats')
        phone.tap('#starMap [data-screen=combat]')
        expect(phone.locator('#mfCombat')).to_be_visible()
        phone.tap('#mfEdit')
        expect(phone.locator('#mfEditor')).to_be_visible()
        phone.tap('#mfCancel')
        sim.stdin.write('parked\n');sim.stdin.flush()
        phone.tap('#mfHelp')
        desktop.check('#touchAllow')
        expect(phone.locator('#mfAccess')).to_be_hidden()
        expect(phone.locator('#mfBadge')).to_have_text('Locked')
        expect(phone.locator('#mfLink')).to_have_text('Link simulator')
        assert sent.empty() and len(signals)==2 and state()['session']['controls']
        print('PASS direct map models, mobile POIs, waypoints, live target and permission changes without re-pairing',flush=True)
        resumes=[]
        def temporary(route):
            if route.request.headers.get('x-mfd-operation')=='resume':
                resumes.append(True)
                if len(resumes)==1:return route.fulfill(status=503)
            route.continue_()
        if not LIVE:desktop.route('**/api/touch/link',temporary)
        phone.reload()
        expect(phone.locator('#mfd')).to_be_visible(timeout=35000)
        if not LIVE:
            desktop.unroute('**/api/touch/link',temporary)
            assert len(resumes)==2 and sent.empty()
            print('PASS busy map retry and temporary resume failure recovered without duplicate commands',flush=True)
        expect(phone.locator('#mfBadge')).to_have_text('Locked')
        phone.wait_for_timeout(850)
        phone.tap('#mfEdit')
        phone.fill('#mfLabel','Saved')
        if not LIVE:
            phone.tap('#mfManage')
            phone.select_option('#mfTemplate','flight')
            phone.tap('#mfAddPage')
            phone.fill('#mfPageName','Dock')
            phone.tap('#mfApply')
            phone.tap('#mfPrev')
        phone.tap('#mfSave')
        expect(phone.locator('#mfEditor')).to_be_hidden()
        expect(phone.locator('[data-slot="0"] strong')).to_have_text('Saved')
        if not LIVE:
            phone.tap('#mfNext')
            expect(phone.locator('#mfPage')).to_have_value('1')
            expect(phone.locator('#mfPage option').last).to_have_text('Dock')
            expect(phone.locator('#mfBadge')).to_have_text('Locked')
            assert sent.empty()
            print('PASS multi-page draft, direct channel save and switch with controls locked')
        phone.screenshot(path=PROOF/'direct-phone.png')
        desktop.click('#touchStop')
        expect(desktop.locator('#touchResume')).to_be_visible()
        expect(phone.locator('#mfBadge')).to_have_text('Offline')
        expect(phone.locator('#mfMessage')).to_contain_text('PC')
        expect(phone.locator('#mfEdit')).to_be_disabled()
        expect(phone.locator('#mfEdit')).not_to_contain_text('Retry layout')
        assert state()['session'] is None
        print('PASS remembered browser reconnect, controls relocked, layout save, pause',flush=True)
    with launch() as app:
        begin(app)
        assert state()['remembered'] and not state()['session']
        desktop.click('#touchResume')
        for _ in range(120):
            if (state()['session'] or {}).get('device'):break
            desktop.wait_for_timeout(250)
        else: raise AssertionError("Did not resume")
        phone.reload()
        expect(phone.locator('#mfd')).to_be_visible(timeout=30000)
        # Wait for the PC to finish refreshing the resumed pairing.
        expect(desktop.locator('#touchAllow')).to_be_enabled()
        desktop.click('#touchUnpair')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        assert not state()['remembered'] and not state()['session']
        if not LIVE:
            phone.reload()
            expect(phone.locator('#mfForget')).to_be_visible(timeout=12000)
            assert phone.evaluate('document.body.scrollWidth<=innerWidth')
            phone.screenshot(path=PROOF/'paired-recovery.png')
            phone.once('dialog',lambda dialog:dialog.accept())
            phone.tap('#mfForget')
            expect(phone.locator('#mfPairTitle')).to_have_text('PC forgotten')
            assert phone.evaluate("localStorage.getItem('starlemetry.device.v1')===null")
        print('PASS app restart, resume, reconnect, unpair',flush=True)
        # A previously installed 0.12 PC won't advertise the map. Its direct
        # channel must not receive operations it doesn't understand.
        legacy_ops=[]
        def legacy(route):
            op=route.request.headers.get('x-mfd-operation')
            legacy_ops.append(op)
            if op!='pair':return route.continue_()
            response=route.fetch()
            login=response.json()
            login.pop('navigation',None)
            login.pop('workspaces',None)
            login.pop('plans',None)
            route.fulfill(response=response,json=login)
        desktop.route('**/api/touch/link',legacy)
        desktop.uncheck('#touchRemember')
        desktop.uncheck('#touchCommands')
        desktop.click('#touchStart')
        expect(desktop.locator('#touchQr svg')).to_be_visible()
        url,pin=invite()
        phone.goto(url)
        check_page()
        phone.fill('#mfCode',pin);phone.click('#mfJoin')
        expect(phone.locator('#mfd')).to_be_visible()
        expect(phone.locator('#mfLink')).to_be_hidden()
        expect(phone.locator('#mfBadge')).to_have_text('View only')
        expect(phone.locator('#mfd [data-screen=map]')).to_have_count(0)
        phone.tap('#mfHelp')
        expect(phone.locator('#mfAccessPc')).to_contain_text('older version')
        phone.tap('#mfAccess button')
        phone.tap('#mfd [data-screen=combat]')
        expect(phone.locator('#mfCombat')).to_be_visible()
        assert 'vehicle' in legacy_ops and not {'navigation','map/model','workspace/read','workspace/save','plan','plan/save'}.intersection(legacy_ops)
        assert not state()['remembered']
        desktop.click('#touchStop')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        assert not state()['session']
        print('PASS temporary view-only connection, legacy host compatibility and cancellation',flush=True)
        assert not failures,failures
    desktop.close();phone.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT/'.build') as folder,sync_playwright() as pw:
        os.environ['TEMP']=os.environ['TMP']=folder
        with pw.chromium.launch(executable_path=CHROME if LIVE else None,headless=True) as pc, pw.chromium.launch(headless=True,args=['--enable-unsafe-swiftshader']) as mobile:
            run(pc,mobile)
