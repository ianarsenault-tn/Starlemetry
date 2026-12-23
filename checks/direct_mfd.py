"""Isolated two-browser MFD. Set SL_MFD_LIVE=1 to use the deployed introduction service."""
from pathlib import Path
from threading import Thread
from queue import Queue
import os, tempfile
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, ROOT, PROOF, child, bridge_url

LIVE = os.environ.get('SL_MFD_LIVE')=='1'
ORIGIN = 'https://mfd.starlemetry.com'
LOCAL = 'http://127.0.0.1:52789'
launcher = os.environ.get('STARLEMETRY_EXE','Starlemetry.exe')

def local(route):
    # Keep the actual Worker, WebSocket and WebRTC exchange. Only change the
    # service origin for Wrangler's local HTTP emulator.
    res=route.fetch()
    headers=dict(res.headers)
    host='ws://127.0.0.1:52789'
    headers['content-security-policy']=headers['content-security-policy'].replace('wss://mfd.starlemetry.com',host)
    route.fulfill(response=res,headers=headers,body=res.body().replace(b'wss://mfd.starlemetry.com',host.encode()))

def run(pc_browser,phone_browser):
    failures=[]
    signals=[]
    desktop=pc_browser.new_page(viewport={'width':1360,'height':900})
    phone=phone_browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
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
            import re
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
        phone.fill('#mfCode','00000000');phone.click('#mfJoin')
        expect(phone.locator('#mfPairNote')).to_contain_text('eight digits')
        phone.fill('#mfCode',pin);phone.click('#mfJoin')
        expect(phone.locator('#mfd')).to_be_visible()
        assert state()['remembered'] and invite()[0]!=url
        expect(phone.locator('#mfSpeed')).to_have_text('0')
        expect(phone.locator('#mfLink')).to_be_enabled()
        assert sent.empty()
        phone.tap('#mfLink')
        expect(phone.locator('#mfBadge')).to_have_text('Simulator')
        phone.tap('[data-slot="0"]')
        assert sent.get(timeout=6).startswith("action ")
        assert len(signals)==2 and all(t is bytes and 64<=n<=16384 for t,n in signals),signals
        print('PASS rejected wrong code, rotated invitation, simulator telemetry, explicit unlock and one action',flush=True)
        phone.reload()
        expect(phone.locator('#mfd')).to_be_visible(timeout=25000)
        expect(phone.locator('#mfBadge')).to_have_text('Locked')
        phone.wait_for_timeout(850)
        phone.tap('#mfEdit')
        phone.fill('#mfLabel','Saved')
        phone.tap('#mfSave')
        expect(phone.locator('#mfEditor')).to_be_hidden()
        expect(phone.locator('[data-slot="0"] strong')).to_have_text('Saved')
        phone.screenshot(path=PROOF/'direct-phone.png')
        desktop.click('#touchStop')
        expect(desktop.locator('#touchResume')).to_be_visible()
        expect(phone.locator('#mfMessage')).to_contain_text('PC')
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
        desktop.click('#touchUnpair')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        assert not state()['remembered'] and not state()['session']
        print('PASS app restart, resume, reconnect, unpair',flush=True)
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
        assert not state()['remembered']
        desktop.click('#touchStop')
        expect(desktop.locator('#touchSetup')).to_be_visible()
        assert not state()['session']
        print('PASS temporary view-only connection and cancellation',flush=True)
        assert not failures,failures
    desktop.close();phone.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT/'.build') as folder,sync_playwright() as pw:
        os.environ['TEMP']=os.environ['TMP']=folder
        with pw.chromium.launch(executable_path=CHROME if LIVE else None,headless=True) as pc, pw.chromium.launch(headless=True) as mobile:
            run(pc,mobile)
