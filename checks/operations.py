"""Check local-only portrait handling, display settings and the operations deck."""
import base64, json, os, tempfile
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from integration import load_samples, ROOT, CHROME, PROOF, child, bridge_url, check_denied

def run(browser, directory):
    page=browser.new_page(viewport=dict(width=1440,height=810))
    page.set_default_timeout(6000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def snap(name):
        page.wait_for_timeout(520)
        page.screenshot(path=PROOF/('ops-'+name+'.jpg'),quality=91,type='jpeg')
    def loc(name): return page.locator('#'+name)
    def settings():
        loc('flightSettings').click()
        loc('tabPersonalization').click()
    def save(action):
        with page.expect_response(lambda r:'/api/display' in r.url and r.request.method=='POST') as event:
            action()
        assert event.value.status==200,event.value.status
        expect(loc('choosePortrait')).to_be_enabled()
    def deck(ship,t,phase):
        page.evaluate("""([id,t])=>{
          pause(true);director.reset();
          selected=catalog.find(e=>e.name==='Wala');
          demoShip=shipIndex.resolve({shipClass:id});
          for(let i=0;i<t*10;i++)director.step(rehearsalSample(i/10),i*100);
          dataFrame(rehearsalSample(t),t*1000);
        }""",[ship,t])
        expect(page.locator('body')).to_have_attribute('data-phase',phase)
        if phase in ('drive','gravlev','mining','salvage','combat','parked'):
            expect(loc('shipPlan')).to_have_attribute('data-ship',ship)
        for id in ['portraitCockpit','signal','exitLauncher','flightSettings']:
            if loc(id).is_visible():
                box=loc(id).bounding_box()
                assert box['x']>=-1 and box['x']+box['width']<=page.viewport_size['width']+1,(id,box)
    prefs=Path(directory)/'Starlemetry-simulator'/'display.json'
    with child('Starlemetry.exe','--simulator','--no-browser') as proc:
        url=bridge_url(proc)
        check_denied(url,'api/display',{})
        page.goto(url,wait_until='domcontentloaded')
        settings()
        expect(loc('choosePortrait')).to_be_enabled()
        expect(loc('showPortrait')).to_be_disabled()
        invalid=page.evaluate("""async()=> (await fetch('/api/display?picture=replace',{method:'POST',
          headers:{'X-Starlemetry':key,'Content-Type':'application/json'},
          body:JSON.stringify({quality:'high',showPortrait:true,portrait:'dGVzdA=='})})).status""")
        assert invalid==400 and not prefs.exists()
        png=page.evaluate("""()=>{
          const c=document.createElement('canvas'),g=c.getContext('2d');
          c.width=900;c.height=600;
          const grad=g.createLinearGradient(0,0,900,600);
          grad.addColorStop(0,'#02071b');grad.addColorStop(1,'#0a8091');
          g.fillStyle=grad;g.fillRect(0,0,900,600);
          g.fillStyle='#9ffaff';g.beginPath();g.arc(450,225,112,0,7);g.fill();
          g.beginPath();g.arc(450,574,190,0,7);g.fill();
          return c.toDataURL().split(',')[1];
        }""")
        loc('portraitFile').set_input_files(dict(name='test.png',mimeType='image/png',buffer=base64.b64decode(png)))
        expect(loc('portraitCrop')).to_be_visible()
        loc('cancelPortrait').click()
        assert not prefs.exists()
        page.evaluate("""async b=>{
          const box=new DataTransfer();
          const bytes=Uint8Array.from(atob(b),c=>c.charCodeAt(0));
          box.items.add(new File([bytes],'fixture.png',{type:'image/png'}));
          $('preferences').dispatchEvent(new ClipboardEvent('paste',{clipboardData:box}));
        }""",png)
        expect(loc('portraitCrop')).to_be_visible()
        before=loc('portraitCrop').evaluate('c=>c.toDataURL()')
        loc('portraitZoom').press('ArrowRight')
        loc('portraitCrop').press('ArrowLeft')
        assert loc('portraitCrop').evaluate('c=>c.toDataURL()')!=before
        snap('crop')
        save(loc('savePortrait').click)
        expect(loc('showPortrait')).to_be_checked()
        saved=json.loads(prefs.read_bytes())
        assert saved['Portrait']!=png and saved['ShowPortrait']
        assert base64.b64decode(saved['Portrait']).startswith(b'\xff\xd8')
        assert loc('portraitPreview').evaluate('async i=>{await i.decode();return i.naturalWidth}')==320
        loc('tabDisplay').click()
        save(loc('nightMode').click)
        expect(loc('brightnessValue')).to_have_text('65%')
        save(lambda:loc('brightness').press('ArrowRight'))
        save(lambda:loc('quality').select_option('eco'))
        loc('tabFlight').click()
        save(loc('autoFinal').click)
        loc('tabPersonalization').click()
        save(loc('showPortrait').click)
        expect(loc('portraitPreview')).to_be_hidden()
        assert not json.loads(prefs.read_bytes())['ShowPortrait']
        # Leave the old origin before stopping its stream and launcher.
        page.goto('about:blank')
    with child('Starlemetry.exe','--simulator','--no-browser') as proc:
        page.goto(bridge_url(proc),wait_until='domcontentloaded')
        load_samples(page)
        settings()
        expect(loc('quality')).to_have_value('eco')
        expect(loc('autoFinal')).not_to_be_checked()
        expect(loc('showPortrait')).not_to_be_checked()
        save(loc('showPortrait').click)
        loc('tabDisplay').click()
        expect(loc('nightMode')).to_be_checked()
        expect(loc('brightnessValue')).to_have_text('70%')
        save(loc('nightMode').click)
        expect(loc('brightnessValue')).to_have_text('100%')
        save(lambda:loc('quality').select_option('balanced'))
        loc('tabFlight').click()
        save(loc('autoFinal').click)
        page.keyboard.press('Escape')
        deck('GRIN_ROC',0,'surface')
        expect(loc('portraitSurface')).to_be_visible()
        expect(loc('portraitCockpit')).to_be_hidden()
        snap('foot')
        deck('GRIN_ROC',18,'mining')
        expect(loc('portraitSurface')).to_be_hidden()
        expect(loc('portraitCockpit')).to_be_visible()
        expect(loc('workValue')).to_contain_text('06')
        expect(loc('key1')).to_have_text('Mode time')
        expect(loc('key2')).to_have_text('Speed km/h')
        snap('mining')
        page.keyboard.press('i')
        expect(loc('reading-road')).to_be_visible()
        loc('layoutAction').click()
        loc('reading-road').click()
        expect(loc('layoutStatus')).to_have_text('Layout saved on this PC')
        page.keyboard.press('Escape')
        expect(loc('key1')).to_have_text('Speed km/h')
        deck('XIAN_Nox',10,'gravlev')
        snap('gravlev')
        deck('DRAK_Vulture',13,'salvage')
        snap('salvage')
        deck('MISC_Prospector',13,'mining')
        deck('DRAK_Cutlass_Black',18,'combat')
        expect(loc('deltaShield')).to_contain_text('pts')
        snap('combat')
        loc('combatDetail').click()
        expect(loc('shieldFocus')).to_be_hidden()
        loc('combatDetail').click()
        expect(loc('shieldFocus')).to_be_visible()
        for width,height in [(1024,640),(390,844),(360,740)]:
            page.set_viewport_size(dict(width=width,height=height))
            deck('DRAK_Cutlass_Black',18,'combat')
            snap('combat-'+str(width))
            deck('GRIN_ROC',18,'mining')
            snap('mining-'+str(width))
        page.set_viewport_size(dict(width=1440,height=810))
        settings()
        save(loc('removePortrait').click)
        expect(loc('showPortrait')).to_be_disabled()
        expect(loc('portraitCockpit')).to_be_hidden()
        page.keyboard.press('Escape')
        deck('GRIN_ROC',0,'surface')
        expect(loc('portraitSurface')).to_be_hidden()
        assert json.loads(prefs.read_bytes())['Portrait'] is None
        assert not errors,errors
    page.close()
    print('PASS isolated portrait upload and paste, crop, cancel, opt-out, restart, removal and operations screens')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,
             args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        with patch.dict(os.environ,TEMP=directory,TMP=directory):run(browser,directory)
        browser.close()
