"""Two displays and one advisory flight plan, using only an isolated simulator."""
from pathlib import Path
from queue import Queue
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlparse
import base64, hashlib, json, os, socket, ssl, zipfile
from playwright.sync_api import sync_playwright,expect
from integration import CHROME, PROOF, bridge_url, child
from installation import digest
from portable import extracted_build, DEFAULT_ARCHIVE
from upgrade import session

def run(browser,exe,work):
    profile=work/'Starlemetry-simulator'
    profile.mkdir(exist_ok=True)
    events=Queue()
    errors=[]
    with child('checks/bin/Release/net10.0/win-x64/Simulator.exe') as sim,child(exe,'--no-browser','--simulator') as app:
        assert 'ready' in sim.stdout.readline()
        Thread(target=lambda:[events.put(row.strip()) for row in sim.stdout],daemon=True).start()
        def phase(name):
            sim.stdin.write(name+'\n');sim.stdin.flush()
        p=browser.new_page(viewport={'width':1440,'height':900})
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.set_default_timeout(7200)
        base=bridge_url(app)
        p.goto(base)
        pc=session(p,base)
        path=profile/'navigation.json'
        empty=pc('plan')
        assert empty==dict(version=1,revision='empty',stops=[],saved=[],favorites=[])
        assert p.request.get(base+'api/plan').status==403
        assert p.request.post(base+'api/plan/save',data=empty).status==403
        ids=json.loads(Path('.build/touch-index.json').read_bytes())['destinations']
        assert len(ids)==len(set(ids))>950
        for invalid in [dict(extra='x'),dict(stops=['../path']),dict(version=2),dict(stops=None),
                        dict(stops=[ids[0],ids[0]]),dict(stops=[ids[0],None]),dict(saved=ids[:65]),
                        dict(stops=ids[:13]),dict(favorites=ids[:1]),dict(saved=ids[:1],favorites=[ids[0]]*2)]:
            pc('plan/save','POST',dict(empty,**invalid),400)
        assert not path.exists()
        pc('plan/save','POST',dict(empty,extra='x'*17000),413)
        longest=sorted(ids,key=len,reverse=True)[:64]
        full=pc('plan/save','POST',dict(empty,saved=longest,favorites=longest,stops=longest[:12]))
        assert pc('plan')==full
        pc('plan/save','POST',dict(empty,revision=full['revision']))
        print('PASS directory IDs, authentication, shape, version, duplicates, list limits and favorites')
        def pick(page,name):
            page.fill('#mapSearch',name)
            page.press('#mapSearch','Enter')
            expect(page.locator('#mapTitle')).to_have_text(name)
        def planner(page):
            page.click('#planOpen')
            expect(page.locator('#planDialog')).to_be_visible()
            expect(page.locator('#planStatus')).to_contain_text('Advisory')
        def action(page,selector):
            page.click(selector)
            expect(page.locator('#planStatus')).to_contain_text('Advisory')
        p.click('#flightSettings');p.click('#quickPair')
        p.select_option('#touchTransport','local')
        p.uncheck('#touchRemember')
        p.click('#touchStart')
        expect(p.locator('#touchQr svg')).to_be_visible()
        invite=pc('touch')['session']
        url=invite['url']
        assert url.startswith('https://127.0.0.1:')
        with socket.create_connection(('127.0.0.1',urlparse(url).port),timeout=5) as sock:
            with ssl._create_unverified_context().wrap_socket(sock,server_hostname='127.0.0.1') as tls:
                assert hashlib.sha256(tls.getpeercert(True)).hexdigest().upper()==invite['fingerprint']
        phone=browser.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,ignore_https_errors=True).new_page()
        phone.on('pageerror',lambda e:errors.append(str(e)))
        phone.set_default_timeout(9000)
        phone.goto(url)
        phone.fill('#mfCode',invite['code'])
        phone.tap('#mfJoin')
        expect(phone.locator('#mfBadge')).to_have_text('View only')
        for width,height in ((390,844),(320,640),(667,375),(844,390),(1024,768)):
            phone.set_viewport_size(dict(width=width,height=height))
            bars=[]
            for mode,nxt in zip(('vehicle','combat','flight','map'),('combat','flight','map','vehicle')):
                host='#starMap' if mode=='map' else '#mfd'
                nav=phone.locator(host+' .viewBar')
                expect(nav.locator('[aria-current]')).to_have_attribute('data-screen',mode)
                phone.wait_for_timeout(150)
                bars.append(nav.evaluate("""n=>[n,...n.children].map(e=>{
                  const {x,y,width,height}=e.getBoundingClientRect();
                  return [x,y,width,height].map(Math.round);
                })"""))
                if width in [390,667]:phone.screenshot(path=PROOF/f'paired-{width}-{mode}.png')
                nav.locator(f'[data-screen={nxt}]').tap()
            assert all(b==bars[0] for b in bars),(width,bars)
        print('PASS paired Flight, MFD, Combat and Map anchors and tab positions')
        phone.set_viewport_size(dict(width=390,height=844))
        for _ in range(3):
            if not p.locator('dialog[open]').count():break
            p.keyboard.press('Escape')
        p.click('#openMap')
        pick(p,'Wiley Flats')
        p.click('#mapPin')
        expect(p.locator('#mapPlanName')).to_have_text('Wala / Wiley Flats')
        planner(p)
        action(p,'#planSave')
        action(p,'[aria-label^="Favorite · Wiley"]')
        p.click('#planShare')
        p.click('#shareCopy')
        code=p.input_value('#shareCode')
        p.click('#shareClose')
        p.click('#planClose')
        phone.tap('#mfd [data-screen=map]')
        expect(phone.locator('#mapPlanName')).to_have_text('Wala / Wiley Flats')
        before=pc('plan')
        planner(phone)
        phone.tap('#planShare')
        phone.fill('#routeInput',code)
        expect(phone.locator('#routePreview')).to_contain_text('Wiley Flats')
        expect(phone.locator('#routeResult')).to_contain_text('1 stop in your current plan')
        phone.screenshot(path=PROOF/'route-phone.png',animations='disabled')
        phone.tap('#shareClose')
        phone.tap('#planClose')
        assert pc('plan')==before
        outside=[]
        phone.on('request',lambda r:outside.append(r.url) if urlparse(r.url).hostname not in (None,'127.0.0.1','localhost') else None)
        p.click('#mineOpen')
        p.fill('#mineSearch','Gold')
        p.select_option('#mineGear','Ship')
        expect(p.locator('#mineList')).to_contain_text('Bloom')
        p.wait_for_timeout(400)
        p.screenshot(path=PROOF/'mining-desktop.png',animations='disabled')
        p.click('#mineClose')
        phone.tap('#mineOpen')
        phone.fill('#mineSearch','Hadanite')
        phone.select_option('#mineGear','Hand')
        phone.select_option('#mineSystem','Stanton')
        expect(phone.locator('#mineList')).to_contain_text('Aberdeen')
        for w,h in [(390,844),(320,640),(844,390),(667,375),(768,1024),(1024,768)]:
            phone.set_viewport_size({'width':w,'height':h})
            phone.wait_for_timeout(240)
            assert phone.evaluate('''()=>['mineDialog','mineFilters','mineList'].every(id=>{
              const el=document.getElementById(id);
              return el.scrollWidth<=el.clientWidth+1&&el.clientHeight>=70&&
                (id!=='mineDialog'||el.scrollHeight<=el.clientHeight+1);
            })'''),(w,h)
            if w in (390,667,320):phone.screenshot(path=PROOF/f'mining-{w}.png')
        phone.set_viewport_size({'width':390,'height':844})
        phone.locator('#mineList').get_by_text('Aberdeen').tap()
        expect(phone.locator('#mapTitle')).to_have_text('Aberdeen')
        expect(phone.locator('#mapMinerals mark')).to_have_text('Hadanite')
        expect(phone.locator('#mapMinerals .mineMethod')).to_have_text(['Mining ship','Ground vehicle','Hand tool'])
        expect(phone.locator('#mapPlanName')).to_have_text('Wala / Wiley Flats')
        assert pc('plan')==before and not outside
        for w,h in [(320,640),(667,375),(390,844)]:
            phone.set_viewport_size({'width':w,'height':h})
            phone.wait_for_timeout(300)
            assert phone.evaluate('''()=>['mineOpen','planOpen','mapPois','mapMineables'].every(id=>{
              const el=document.getElementById(id),r=el.getBoundingClientRect();
              return r.height>=40&&el.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
            })'''),(w,h)
            assert phone.evaluate('''()=>{
              const layers=document.getElementById('mapLayers').getBoundingClientRect();
              const stage=document.getElementById('mapStage').getBoundingClientRect();
              const report=document.getElementById('mapMinerals');
              return layers.bottom<=stage.bottom&&report.scrollWidth<=report.clientWidth+1&&
                report.scrollHeight<=report.clientHeight+1;
            }'''),(w,h)
            phone.screenshot(path=PROOF/f'mineables-{w}.png')
            phone.tap('#mapMineables')
            expect(phone.locator('#mapMinerals')).to_be_hidden()
            phone.tap('#mapMineables')
            expect(phone.locator('#mapMinerals mark')).to_have_text('Hadanite')
        phone.tap('#mineOpen')
        phone.tap('#mineReset')
        phone.select_option('#mineSystem','Pyro')
        phone.fill('#mineSearch','Stileron')
        phone.tap('#mineShow')
        expect(phone.locator('#mapTitle')).to_have_text('Pyro system')
        expect(phone.locator('#mapInfo')).to_contain_text('Akiro Cluster')
        phone.tap('#mineOpen')
        phone.tap('#mineReset')
        expect(phone.locator('#mineCount')).to_have_text('30 areas')
        phone.tap('#mineOff')
        expect(phone.locator('#mapInfo')).to_be_hidden()
        expect(phone.locator('#mineLabel')).to_have_text('Mining')
        assert pc('plan')==before
        print('PASS offline area filters, unchanged plan and mobile mining layouts',flush=True)
        pick(phone,'Area18')
        planner(phone)
        action(phone,'#planAppend')
        action(phone,'#planSave')
        phone.tap('#planFavorites')
        expect(phone.locator('#planList')).to_contain_text('Wiley Flats')
        phone.tap('#planClose')
        pick(phone,'Port Tressler')
        planner(phone)
        action(phone,'#planAppend')
        expect(phone.locator('#planList .planRow')).to_have_count(3)
        expect(p.locator('#planCount')).to_have_text('3')
        route=pc('plan')
        # Intercept the share sheet and clipboard. Never send a message or
        # depend on the desktop browser's platform-specific permissions.
        phone.evaluate('''() => {
            window.sent = [];
            Object.defineProperty(navigator,'share',{value:async data => {
                sent.push(data);
                if (window.failure) throw new DOMException('Share failed',failure);
            }});
            Object.defineProperty(navigator,'clipboard',{value:{writeText:async () => {
                throw new DOMException('Permission denied','NotAllowedError');
            }}});
        }''')
        phone.tap('#planShare')
        phone.tap('#shareSend')
        phone.evaluate("window.failure='AbortError'")
        phone.tap('#shareSend')
        expect(phone.locator('#routeResult')).to_be_empty()
        phone.evaluate("window.failure='NotAllowedError'")
        phone.tap('#shareSend')
        expect(phone.locator('#routeResult')).to_contain_text('Use Copy route')
        phone.tap('#shareCopy')
        expect(phone.locator('#routeResult')).to_contain_text('Copy the selected code')
        shared=phone.input_value('#shareCode')
        assert phone.evaluate('sent')==[{'text':shared}]*3
        assert shared.startswith('SL1-') and json.loads(base64.urlsafe_b64decode(shared[4:]+'==='))==route['stops']
        assert pc('plan')==route
        print('PASS simulated native sharing, cancellation, blocked clipboard fallback and stops-only payload')
        phone.tap('#shareClose')
        planner(p)
        p.click('#planShare')
        p.fill('#routeInput',shared)
        stops=p.locator('#routePreview li').all_text_contents()
        assert [v.split(' · ')[0] for v in stops]==['Wiley Flats','Area18','Port Tressler'],stops
        expect(p.locator('#routeResult')).to_contain_text('3 stops in your current plan')
        p.locator('#routeShare').screenshot(path=PROOF/'route-preview.png',animations='disabled')
        p.click('#shareClose')
        p.click('#planClose')
        assert pc('plan')==route
        print('PASS three ordered stops from phone to desktop without modifying either plan')
        for w,h in [(390,844),(320,640),(844,390),(667,375),(768,1024),(1024,768)]:
            phone.set_viewport_size({'width':w,'height':h})
            phone.wait_for_timeout(280)
            dim=phone.locator('#planDialog').evaluate('e=>[e.clientWidth,e.scrollWidth,e.clientHeight,e.scrollHeight]')
            assert dim[1]<=dim[0]+1 and dim[3]<=dim[2]+1,(w,h,dim)
            assert phone.locator('#planDialog button:visible').evaluate_all('a=>a.every(b=>b.getBoundingClientRect().width>=44 && b.getBoundingClientRect().height>=44)')
            if w in (390,667,320):phone.screenshot(path=PROOF/f'plan-{w}.png')
        phone.set_viewport_size({'width':390,'height':844})
        action(phone,'[aria-label^="Move earlier · Area18"]')
        expect(p.locator('#mapPlanName')).to_contain_text('Area18')
        phone.tap('#planClose')
        p.click('#mapClear')
        expect(phone.locator('#mapPlanName')).to_contain_text('Wiley Flats')
        print('PASS shared phone and desktop plan, six touch sizes, favorites, reorder and manual advancement')
        planner(p)
        p.wait_for_timeout(350)
        p.screenshot(path=PROOF/'plan-desktop.png')
        p.click('#planRoute')
        expect(p.locator('#planList .planRow')).to_have_count(2)
        prev=pc('plan')
        pc('plan/save','POST',empty,409)
        assert prev==pc('plan')
        def intervene(route):
            pc('plan/save','POST',dict(prev,stops=prev['stops'][:1]),200)
            route.continue_()
        p.route('**/api/plan/save',intervene,times=1)
        p.click('[aria-label^="Remove stop · Wiley"]')
        expect(p.locator('#planRetry')).to_be_visible()
        expect(p.locator('#planStatus')).to_contain_text('Changed')
        p.click('#planRetry')
        expect(p.locator('#planList .planRow')).to_have_count(1)
        assert pc('plan')['stops']==prev['stops'][:1]
        saves=[]
        def interrupt(route):
            saves.append(True)
            route.abort()
        p.route('**/api/plan/save',interrupt)
        p.click('[aria-label^="Remove stop · Wiley"]')
        expect(p.locator('#planStatus')).to_contain_text('interrupted')
        p.wait_for_timeout(2700)
        assert len(saves)==1 and pc('plan')['stops']==prev['stops'][:1]
        p.unroute('**/api/plan/save',interrupt)
        p.click('#planRetry')
        expect(p.locator('#planStatus')).to_contain_text('Advisory')
        p.click('#planClose')
        p.reload()
        p.click('#openMap')
        expect(p.locator('#mapPlanName')).to_have_text('Wala / Wiley Flats')
        assert not errors and events.empty(),errors
        phone.close();p.close()
        print('PASS conflict refresh, interrupted write without retries, dashboard reload and no game commands')
    with child(exe,'--no-browser','--simulator') as app:
        page=browser.new_page()
        base=bridge_url(app)
        page.goto(base)
        pc=session(page,base)
        after=pc('plan')
        assert after['saved']==prev['saved'] and after['favorites']==prev['favorites'] and after['stops']==prev['stops'][:1]
        path.write_bytes(b'invalid')
        pc('plan',status=503)
        pc('plan/save','POST',after,503)
        assert path.read_bytes()==b'invalid'
        page.close()
        print('PASS persistent plan across launcher restart and damaged file preserved')

    # A recipient has a different PC profile, browser, and an empty plan.
    recipient=work/'recipient'
    recipient.mkdir()
    with patch.dict(os.environ,TEMP=str(recipient),TMP=str(recipient)),child(exe,'--no-browser','--simulator') as app:
        page=browser.new_page(viewport={'width':1366,'height':768})
        base=bridge_url(app)
        page.goto(base)
        other=session(page,base)
        assert other('plan')==empty
        page.click('#openMap')
        planner(page)
        page.click('#planShare')
        expect(page.locator('#shareCopy')).to_be_disabled()
        expect(page.locator('#shareSend')).to_be_hidden()
        def encode(stops):
            return 'SL1-'+base64.urlsafe_b64encode(json.dumps(stops).encode()).decode().rstrip('=')
        page.fill('#routeInput',encode(longest[:12]))
        expect(page.locator('#routePreview li')).to_have_count(12)
        expect(page.locator('#routeAccept')).to_be_enabled()
        for invalid in (encode(longest[:13]),encode(route['stops']*2),encode(['missing-id']),
                        encode({'stops':route['stops']}),shared.replace('SL1-', 'SL2-')):
            page.fill('#routeInput',invalid)
            expect(page.locator('#routePreview li')).to_have_count(0)
            expect(page.locator('#routeAccept')).to_be_disabled()
        page.fill('#routeInput',shared)
        expect(page.locator('#routePreview li')).to_have_count(3)
        expect(page.locator('#routeAccept')).to_have_text('Use this route')
        assert other('plan')==empty
        page.click('#routeAccept')
        expect(page.locator('#routeShare')).to_be_hidden()
        expect(page.locator('#planList .planRow')).to_have_count(3)
        imported=other('plan')
        assert imported['stops']==route['stops'] and not imported['saved'] and not imported['favorites']
        assert not other('journal') and path.read_bytes()==b'invalid'
        page.close()
        print('PASS independent recipient imported only ordered stops from a mobile route code')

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
