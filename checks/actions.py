"""Exercise simulated SDK controls and sharing without contacting the game or a share target."""
import os, tempfile
from pathlib import Path
from queue import Queue
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, PROOF, child, bridge_url
from exit_launcher import header

launcher=os.environ.get('STARLEMETRY_EXE','Starlemetry.exe')
site='https://ianarsenault-tn.github.io/Starlemetry/'

def run(browser):
    errors,requests=[],[]
    page=browser.new_page(viewport=dict(width=1440,height=900))
    page.set_default_timeout(5500)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r: requests.append(r.url.split('/')[-1]) if '/api/actions/' in r.url else None)
    page.add_init_script("""
      Object.defineProperties(navigator,{
        canShare:{value:()=>true},share:{value:async data=>window.outgoing=data},
        clipboard:{configurable:true,value:{writeText:async text=>window.copied=text}}
      });
    """)
    def node(id):return page.locator('#'+id)
    def click(id):node(id).click()
    def tile(name):return page.locator('[data-action="'+name+'"]')
    def note(value):expect(node('actionResponse')).to_contain_text(value)
    def mode(value):expect(node('actionMode')).to_have_text(value)
    def shot(name):page.screenshot(path=PROOF/(name+'.jpg'),type='jpeg',quality=91)
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim, child(launcher,'--no-browser','--simulator') as bridge:
        assert 'ready' in sim.stdout.readline()
        sent=Queue()
        Thread(target=lambda:[sent.put(line.strip()) for line in sim.stdout],daemon=True).start()
        def phase(value,ms=220):
            sim.stdin.write(value+'\n');sim.stdin.flush()
            page.wait_for_timeout(ms)
        def rpc(method,data=None):
            return page.evaluate("""async ([path,data])=>{
              const r=await fetch('/api/actions/'+path,{method:'POST',headers:{'X-Starlemetry':key,
                'Content-Type':'application/json'},body:JSON.stringify(data||{})});
              return r.status===204?{}:await r.json();
            }""",[method,data])
        url=bridge_url(bridge)
        for endpoint in ['actions/trigger','actions/catalog','actions/list','actions/lock','action-pins']:
            assert page.request.post(url+'api/'+endpoint,data={}).status==403
        page.goto(url)
        assert page.evaluate('fixture')
        header(page)
        click('flightSettings')
        click('shareStarlemetry')
        expect(node('shareUrl')).to_have_value(site)
        expect(node('visitStarlemetry')).to_have_attribute('href',site)
        click('copyStarlemetry')
        assert page.evaluate('copied')==site
        click('sendStarlemetry')
        assert page.evaluate('outgoing')=={'url':site,'title':'Starlemetry'}
        page.evaluate("Object.defineProperty(navigator,'clipboard',{value:undefined})")
        click('copyStarlemetry')
        expect(node('shareResult')).to_contain_text('Ctrl+C')
        assert node('shareUrl').evaluate('e=>e.selectionEnd-e.selectionStart')==len(site)
        page.keyboard.press('Escape')
        page.keyboard.press('a')
        mode('Locked')
        expect(node('actionLink')).to_have_text('Connect locally')
        expect(node('actionSetup')).to_contain_text('Game Telemetry Actions')
        expect(node('actionControls')).to_be_hidden()
        shot('actions-setup')
        expect(node('actionPractice')).to_have_count(0)
        expect(node('rehearse')).to_have_count(0)
        assert not requests and sent.empty()
        print('PASS share payload, copy fallback, offline lock',flush=True)
        click('actionLink');page.get_by_role('button',name='Start simulator').click()
        phase('parked')
        page.wait_for_function("online==='online' && recent?.game===3")
        mode('Locked')
        expect(node('actionTotal')).to_have_text('12')
        expect(node('actionPress')).to_be_disabled()
        expect(node('actionLink')).to_have_text('Link simulator')
        tile('v_lights').click()
        expect(node('actionReading')).to_contain_text('Off')
        expect(node('actionPress')).to_be_disabled()
        page.wait_for_timeout(380)
        shot('actions-locked')
        for width,height in [(1440,900),(1280,720),(1000,670),(820,700),(844,390),(390,844),(320,620)]:
            page.set_viewport_size(dict(width=width,height=height))
            assert page.evaluate("""['actionDeck','actionGrid','actionInspector'].every(k=>{
              const e=document.getElementById(k);return e.scrollWidth<=e.clientWidth+1;
            })"""),width
        page.set_viewport_size(dict(width=1440,height=900))
        assert requests==['catalog'] and sent.empty(), requests
        tile('v_invoke_ping').click()
        node('actionHold').press('ArrowRight')
        expect(node('actionDuration')).to_have_text('Hold · 0.1 s')
        expect(node('actionPress')).to_be_disabled()
        node('actionCategory').select_option('Flight')
        tile('v_toggle_landing_system').click()
        page.mouse.move(10,10)
        page.wait_for_timeout(400)
        page.screenshot(path=PROOF/'preview-action-deck.jpg',quality=94,type='jpeg')
        assert sent.empty() and requests==['catalog']
        phase('denied',800)
        page.keyboard.press('Escape')
        click('openActions')
        expect(node('actionNotice')).to_contain_text('Game Telemetry Actions')
        mode('Locked')
        phase('empty',900);click('actionLink')
        expect(node('actionNotice')).to_contain_text('No actions')
        phase('parked',900)
        click('actionLink');expect(node('actionTotal')).to_have_text('12')
        click('actionLink');mode('Simulator')
        expect(node('actionPress')).to_be_disabled()
        expect(node('actionTotal')).to_have_text('12')
        assert not tile('v_flightready').count()
        assert tile('newAction<test>').inner_text().lower().startswith('new action<test>')
        node('actionCategory').select_option('Flight')
        assert page.locator('.adTile').count()==5
        click('actionAll');node('actionSearch').fill('ping')
        assert page.locator('.adTile').count()==1
        tile('v_invoke_ping').click()
        node('actionHold').press('End')
        expect(node('actionDuration')).to_have_text('Hold · 10.0 s')
        node('actionHold').press('Home')
        for _ in range(6):node('actionHold').press('ArrowRight')
        click('actionStar');click('actionPinned')
        expect(node('actionCount')).to_have_text('1')
        click('actionAll')
        page.wait_for_timeout(480)
        shot('actions-simulator')
        assert sent.empty() and 'trigger' not in requests
        click('actionPress');note('Accepted')
        assert sent.get(timeout=2)=='action v_invoke_ping 600'
        expect(node('actionPress')).to_be_enabled()
        tile('v_lights').click()
        expect(node('actionHold')).to_be_hidden()
        expect(node('actionReading')).to_contain_text('Off')
        node('actionPress').dblclick()
        note('Accepted')
        assert sent.get(timeout=2)=='action v_lights tap'
        expect(node('actionReading')).to_contain_text('Off')
        expect(node('actionPress')).to_be_enabled()
        tile('v_eject').click();click('actionPress')
        expect(node('actionGuard')).to_be_visible()
        page.keyboard.press('Escape')
        expect(node('actionGuard')).to_be_hidden()
        assert sent.empty()
        click('actionPress');click('actionConfirm');note('Accepted')
        assert sent.get(timeout=2)=='action v_eject tap'
        expect(node('actionPress')).to_be_enabled()
        tile('v_deploy_landing_system').click()
        expect(node('actionReading')).to_contain_text('Down')
        phase('gear')
        expect(node('actionReading')).not_to_contain_text('Down')
        print('PASS discovery, search, pins, tap, hold, reported state, confirmation and double click',flush=True)
        for name,message in [('inactive','Unavailable in this seat'),('limited','Rate limited'),
                             ('filtered','Blocked'),('unknown','Unknown'),('hold','does not allow'),('failed','could not perform')]:
            phase(name)
            click('actionPress');note(message)
            assert sent.get(timeout=2)=='action v_deploy_landing_system tap'
            expect(node('actionPress')).to_be_enabled()
        phase('denied');click('actionPress');mode('Locked')
        expect(node('actionNotice')).to_contain_text('Game Telemetry Actions')
        expect(node('actionControls')).to_be_hidden()
        phase('parked',850)
        click('actionLink');expect(node('actionTotal')).to_have_text('12')
        click('actionLink');mode('Simulator')
        phase('overlay');mode('Locked')
        expect(node('actionStage')).to_contain_text('Close the game menu')
        phase('parked');expect(node('actionTotal')).to_have_text('12')
        click('actionLink');mode('Simulator')
        phase('foot');mode('Locked')
        expect(node('actionTotal')).to_have_text('12')
        click('actionLink');mode('Simulator')
        phase('parked');mode('Locked')
        expect(node('actionTotal')).to_have_text('12')
        click('actionLink');mode('Simulator')
        phase('frozen');mode('Locked')
        expect(node('actionControls')).to_be_hidden()
        phase('slow');expect(node('actionTotal')).to_have_text('12')
        click('actionLink');page.keyboard.press('Escape')
        page.wait_for_timeout(1100)
        phase('parked')
        click('openActions');mode('Locked')
        expect(node('actionTotal')).to_have_text('12')
        click('actionLink');mode('Simulator')
        tile('v_lights').click()
        click('actionLink');mode('Locked')
        expect(node('actionPress')).to_be_disabled()
        page.wait_for_timeout(820)
        click('actionLink');mode('Simulator')
        click('actionLink');mode('Locked')
        expect(node('actionPress')).to_be_disabled()
        assert sent.empty()
        page.wait_for_timeout(820)
        page.reload();page.wait_for_function("online==='online'")
        click('openActions');mode('Locked')
        expect(node('actionTotal')).to_have_text('12')
        expect(node('actionCount')).to_have_text('1')
        click('actionStar');expect(node('actionCount')).to_have_text('0')
        print('PASS SDK errors, lock on permission loss, menu, seat, stale signal and close during discovery',flush=True)
        page.keyboard.press('Escape')
        phase('parked',900)
        result=rpc('list')
        assert result['status']=='ready'
        token=result['ticket']
        preview=rpc('catalog')
        assert 'ticket' not in preview and preview['actions']==result['actions']
        assert rpc('trigger',dict(ticket='',name='v_lights'))['status']=='locked'
        def trigger(name,ms=0,**kwargs):
            return rpc('trigger',dict(ticket=token,name=name,holdMs=ms,**kwargs))['status']
        assert trigger('fake')=='unknown'
        assert trigger('v_invoke_ping',10001)=='hold'
        assert trigger('v_invoke_ping',-1)=='hold'
        assert trigger('v_lights',100)=='hold'
        assert trigger('v_eject')=='confirm'
        assert trigger('v_power_set_off')=='confirm'
        assert sent.empty()
        assert trigger('v_invoke_ping',10000)=='accepted'
        assert sent.get(timeout=2)=='action v_invoke_ping 10000'
        page.wait_for_timeout(350)
        assert trigger('v_invoke_ping')=='limited'
        rpc('lock',dict(ticket=token))
        assert trigger('v_lights')=='locked'
        phase('foot')
        token=rpc('list')['ticket']
        phase('parked')
        assert trigger('v_lights')=='locked'
        assert not errors and sent.empty(),errors
        print('PASS server allowlist, hold bounds, rate limits, guarded actions and ticket invalidation')
    page.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.build') as folder, sync_playwright() as pw:
        os.environ['TEMP']=os.environ['TMP']=folder
        browser=pw.chromium.launch(executable_path=CHROME,headless=True)
        run(browser)
        browser.close()
