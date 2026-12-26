"""Render real desktop UI against simulated update status. No install or network."""
import os, zipfile
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from integration import PROOF, CHROME, VERSION, child, bridge_url
from portable import DEFAULT_ARCHIVE, extracted_build

def run(browser,exe):
    with child(exe,'--simulator','--no-browser') as app:
        base=bridge_url(app)
        p=browser.new_page(viewport=dict(width=1440,height=900))
        p.set_default_timeout(5200)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        q=p.locator
        p.goto(base)
        expect(q('#updateNotice')).to_be_hidden()
        assert p.request.get(base+'api/updates').status==403
        assert p.request.post(base+'api/updates/reveal').status==403
        p.click('#flightSettings');p.click('#manageUpdates')
        expect(q('#updateAction')).to_be_disabled()
        expect(q('#updateState')).to_have_text('Simulator session')
        prefix,_,last=VERSION.rpartition('.')
        offered=f'{prefix}.{int(last)+1}'
        saved=dict(state='available',kind='patch',size=63320064,full=True,received=0,enabled=True,
                   available=offered,installed=VERSION,simulator=False,error='')
        commands=[]
        waiting=[]
        def handle(route):
            req=route.request
            if req.method=='GET':return route.fulfill(json=saved)
            cmd=req.url.split('/api/updates/')[-1]
            commands.append(cmd)
            if cmd.startswith('automatic?'):saved.update(enabled=cmd.endswith('true'))
            elif cmd=='download?choice=patch':saved.update(state='models')
            elif cmd=='cancel' and waiting:
                saved.update(state='ready',error='Update canceled. Starlemetry is still running.')
                waiting.pop().fulfill(status=409)
            elif cmd=='cancel':saved.update(state='available')
            elif cmd=='download?choice=setup':saved.update(state='downloading',received=333000000,size=666000000,kind='setup')
            elif cmd=='reveal':saved.update(error='Exit Starlemetry before opening the selected file.',waitingForShell=False)
            elif cmd=='install' and commands.count('install')>1:
                saved.update(state='launching',error='',package=f'Starlemetry-{offered}-Setup-7421f7c0d259491a93dd32197cb95f8e.exe')
                waiting.append(route)
                return
            elif cmd=='install':
                saved.update(error='Finish any recording and disconnect from the game before restarting.')
                return route.fulfill(status=409)
            elif cmd=='check':saved.update(state='current',available=None,kind=None,size=None)
            else:raise AssertionError(cmd)
            route.fulfill(status=204)
        p.route(base+'api/updates',handle)
        p.route(base+'api/updates/**',handle)
        p.reload()
        expect(q('#updateHeadline')).to_have_text('Starlemetry '+offered)
        expect(q('#updateNotice')).to_be_visible()
        assert not commands
        p.screenshot(path=PROOF/'update-banner.png')
        p.click('#hideUpdate')
        expect(q('#updateNotice')).to_be_hidden()
        p.click('#flightSettings')
        p.screenshot(path=PROOF/'update-settings.png')
        p.click('#manageUpdates')
        expect(q('#updateAction')).to_have_text('Download patch')
        expect(q('#updateAlternate')).to_be_visible()
        p.screenshot(path=PROOF/'update-review.png')
        p.uncheck('#autoUpdates')
        expect(q('#updateAction')).to_be_enabled()
        p.click('#updateAction')
        expect(q('#updateState')).to_have_text('Checking 3D models…')
        p.click('#updateAction')
        expect(q('#updateAction')).to_have_text('Download patch')
        p.click('#updateAlternate')
        expect(q('#updateProgress')).to_be_visible()
        expect(q('#updateState')).to_have_text('Downloading · 50%')
        saved.update(state='ready')
        expect(q('#updateAction')).to_have_text('Install & restart')
        p.click('#updateAction')
        expect(q('#updateError')).to_contain_text('disconnect')
        assert commands==['automatic?enabled=false','download?choice=patch','cancel','download?choice=setup','install']
        p.click('#updateAction')
        expect(q('#updateState')).to_have_text('Waiting for Windows…')
        expect(q('#updateAction')).to_have_text('Cancel')
        p.click('#updateAction')
        expect(q('#updateError')).to_contain_text('Update canceled')
        expect(q('#updateAction')).to_be_enabled()
        p.click('#updateAction')
        expect(q('#updateState')).to_have_text('Waiting for Windows…')
        expect(q('#updateFilename')).to_have_text(saved['package'])
        saved.update(state='ready',canReveal=True,waitingForShell=True,error='Windows did not start setup within a minute. Dismiss any old prompt before continuing.')
        waiting.pop().fulfill(status=504)
        expect(q('#updateAction')).to_have_text('Show file')
        expect(q('#updateNotes')).to_have_text('Open release ↗')
        expect(q('#updateError')).to_contain_text('within a minute')
        p.set_viewport_size(dict(width=800,height=600))
        assert q('#updates').evaluate('d=>d.scrollWidth<=d.clientWidth+1')
        assert q('#updates').evaluate('d=>d.scrollHeight<=d.clientHeight+1')
        p.screenshot(path=PROOF/'update-timeout.png')
        p.set_viewport_size(dict(width=360,height=740))
        assert q('#updates').evaluate('d=>d.scrollWidth<=d.clientWidth+1')
        p.click('#updateAction')
        expect(q('#updateAlternate')).to_have_text('Show file')
        expect(q('#updateAction')).to_have_text('Install & restart')
        expect(q('#updateError')).to_contain_text('Exit Starlemetry')
        assert commands[-1]=='reveal' and commands.count('install')==3
        print('PASS responsive cancel during a pending launch, timeout notice, retry and manual release link')
        p.click('#updates .close')
        p.keyboard.press('Escape')
        saved.update(state='manual',error='')
        p.reload()
        p.click('#reviewUpdate')
        expect(q('#updateNotes')).to_have_text('Open release ↗')
        p.click('#updateAction')
        expect(q('#updateState')).to_have_text('You’re up to date')
        expect(q('#updateNotes')).to_have_text('Patch notes ↗')
        p.click('#updates .close')
        saved.update(state='offline',error='Could not check GitHub.')
        p.reload()
        p.set_viewport_size(dict(width=800,height=600))
        p.click('#flightSettings');p.click('#manageUpdates')
        expect(q('#updateError')).to_be_visible()
        assert q('#updates').evaluate('d=>d.scrollWidth<=d.clientWidth+1')
        p.screenshot(path=PROOF/'update-offline.png')
        assert not errors,errors
        p.close()
        print('PASS startup prompt, Later, manual check, opt out, patch, cancel, full setup, blocked restart, offline and narrow UI')

if __name__=='__main__':
    with extracted_build() as tmp, patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/bundle'):
        exe=os.environ.get('STARLEMETRY_EXE')
        if not exe:
            from installation import digest
            assert digest(DEFAULT_ARCHIVE)==DEFAULT_ARCHIVE.with_suffix('.zip.sha256').read_text().split()[0]
            with zipfile.ZipFile(DEFAULT_ARCHIVE) as archive:archive.extractall(tmp)
            exe=Path(tmp)/'Starlemetry/Starlemetry.exe'
        with sync_playwright() as engine:
            browser=engine.chromium.launch(executable_path=CHROME,headless=True)
            try:run(browser,exe)
            finally:browser.close()
