"""Exercise paired display resume, keyboard navigation and small screens on loopback."""
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse
import hashlib, os, socket, ssl, zipfile
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, PROOF, bridge_url, child
from installation import digest
from portable import extracted_build, DEFAULT_ARCHIVE
from upgrade import session

def inspect_screen(page,selector):
    result=page.locator(selector).evaluate("""root=>{
        const missing=[...root.querySelectorAll('button, select, input, textarea')].filter(e=>
          e.getClientRects().length && !e.closest('[inert]') && !e.innerText.trim() && !e.title &&
          !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !e.labels?.length);
        return [root.scrollWidth-root.clientWidth,missing.map(e=>e.id||e.outerHTML.slice(0,80))];
    }""")
    assert result[0]<=1 and not result[1],(selector,page.viewport_size,result)

def run(browser,phone_browser,engine,exe):
    errors=[]
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(exe,'--no-browser','--simulator') as app:
        assert 'ready' in sim.stdout.readline()
        base=bridge_url(app)
        p=browser.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
        p.set_default_timeout(8000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(base)
        pc=session(p,base)
        p.click('#signal')
        p.get_by_role('button',name='Start simulator').click()
        sim.stdin.write('parked\n');sim.stdin.flush()
        for _ in range(80):
            if p.evaluate("online==='online' && recent?.game===3"):break
            p.wait_for_timeout(100)
        else:raise AssertionError('No parked frame')
        p.keyboard.press('v')
        expect(p.locator('#mfShip')).to_contain_text('Light freighter')
        # The vehicle name can arrive before its editable layout.
        expect(p.locator('#mfEdit')).to_be_enabled()
        p.focus('#mfEdit')
        p.keyboard.press('Enter')
        expect(p.locator('#mfScope')).to_be_focused()
        p.keyboard.press('Escape')
        expect(p.locator('#mfd')).to_be_focused()
        p.keyboard.press('Escape')
        p.click('#flightSettings')
        p.click('#quickPair')
        p.select_option('#touchTransport','local')
        p.uncheck('#touchRemember')
        p.click('#touchStart')
        expect(p.locator('#touchQr svg')).to_be_visible()
        info=pc('touch')['session']
        url=info['url']
        assert url.startswith('https://127.0.0.1:')
        with socket.create_connection(('127.0.0.1',urlparse(url).port),timeout=5) as sock:
            with ssl._create_unverified_context().wrap_socket(sock,server_hostname='127.0.0.1') as tls:
                assert hashlib.sha256(tls.getpeercert(True)).hexdigest().upper()==info['fingerprint']
        phone=phone_browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,
                                     ignore_https_errors=True,reduced_motion='reduce')
        phone.set_default_timeout(8000)
        phone.on('pageerror',lambda e:errors.append(str(e)))
        requests=[]
        phone.on('request',lambda req:requests.append(req.url))
        phone.goto(url)
        q=phone.locator
        phone.fill('#mfCode',info['code'])
        phone.press('#mfCode','Enter')
        expect(q('#mfShip')).to_contain_text('Light freighter')
        expect(q('#mfBadge')).to_have_text('View only')
        p.check('#touchAllow')
        expect(q('#mfBadge')).to_have_text('Locked')
        phone.tap('#mfLink')
        expect(q('#mfBadge')).to_have_text('Simulator')
        phone.evaluate("""()=>{
          Object.defineProperty(document,'hidden',{configurable:true,value:true});
          document.dispatchEvent(new Event('visibilitychange'));
        }""")
        expect(q('#mfBadge')).to_have_text('Locked')
        phone.wait_for_timeout(350)
        with phone.expect_response(url+'api/vehicle',timeout=1200):
            phone.evaluate("""()=>{
              delete document.hidden;
              document.dispatchEvent(new Event('visibilitychange'));
            }""")
        expect(q('#mfLink')).to_be_enabled()
        expect(q('#mfBadge')).to_have_text('Locked')
        assert sum(r.endswith('/actions/trigger') for r in requests)==0
        print('PASS',engine,'foreground telemetry, locked controls and no game command')
        for width,height in [(320,640),(390,844),(844,390),(768,1024)]:
            phone.set_viewport_size(dict(width=width,height=height))
            for mode in ('vehicle','combat','flight'):
                button=q('#mfd [data-screen='+mode+']')
                if button.get_attribute('aria-current')!='page':button.tap()
                phone.wait_for_timeout(130)
                inspect_screen(phone,'#mfd')
                if mode=='flight':
                    phone.tap('#mfMode')
                    inspect_screen(phone,'#mfOptions')
                    phone.keyboard.press('Escape')
                    expect(q('#mfOptions')).to_be_hidden()
                if width in (390,844):
                    phone.screenshot(path=PROOF/f'access-{engine}-{mode}-{width}.png',animations='disabled')
        phone.tap('#mfd [data-screen=vehicle]')
        phone.tap('#mfEdit')
        expect(q('#mfScope')).to_be_focused()
        inspect_screen(phone,'#mfd')
        phone.tap('#mfSave')
        expect(q('#mfEditor')).to_be_hidden()
        expect(q('#mfd')).to_be_focused()
        assert not errors,errors
        assert all(r.startswith((url,'data:','blob:')) for r in requests)
        print('PASS',engine,'keyboard editor, touch views at four sizes and local-only requests')
        phone.close()
        p.close()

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
            webkit=engine.webkit.launch(headless=True)
            try:
                run(browser,browser,'Chrome',exe)
                run(browser,webkit,'WebKit',exe)
            finally:
                webkit.close()
                browser.close()
