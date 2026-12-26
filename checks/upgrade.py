"""Upgrade from the public ZIP in an isolated simulator profile."""
from pathlib import Path
import argparse, hashlib, socket, ssl, zipfile
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, VERSION, child, bridge_url
from installation import run, digest

def session(page,base):
    key=page.locator('meta[name=starlemetry-key]').get_attribute('content')
    def request(path,method='GET',data=None,status=None):
        result=page.request.fetch(base+'api/'+path,method=method,data=data,headers={'X-Starlemetry':key})
        assert (result.ok if status is None else result.status==status),(path,result.status)
        if result.status==200 and result.body():return result.json()
    return request

def verify(browser,previous):
    errors=[]
    prev={}
    ship='Fixture_Light'
    slots=[dict(name='v_deploy_landing_system',label='Gear',holdMs=500,color='mint')]+[None]*11
    routes=['mfd','instruments','action-pins','display']
    def desktop(app,version):
        base=bridge_url(app,version)
        page=browser.new_page(viewport={'width':1440,'height':900})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_default_timeout(9500)
        page.goto(base)
        return page,session(page,base)
    trusted={'f1ce79fe64edcd37d376a80ba0c22f4236f74cb60d8e981d420015cc62b5b225':'0.13.1',
             '3d3ce29af4b0dbb17cbddec1ac9d63ac3d4927b09d5da1cc99c3d9a9978de833':'0.15',
             'fda8d99b2dfef158e6712a1e6f26ad8c1fcd4c51b21390b510aa24ed9c4a8e4b':'0.16',
             '09f00971285c1e5d236db0358b882f64bac45008ab9f76655054eb058c2180af':'0.17',
             'ce78dc412f3713645921e5d36250c5e521e5afa7fc5cb384b03bad2eb8d9002a':'0.18',
             'dc3d22e86ccd56f1fbfd3c9442c94e12a627bce40082c3ad305135b822f84451':'0.19',
             '20d7e7860115303b4c64350e7c694b24984f1eaad1d90e3a6acaa3ee4e477b8b':'1.0',
             'f216fadfa790823c11705f431ae92fe31e04bb4b56ab3f977ffcb709a052a878':'1.0.1',
             'bbf6550d39d0b6193a9f3d5ef9835822ffc60c0233f59270343051793a7d7d6f':'1.0.2'}
    source=trusted[digest(previous)]
    def before(work):
        version=tuple(map(int,source.split('.')))
        with zipfile.ZipFile(previous) as z:z.extractall(work)
        old=work/'Starlemetry'
        with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(old/'Starlemetry.exe','--no-browser','--simulator') as app:
            assert 'ready' in sim.stdout.readline()
            p,pc=desktop(app,source)
            p.click('#signal')
            p.get_by_role('button',name='Start simulator').click()
            sim.stdin.write('parked\n');sim.stdin.flush()
            for _ in range(80):
                if p.evaluate("online==='online' && recent?.game===3"):break
                p.wait_for_timeout(100)
            else:raise AssertionError('No simulator signal')
            pc('record/start','POST')
            if version>=(0,17):pc('record/bookmark','POST')
            pc('mfd','POST',dict(ship=ship,slots=slots))
            if version>=(0,16):
                route=['m/0','m/0/marker/om1']
                prev['plan']=pc('plan/save','POST',dict(pc('plan'),saved=route,favorites=route[:1],stops=route[::-1]))
                assert prev['plan']['stops']==route[::-1]
            if version>=(0,15):
                snap=pc('workspace/read','POST',dict(ship=ship))
                pages=[dict(title='Docking',slots=slots),dict(title='Cruise',slots=list(reversed(slots)))]
                pc('workspace/save','POST',dict(ship=ship,revision=snap['revision'],pages=pages))
                prev['workspace']=pc('workspace/read','POST',dict(ship=ship))
                vehicle=prev['workspace']['vehicle']
                assert [row['title'] for row in vehicle]==['Docking','Cruise']
                assert vehicle[0]['slots'][0]['label']==vehicle[1]['slots'][11]['label']=='Gear'
            pc('instruments?ship='+ship,'POST',['ping','speed'])
            pc('action-pins','POST',['v_deploy_landing_system'])
            pc('display','POST',dict(quality='high',finalApproach=False,showPortrait=False,portrait=None,
                                    nightMode=True,nightBrightness=55,dayBrightness=90))
            for route in routes:prev[route]=pc(route)
            p.click('#flightSettings')
            p.click('#quickPair')
            p.select_option('#touchTransport','local')
            p.check('#touchRemember')
            p.check('#touchCommands')
            p.click('#touchStart')
            expect(p.locator('#touchQr svg')).to_be_visible()
            info=pc('touch')['session']
            url=prev['url']=info['url']
            assert url.startswith('https://127.0.0.1:')
            with socket.create_connection(('127.0.0.1',urlparse(url).port),timeout=5) as sock:
                with ssl._create_unverified_context().wrap_socket(sock,server_hostname='127.0.0.1') as tls:
                    prev['fingerprint']=hashlib.sha256(tls.getpeercert(True)).hexdigest().upper()
                    assert info['fingerprint']==prev['fingerprint']
            phone=prev['phone']=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,ignore_https_errors=True).new_page()
            phone.on('pageerror',lambda e:errors.append(str(e)))
            phone.goto(url)
            phone.fill('#mfCode',info['code'])
            phone.tap('#mfJoin')
            expect(phone.locator('#mfd')).to_be_visible()
            assert pc('touch')['remembered']
            pc('record/stop','POST')
            pc('exit?confirm=exit','POST')
            app.wait(10)
            p.close()
            phone.goto('about:blank')
        flight,=(work/'Starlemetry-simulator/Flights').glob('flight-*.ndjson')
        if version>=(0,17):assert b'"bookmark":' in flight.read_bytes()
        prev['log']=(flight,digest(flight))
        print('PASS paired simulated phone and saved flight, MFD, instruments, action pins and display on',source)
        return old
    def after(work,exe):
        phone=prev['phone']
        for repeat in range(2):
            with child(exe,'--no-browser','--simulator') as app:
                p,pc=desktop(app,VERSION)
                for route in routes:assert pc(route)==prev[route],route
                if 'plan' in prev:
                    assert pc('plan')==prev['plan']
                    print('PASS saved destinations, favorites and stop order unchanged')
                if 'workspace' in prev:
                    assert pc('workspace/read','POST',dict(ship=ship))==prev['workspace']
                    print('PASS saved multi-page vehicle layout unchanged')
                saved=pc('touch')['session']
                assert saved['url']==prev['url'] and saved['code'] is None and saved['fingerprint']==prev['fingerprint']
                phone.goto(prev['url'])
                expect(phone.locator('#mfd')).to_be_visible()
                expect(phone.locator('#mfBadge')).to_have_text('Locked')
                assert pc('touch')['session']['device']
                assert not pc('settings')['first']
                if not repeat:
                    auth={'X-Starlemetry':phone.evaluate('session.token')}
                    assert phone.request.get(prev['url']+'api/vehicle',headers=auth).status==200
                    assert phone.request.get(prev['url']+'api/settings/export',headers=auth).status==404
                    assert phone.request.post(prev['url']+'api/settings/restore',headers=auth,data={}).status==404
                    original=pc('settings/export')
                    changed=dict(original,screen=dict(original['screen'],quality='eco'))
                    preview=pc('settings/preview','POST',changed)
                    assert preview['changes']==['display']
                    pc('settings/restore?preview='+preview['token'],'POST',changed)
                    prev['display']['quality']='eco'
                    if 'plan' in prev:
                        assert pc('plan')['revision']!=prev['plan']['revision']
                        prev['plan']['revision']=pc('plan')['revision']
                    if 'workspace' in prev:
                        savedPages=pc('workspace/read','POST',dict(ship=ship))
                        assert savedPages['revision']!=prev['workspace']['revision']
                        prev['workspace']['revision']=savedPages['revision']
                    assert pc('settings/export')==changed and pc('touch')['remembered']
                    phone.reload()
                    expect(phone.locator('#mfBadge')).to_have_text('Locked')
                    print('PASS backup restored with a remembered phone, controls locked')
                    p.reload()
                assert digest(prev['log'][0])==prev['log'][1]
                assert pc('updates')['simulator']
                pc('updates/install','POST',status=409)
                pc('updates/check','POST',status=409)
                if not repeat:
                    p.click('#flightSettings')
                    expect(p.locator('#minorAlerts')).to_be_checked()
                    p.uncheck('#minorAlerts')
                    p.locator('#sinkLimit').press('ArrowRight')
                    p.uncheck('#autoCombat')
                    p.select_option('#voiceType','tone')
                    p.check('#calls')
                    p.click('#tabDisplay')
                    p.locator('label:has(input[value=cinematic])').click()
                    p.keyboard.press('Escape')
                    p.locator('.viewFold:visible').first.click()
                    p.wait_for_timeout(400)
                    prev['choices']=pc('flight-settings')
                    assert prev['choices']==dict(sink=4.5,combat=False,sound='tone',calls=True,motion='cinematic',compact=True,hideMinor=True),prev['choices']
                    pc('updates/automatic?enabled=false','POST')
                else:
                    expect(p.locator('#minorAlerts')).not_to_be_checked()
                    expect(p.locator('#sinkLimit')).to_have_value('4.5')
                    expect(p.locator('#calls')).to_be_checked()
                    expect(p.locator('#autoCombat')).not_to_be_checked()
                    expect(p.locator('#voiceType')).to_have_value('tone')
                    expect(p.locator('input[value=cinematic]')).to_be_checked()
                    expect(p.locator('.viewFold').first).to_have_attribute('aria-expanded','false')
                    assert pc('updates')['enabled'] is False
                    assert pc('flight-settings')==prev['choices']
                pc('exit?confirm=exit','POST')
                app.wait(10)
                p.close();phone.goto('about:blank')
        assert not errors,errors
        print('PASS original device rejoined locked without a code, profile and flight retained, startup preference and choices persisted')
    managed=None
    installers={'0.19':'bae4b68d1a77a1ec6214c6d75d2b123c97bc6ce1b1c404edab46105531bcfe1f',
                '1.0':'121656fc50383e0714839573400001511bd7b55a8ae59b476b8f7e6e6fd38295',
                '1.0.1':'87a524273894a775cfae2febfb22699b89bc87354ff7a00e829996001d8e161b',
                '1.0.2':'3d4b1c6e957405d4a51366ac3cb634112536c8ce5d273ee3916aba80e0e17990'}
    if source in installers:
        old_setup=previous.parent/'Starlemetry-Setup-x64.exe'
        assert digest(old_setup)==installers[source]
        def verify_switch(exe,rollback):
            version=source if rollback else VERSION
            with child(exe,'--no-browser','--simulator') as app:
                p,pc=desktop(app,version)
                for route in routes:assert pc(route)==prev[route],route
                assert pc('plan')==prev['plan']
                assert pc('workspace/read','POST',dict(ship=ship))==prev['workspace']
                recording,original=prev['log']
                assert digest(recording)==original
                session=pc('touch')['session']
                assert session['code'] is None and session['fingerprint']==prev['fingerprint']
                phone=prev['phone']
                phone.goto(prev['url'])
                expect(phone.locator('#mfBadge')).to_have_text('Locked')
                assert pc('touch')['session']['device']
                pc('exit?confirm=exit','POST')
                app.wait(10)
                p.close();phone.goto('about:blank')
            print('PASS managed build',version,'launched, paired locked and retained preferences, plan, pages and flight')
        managed=old_setup,verify_switch
    run(before,after,managed=managed)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('previous',type=Path)
    args=parser.parse_args()
    with sync_playwright() as engine:
        browser=engine.chromium.launch(executable_path=CHROME,headless=True)
        try:verify(browser,args.previous)
        finally:browser.close()
