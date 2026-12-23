"""Exercise a separate launcher. No game credentials or personal recordings are used."""
import json, os, tempfile
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from integration import ROOT, PROOF, CHROME, child, bridge_url

def header(page):
    for width in [2560,2201,1920,1851,1801,1651,1491,1380,1281,1180,1131,1101,1021,981,921,900,821,820,761,661,650,550,455,390,360,320]:
        page.set_viewport_size(dict(width=width,height=776))
        layout=page.locator('.top').evaluate("""el=>{
            const controls=[...el.querySelectorAll('.brand,button')].map(x=>x.getBoundingClientRect())
                .filter(r=>r.width>0&&r.height>0);
              // The compact view bar uses its own row. Check every pair of controls.
              return controls.every((r,i)=>r.left>=0&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight&&
                  controls.slice(0,i).every(a=>Math.min(a.right,r.right)-Math.max(a.left,r.left)<=1||
                      Math.min(a.bottom,r.bottom)-Math.max(a.top,r.top)<=1));
        }""")
        assert layout,width
    page.set_viewport_size(dict(width=1380,height=776))

def walkthrough(browser):
    page=browser.new_page(viewport=dict(width=1380,height=776))
    page.goto((ROOT/'Starlemetry.html').as_uri())
    expect(page.locator('#exitLauncher')).to_be_hidden()
    with child('Starlemetry.exe','--no-browser') as proc:
        url=bridge_url(proc)
        page.goto(url)
        expect(page.locator('#space')).to_have_attribute('data-loaded','Models/microTech.glb')
        assert page.request.post(url+'api/exit?confirm=exit').status==403
        assert page.evaluate("""async()=> {
            const headers={'X-Starlemetry':key};
            const get=await fetch('/api/exit?confirm=exit',{headers});
            const post=await fetch('/api/exit',{method:'POST',headers});
            return [get.status,post.status];
        }""")==[405,400]
        header(page)
        page.wait_for_timeout(700)
        page.screenshot(path=PROOF/'first-launch.jpg',type='jpeg',quality=92)
        page.locator('#signal').click()
        expect(page.locator('#phrase')).to_have_value('')
        page.set_viewport_size(dict(width=1040,height=690))
        page.mouse.move(10,10)
        page.screenshot(path=PROOF/'connect-locally.jpg',type='jpeg',quality=95)
        page.keyboard.press('Escape')
        expect(page.locator('#rehearse,#advance,#stop,#tryShip,#compare')).to_have_count(0)
        page.locator('#fly').click()
        expect(page.locator('#exit')).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.locator('#exit')).to_be_hidden()
        expect(page.locator('body')).to_have_attribute('data-mode','atlas')
        page.get_by_role('button',name='Exit Starlemetry',exact=True).click()
        expect(page.locator('#cancelExit')).to_be_focused()
        expect(page.locator('#confirmExit')).to_be_enabled()
        page.keyboard.press('Escape')
        expect(page.locator('#exitDialog')).to_be_hidden()
        assert proc.poll() is None
        page.close()
        # Closing the browser alone leaves the normal Windows launcher running.
        page=browser.new_page()
        page.goto(url)
        page.locator('#exitLauncher').click()
        expect(page.locator('#confirmExit')).to_be_enabled()
        page.locator('#confirmExit').click()
        assert proc.wait(timeout=6)==0
        if not page.is_closed():page.close()
    print('PASS first launch, offline visibility, protected exit, cancel, tab recovery and full process exit')

def storage_error(browser,tmp):
    # The fixture cannot create a Flights folder when a file occupies its path.
    blocked=Path(tmp)/'Starlemetry-simulator'/'Flights'
    blocked.parent.mkdir(parents=True)
    blocked.touch(exist_ok=False)
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as server,child('Starlemetry.exe','--simulator','--no-browser') as proc:
        assert 'ready' in server.stdout.readline()
        server.stdin.write('cruise\n')
        server.stdin.flush()
        p=browser.new_page()
        p.goto(bridge_url(proc))
        p.locator('#signal').click()
        p.locator('#submit').click()
        expect(p.locator('body')).to_have_attribute('data-mode','flight')
        p.locator('#exitLauncher').click()
        expect(p.locator('#confirmExit')).to_be_enabled()
        assert p.evaluate("async()=> (await fetch('/api/record/start',{method:'POST',headers:{'X-Starlemetry':key}})).status")==507
        p.locator('#confirmExit').click()
        expect(p.locator('#confirmExit')).to_have_text('Exit anyway')
        expect(p.locator('#exitNotice')).to_contain_text('could not be saved')
        p.locator('#cancelExit').click()
        assert proc.poll() is None
        p.locator('#exitLauncher').click()
        expect(p.locator('#confirmExit')).to_have_text('Exit anyway')
        p.locator('#confirmExit').click()
        assert proc.wait(timeout=6)==0
        if not p.is_closed():p.close()
    print('PASS failed save leaves launcher running until explicit acknowledgement')

def recording(browser,tmp):
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as server,child('Starlemetry.exe','--simulator','--no-browser') as proc:
        assert 'ready' in server.stdout.readline()
        server.stdin.write('cruise\n')
        server.stdin.flush()
        url=bridge_url(proc)
        p=browser.new_page()
        p.goto(url)
        p.locator('#signal').click()
        p.locator('#submit').click()
        expect(p.locator('body')).to_have_attribute('data-mode','flight')
        other=browser.new_page()
        other.goto(url)
        expect(other.locator('body')).to_have_attribute('data-mode','flight')
        other.locator('#exitLauncher').click()
        expect(other.locator('#confirmExit')).to_be_enabled()
        p.locator('#diagnose').click()
        p.locator('#recordButton').click()
        expect(p.locator('#recAction')).to_have_text('Stop & save')
        p.keyboard.press('Escape')
        # Even an already-open exit prompt must ask before saving a new recording.
        other.locator('#confirmExit').click()
        expect(other.locator('#confirmExit')).to_have_text('Save & exit')
        other.locator('#cancelExit').click()
        assert proc.poll() is None
        header(p)
        p.locator('#exitLauncher').click()
        expect(p.locator('#confirmExit')).to_have_text('Save & exit')
        p.set_viewport_size(dict(width=960,height=580))
        p.mouse.move(10,10)
        p.screenshot(path=PROOF/'save-and-exit.jpg',type='jpeg',quality=95)
        p.set_viewport_size(dict(width=320,height=568))
        assert p.locator('#exitDialog').evaluate('d=>d.scrollWidth<=d.clientWidth+1')
        p.locator('#confirmExit').click()
        assert proc.wait(timeout=6)==0
        assert server.poll() is None
        expect(other.get_by_role('heading',name='Launcher closed')).to_be_visible()
        if not p.is_closed():
            expect(p.get_by_role('heading',name='Launcher closed')).to_be_visible()
            p.close()
        other.close()
        flight,=(Path(tmp)/'Starlemetry-simulator'/'Flights').glob('flight-*.ndjson')
        rows=[json.loads(line) for line in flight.read_text('utf8').splitlines()]
        assert rows[-1]['finish']=='exit' and rows[-1]['frames']==len(rows)-2>0
    print('PASS second tab, recording race, save confirmation, finished file, closed dashboards and independent game service')

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=ROOT/'.build') as tmp, sync_playwright() as pw:
        os.environ['TMP']=os.environ['TEMP']=tmp
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:
            walkthrough(browser)
            recording(browser,tmp)
            with tempfile.TemporaryDirectory(dir=ROOT/'.build') as testdir:
                os.environ['TMP']=os.environ['TEMP']=testdir
                storage_error(browser,testdir)
        finally:browser.close()
