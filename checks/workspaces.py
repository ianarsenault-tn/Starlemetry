"""Real dashboard, temp launch, simulator and browser phone. Never fall through to a live action."""
from pathlib import Path
from queue import Queue
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlparse
import hashlib, json, os, socket, ssl, zipfile
from playwright.sync_api import sync_playwright,expect
from integration import CHROME, PROOF, bridge_url, child
from installation import digest
from portable import extracted_build, DEFAULT_ARCHIVE
from upgrade import session

def run(browser,exe,work):
    profile=work/'Starlemetry-simulator'
    profile.mkdir(exist_ok=True)
    ship='Fixture_Light'
    original=dict(name='v_invoke_ping',holdMs=500,label='Sweep',color='mint')
    legacy=profile/'mfd.json'
    legacy.write_text(json.dumps({ship:[original]+[None]*11}))
    initial=digest(legacy)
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
        def read(name=ship):return pc('workspace/read','POST',{'ship':name})
        def save(pages,status,version='legacy',name=ship):
            return pc('workspace/save','POST',dict(ship=name,revision=version,pages=pages),status=status)
        assert read()['revision']=='legacy' and read()['vehicle'][0]['slots'][0]['label']=='Sweep'
        assert p.request.post(base+'api/workspace/read',data={'ship':ship}).status==403
        assert p.request.post(base+'api/workspace/save',data={}).status==403
        assert not (profile/'workspaces.json').exists()
        page=dict(title='Main',slots=[original]+[None]*11)
        for invalid in [[dict(page,token='X')],[dict(page,slots=[original]*13)],[dict(page,title=' ')],
                        [dict(page,slots=[dict(original,command='unlock')]+[None]*11)],
                        [page,dict(page,title='MAIN')],[dict(page,title=str(i)) for i in range(7)]]:
            save(invalid,400)
        save([page],400,name='../invalid')
        assert not (profile/'workspaces.json').exists()
        p.click('#signal')
        p.get_by_role('button',name='Start simulator').click()
        phase('parked')
        for _ in range(80):
            if p.evaluate("online==='online' && recent?.game===3"):break
            p.wait_for_timeout(100)
        else:raise AssertionError('No simulator')
        p.keyboard.press('v')
        key=lambda i:'[data-slot="'+str(i)+'"]'
        expect(p.locator(key(0)+' strong')).to_have_text('Sweep')
        expect(p.locator('#mfPager')).to_be_hidden()
        p.click('#mfEdit')
        expect(p.locator('#mfScope')).to_have_value(ship)
        p.locator(key(0)).drag_to(p.locator(key(1)))
        expect(p.locator(key(1)+' strong')).to_have_text('Sweep')
        p.locator(key(1)).drag_to(p.locator(key(0)))
        expect(p.locator(key(0)+' strong')).to_have_text('Sweep')
        p.focus('#mfManage')
        p.keyboard.press('Enter')
        p.fill('#mfPageName','Arrival')
        p.select_option('#mfTemplate','industry')
        p.click('#mfAddPage')
        p.click('#mfDuplicate')
        p.fill('#mfPageName','arrival')
        p.click('#mfApply')
        expect(p.locator('#mfPagesError')).to_contain_text('different')
        p.fill('#mfPageName','Surface')
        p.click('#mfEarlier')
        p.click('#mfDelete')
        p.click('#mfBack')
        expect(p.locator('#mfPagesList button')).to_have_count(3)
        p.click('#mfDelete')
        p.click('#mfApply')
        expect(p.locator('#mfPagesList button')).to_have_count(2)
        p.click('#mfApply')
        p.click('#mfPrev')
        expect(p.locator('#mfPage')).to_have_value('0')
        p.click(key(0))
        p.click('#mfMove')
        p.click('#mfNext')
        p.click(key(11))
        expect(p.locator(key(11)+' strong')).to_have_text('Sweep')
        p.click('#mfSave')
        expect(p.locator('#mfEditor')).to_be_hidden()
        expect(p.locator('#mfBadge')).to_have_text('Locked')
        snap=read()
        pages=snap['vehicle']
        assert [v['title'] for v in pages]==['Arrival','Industry']
        assert pages[0]['slots'][0] is None and pages[1]['slots'][11]['label']=='Sweep'
        save([page],409)
        pc('mfd','POST',dict(ship=ship,slots=page['slots']),409)
        assert read()==snap and digest(legacy)==initial
        print('PASS legacy migration, validation, reorder, rename, remove, cross-page move, stale and old client protection')
        p.screenshot(path=PROOF/'workspace-desktop.png')
        p.click('#mfEdit')
        p.click('#mfManage')
        with p.expect_download() as download:p.click('#mfExport')
        exported=json.loads(download.value.path().read_text('utf8'))
        assert set(exported)=={'format','version','pages'} and exported['pages']==pages
        assert ship not in json.dumps(exported)
        p.click('#mfPagesClose');p.click('#mfCancel')
        p.click('#mfClose')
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
        expect(phone.locator('#mfPager')).to_be_visible()
        expect(phone.locator('#mfBadge')).to_have_text('View only')
        phone.tap('#mfNext')
        expect(phone.locator(key(11)+' strong')).to_have_text('Sweep')
        for w,h in [(390,844),(320,640),(844,390),(667,375),(768,1024),(1024,768)]:
            phone.set_viewport_size({'width':w,'height':h})
            phone.wait_for_timeout(260)
            dim=phone.locator('#mfd').evaluate('e=>[e.clientWidth,e.clientHeight,e.scrollWidth,e.scrollHeight]')
            assert dim[2]<=dim[0]+1,(w,h,dim)
            assert phone.locator('#mfGrid button').evaluate_all('a=>a.every(b=>b.clientWidth>=44 && b.clientHeight>=44)')
            if w!=320:assert dim[3]<=dim[1]+1,(w,h,dim)
            print('Page layout',w,h,dim)
            if w in [390,844,667]:phone.screenshot(path=PROOF/f'workspace-{w}.png')
        phone.set_viewport_size({'width':390,'height':844})
        phone.tap('#mfEdit')
        phone.screenshot(path=PROOF/'workspace-editor.png')
        phone.tap('#mfManage')
        expect(phone.locator('#mfPages')).to_be_visible()
        phone.screenshot(path=PROOF/'workspace-organize.png')
        def upload(data):
            phone.set_input_files('#mfImportFile',{'name':'layout.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
        upload(dict(exported,token='forbidden'))
        expect(phone.locator('#mfPagesError')).to_be_visible()
        upload(exported)
        expect(phone.locator('#mfPagesTitle')).to_have_text('Review layout')
        phone.tap('#mfPreview details:nth-child(2) summary')
        expect(phone.locator('#mfPreview')).to_contain_text('v_invoke_ping')
        assert read()==snap
        phone.tap('#mfApply');phone.tap('#mfApply')
        phone.tap('#mfNext');phone.tap(key(11))
        phone.fill('#mfLabel','Phone draft')
        phase('rover')
        phone.wait_for_timeout(700)
        expect(phone.locator('#mfScope')).to_have_value(ship)
        phone.tap('#mfSave')
        expect(phone.locator('#mfEditor')).to_be_hidden()
        assert read()['vehicle'][1]['slots'][11]['label']=='Phone draft'
        expect(phone.locator('#mfLayout')).to_have_text('Shared layout')
        phase('parked')
        expect(phone.locator('#mfLayout')).to_have_text('Vehicle layout')
        phone.select_option('#mfPage','1')
        expect(phone.locator(key(11)+' strong')).to_have_text('Phone draft')
        print('PASS export, strict import preview, paired touch editor, draft bound to original vehicle and automatic switch')
        phone.tap('#mfEdit')
        phone.tap(key(11));phone.fill('#mfLabel','Unsaved')
        current=read()
        save(pages,200,current['revision'])
        phone.tap('#mfSave')
        expect(phone.locator('#mfPagesTitle')).to_have_text('Saved layout changed')
        phone.tap('#mfBack')
        expect(phone.locator('#mfLabel')).to_have_value('Unsaved')
        phone.tap('#mfSave')
        expect(phone.locator('#mfPages')).to_be_visible()
        phone.tap('#mfApply')
        expect(phone.locator('#mfEditor')).to_be_visible()
        assert read()['vehicle']==pages
        phone.tap('#mfCancel')
        expect(phone.locator('#mfEdit')).to_be_enabled()
        p.keyboard.press('Escape');p.keyboard.press('Escape')
        p.keyboard.press('v')
        expect(p.locator('#mfPager')).to_be_visible()
        p.select_option('#mfPage','1')
        p.click('#mfLink')
        expect(p.locator('#mfBadge')).to_have_text('Simulator')
        phone.select_option('#mfPage','1')
        phone.tap('#mfEdit')
        phone.tap(key(11))
        phone.fill('#mfLabel','On phone')
        phone.tap('#mfSave')
        expect(phone.locator('#mfEditor')).to_be_hidden()
        expect(p.locator(key(11)+' strong')).to_have_text('On phone',timeout=7000)
        expect(p.locator('#mfBadge')).to_have_text('Locked')
        p.click('#mfEdit')
        p.click(key(11))
        p.fill('#mfLabel','On PC')
        p.click('#mfSave')
        expect(phone.locator(key(11)+' strong')).to_have_text('On PC')
        p.click('#mfEdit')
        p.click('#mfManage')
        for _ in range(4):p.click('#mfDuplicate')
        expect(p.locator('#mfDuplicate')).to_be_disabled()
        expect(p.locator('#mfAddPage')).to_be_disabled()
        p.click('#mfApply')
        p.click('#mfSave')
        expect(p.locator('#mfEditor')).to_be_hidden()
        expect(phone.locator('#mfPage option')).to_have_count(6)
        print('PASS drag, keyboard access, six-page limit, display refresh, old permission revoked')
        before=read()
        phone.tap('#mfEdit')
        phone.select_option('#mfScope','shared')
        phone.tap('#mfManage')
        phone.select_option('#mfTemplate','flight')
        phone.tap('#mfAddPage')
        phone.fill('#mfPageName','Docking')
        phone.select_option('#mfTemplate','industry')
        phone.tap('#mfAddPage')
        phone.fill('#mfPageName','Industry')
        phone.locator('#mfPageName').blur()
        phone.screenshot(path=PROOF/'workspace-shared.png')
        phone.tap('#mfApply')
        phone.tap('#mfCancel')
        expect(phone.locator('#mfPage option')).to_have_count(6)
        assert read()==before
        print('PASS cancel shared page edits without changing the vehicle preset')
        assert events.empty() and not errors,errors
        print('PASS simultaneous edit recovery and no simulator commands')
        phone.close();p.close()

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
