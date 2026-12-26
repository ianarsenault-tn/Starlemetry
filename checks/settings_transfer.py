"""PC setup and settings round trip on temporary Windows simulator profiles."""
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
import json, os, zipfile
from playwright.sync_api import sync_playwright,expect
from integration import CHROME, PROOF, bridge_url, child
from installation import digest
from portable import extracted_build, DEFAULT_ARCHIVE
from upgrade import session

def run(browser,exe,work):
    profile=work/'Starlemetry-simulator'
    profile.mkdir(exist_ok=True)
    errors=[]
    def launch(app):
        base=bridge_url(app)
        p=browser.new_page(viewport={'width':1440,'height':960},accept_downloads=True)
        p.set_default_timeout(7000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(base)
        return p,session(p,base),base
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(exe,'--no-browser','--simulator') as app:
        assert 'ready' in sim.stdout.readline()
        p,pc,base=launch(app)
        q=p.locator
        def capture(panel,name):
            for w,h in [(1440,960),(390,844),(320,640),(740,375)]:
                p.set_viewport_size(dict(width=w,height=h))
                d=q('#'+panel)
                d.evaluate('e=>e.scrollTop=0')
                assert d.evaluate('e=>e.scrollWidth<=e.clientWidth+1 && e.getBoundingClientRect().bottom<=innerHeight+1'),(panel,w)
                p.screenshot(path=PROOF/f'{name}-{w}.png',animations='disabled')
            p.set_viewport_size(dict(width=1440,height=960))
        assert pc('settings')==dict(first=True,undo=False)
        for action in ('settings','settings/export','settings/preview','settings/restore'):
            assert p.request.fetch(base+'api/'+action,method='POST' if action.endswith(('preview','restore')) else 'GET').status==403
        pristine=pc('settings/export')
        assert p.request.post(base+'api/settings/preview',data=pristine,headers={'Origin':'https://example.org',
            'X-Starlemetry':q('meta[name=starlemetry-key]').get_attribute('content')}).status==403
        for w,h in [(1440,960),(1280,720),(768,1024),(390,844),(320,640),(740,375)]:
            p.set_viewport_size(dict(width=w,height=h))
            expect(q('#guideStart')).to_be_visible()
            assert q('#atlas .actions button').evaluate_all('a=>a.every(b=>b.getBoundingClientRect().right<=innerWidth+1)'),w
        p.set_viewport_size(dict(width=1440,height=960))
        expect(q('#fly')).to_be_enabled(timeout=18000)
        p.screenshot(path=PROOF/'atlas-start-1440.jpg',type='jpeg',quality=92,animations='disabled')
        p.click('#guideStart')
        capture('setupGuide','setup-guide')
        p.click('#guidePair')
        expect(q('#touchTransport')).to_be_visible()
        p.keyboard.press('Escape')
        p.click('#guideStart')
        p.click('#guideRestore')
        expect(q('#recovery')).to_be_visible()
        p.keyboard.press('Escape')
        p.click('#guideSkip')
        expect(q('#guideStart')).to_be_hidden()
        p.reload()
        assert not pc('settings')['first']
        p.click('#flightSettings');p.click('#tabDevices');p.click('#openSetup');p.click('#guideConnect')
        expect(q('#connect')).to_be_visible()
        p.click('#submit')
        sim.stdin.write('parked\n');sim.stdin.flush()
        for _ in range(80):
            if p.evaluate("online==='online' && recent?.game===3"):break
            p.wait_for_timeout(100)
        else:raise AssertionError('No simulator signal')
        pc('record/start','POST')
        original=pc('settings/export')
        token=pc('settings/preview','POST',original)['token']
        pc('settings/restore?preview='+token,'POST',original,423)
        pc('record/stop','POST')
        pc('settings/restore?preview='+token,'POST',original,423)
        pc('disconnect','POST')
        for _ in range(80):
            if p.evaluate("online==='off'"):break
            p.wait_for_timeout(100)
        else:raise AssertionError('Simulator did not stop')
        flight=next(profile.rglob('*.ndjson'))
        signature=digest(flight)
        print('PASS first launch, skip, connect, phone setup link, PC authorization and lock during recording and connection')
        ship='Fixture_Light'
        slots=[dict(name='v_deploy_landing_system',label='Gear',holdMs=500,color='mint')]+[None]*11
        pc('mfd','POST',dict(ship=ship,slots=slots))
        snap=pc('workspace/read','POST',dict(ship=ship))
        pages=[dict(title='Docking',slots=slots),dict(title='Cruise',slots=list(reversed(slots)))]
        pc('workspace/save','POST',dict(ship=ship,revision=snap['revision'],pages=pages))
        pc('instruments?ship='+ship,'POST',['speed','ping'])
        pc('instruments','POST',['speed'])
        pc('action-pins','POST',['v_deploy_landing_system'])
        pc('display','POST',dict(quality='high',finalApproach=False,showPortrait=False,portrait=None,
                                    nightMode=True,nightBrightness=55,dayBrightness=90))
        pc('flight-settings','POST',dict(sink=5.5,combat=False,sound='tone',calls=True,motion='cinematic',compact=True,hideMinor=True))
        stops=['m/0','m/0/marker/om1']
        pc('plan/save','POST',dict(pc('plan'),saved=stops,favorites=stops[:1],stops=stops[::-1]))
        saved=pc('settings/export')
        assert set(saved)=={'format','version','screen','flight','instruments','actions','pages','places'}
        assert saved['pages'][ship][0]['slots'][0]['label']=='Gear'
        p.click('#flightSettings');p.click('#tabDevices');p.click('#openRecovery')
        with p.expect_download() as file:
            p.click('#saveBackup')
        assert file.value.suggested_filename.startswith('Starlemetry-settings-')
        backup=work/'Starlemetry-settings.json'
        file.value.save_as(backup)
        assert saved==json.loads(backup.read_bytes())
        assert b'passphrase' not in backup.read_bytes() and b'portrait' not in backup.read_bytes()
        for fields in [dict(version=2),dict(extra='secret'),dict(pages={'../file':pages}),dict(flight=None),
                dict(screen=dict(saved['screen'],portrait='private')),dict(flight=dict(saved['flight'],sound='custom')),
                dict(instruments=dict(saved['instruments'],shared=['a','a'])),dict(actions=['x','x']),
                dict(places=dict(saved['places'],stops=[None])),dict(pages={ship:[None]})]:
            pc('settings/preview','POST',dict(saved,**fields),400)
        pc('settings/preview','POST',dict(saved,screen={}),400)
        pc('settings/restore','POST',pristine,409)
        assert pc('settings/export')==saved
        clone=deepcopy(saved)
        clone['pages'][ship][0]['title']='Takeoff'
        clone['places']['stops'].reverse()
        assert pc('settings/preview','POST',clone)['changes']==['MFD pages','navigation']
        q('#settingsFile').set_input_files(backup)
        expect(q('#applyBackup')).to_be_disabled()
        p.click('#backBackup')
        item=pc('settings/preview','POST',pristine)
        pc('action-pins','POST',[])
        pc('settings/restore?preview='+item['token'],'POST',pristine,409)
        assert not pc('settings')['undo']
        pc('action-pins','POST',saved['actions'])
        pc('settings/restore?preview='+item['token'],'POST',saved,409)
        print('PASS strict schema, wrong version, invalid plans, MFD and instrument entries, stale confirmation and file substitution')
        # Force a Windows sharing violation late in the commit. Every file must
        # retain its original bytes and there should be no new undo snapshot.
        def files():return {f.name:f.read_bytes() for f in profile.glob('*.json')}
        old=files()
        with (profile/'navigation.json').open('rb'):
            pc('settings/restore?preview='+item['token'],'POST',pristine,503)
        assert old==files() and not pc('settings')['undo']
        pc('settings/restore?preview='+item['token'],'POST',pristine)
        assert pc('settings/export')==pristine
        pc('updates/automatic?enabled=false','POST')
        portrait=p.evaluate("document.createElement('canvas').toDataURL('image/jpeg').split(',')[1]")
        pc('display?picture=replace','POST',dict(quality='balanced',showPortrait=True,portrait=portrait,finalApproach=True,
            nightMode=False,nightBrightness=65,dayBrightness=100))
        assert pc('settings/export')==pristine
        device=profile/'touch-device.bin'
        device.write_bytes(b'untouched-synthetic-local-data')
        q('#settingsFile').set_input_files(dict(name='invalid.json',mimeType='application/json',buffer=b'{'))
        expect(q('#backupResult')).to_contain_text('invalid')
        q('#settingsFile').set_input_files(backup)
        expect(q('#reviewBackup')).to_be_visible()
        expect(q('#backupRows tr')).to_have_count(10)
        capture('recovery','settings-backup')
        p.click('#backBackup')
        assert pc('settings/export')==pristine
        q('#settingsFile').set_input_files(backup)
        with p.expect_navigation():
            p.click('#applyBackup')
        assert pc('settings/export')==saved and pc('display')['portrait']==portrait and pc('display')['showPortrait']
        assert pc('updates')['enabled'] is False
        assert digest(flight)==signature and device.read_bytes()==b'untouched-synthetic-local-data'
        p.click('#flightSettings');p.click('#tabDevices');p.click('#openRecovery')
        p.click('#restoreUndo')
        expect(q('#backupSource')).to_have_text('Before your last restore')
        with p.expect_navigation():
            p.click('#applyBackup')
        assert pc('settings/export')==pristine and pc('display')['portrait']==portrait
        assert not errors,errors
        print('PASS full rollback after a locked file, download, preview, cancel, restore, undo, local-only exclusions and four viewport sizes')
        # Simulate interruption after settings replacement but before the
        # pending snapshot was renamed to the undo slot.
        (profile/'restore-pending.json').write_bytes(backup.read_bytes())
        device.unlink()
        p.close()
    with child(exe,'--no-browser','--simulator') as app:
        p,pc,base=launch(app)
        assert not (profile/'restore-pending.json').exists()
        assert pc('settings/export')==saved and digest(flight)==signature
        assert pc('display')['portrait']==portrait and not pc('updates')['enabled']
        expect(p.locator('#sinkLimit')).to_have_value('5.5')
        expect(p.locator('#minorAlerts')).not_to_be_checked()
        p.close()
        assert not errors,errors
        print('PASS recovery after interrupted restore on launcher restart, flight and portrait preserved')

if __name__=='__main__':
    with extracted_build() as tmp,patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/bundle'):
        work=Path(tmp)
        exe=os.environ.get('STARLEMETRY_EXE')
        if not exe:
            assert digest(DEFAULT_ARCHIVE)==DEFAULT_ARCHIVE.with_suffix('.zip.sha256').read_text().split()[0]
            with zipfile.ZipFile(DEFAULT_ARCHIVE) as archive:archive.extractall(tmp)
            exe=work/'Starlemetry/Starlemetry.exe'
        with sync_playwright() as engine:
            browser=engine.chromium.launch(executable_path=CHROME,headless=True)
            try:run(browser,exe,work)
            finally:browser.close()
