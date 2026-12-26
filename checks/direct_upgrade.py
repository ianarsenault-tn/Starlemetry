"""Test a remembered Starlemetry.com pairing across versions with a local Worker."""
import argparse, os, zipfile
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from direct_mfd import LOCAL, local
from integration import VERSION, bridge_url, child
from installation import digest
from portable import DEFAULT_ARCHIVE, extracted_build
from upgrade import session
from verify_windows import emulator

def verify(engine,old,new):
    with engine.chromium.launch(headless=True) as desktop,engine.chromium.launch(headless=True) as mobile:
        phone=mobile.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        phone.route(LOCAL+'/',local)
        phone.route(LOCAL+'/app.js',local)
        for version,exe in [('0.13.1',old),(VERSION,new)]:
            with child(exe,'--no-browser','--simulator') as app:
                base=bridge_url(app,version)
                p=desktop.new_page()
                p.route(base,local)
                p.goto(base)
                pc=session(p,base)
                if version=='0.13.1':
                    p.click('#flightSettings')
                    p.click('#quickPair')
                    p.check('#touchRemember')
                    p.check('#touchCommands')
                    p.click('#touchStart')
                    expect(p.locator('#touchQr svg')).to_be_visible()
                    info=pc('touch')['session']
                    phone.goto(LOCAL+'/#v1.'+info['link']['seed'])
                    expect(phone.locator('#mfInvite')).to_be_visible(timeout=22000)
                    phone.fill('#mfCode',info['code'])
                    phone.tap('#mfJoin')
                else:
                    assert pc('touch')['remembered']
                    phone.goto(LOCAL+'/')
                expect(phone.locator('#mfd')).to_be_visible(timeout=30000)
                expect(phone.locator('#mfBadge')).to_have_text('Locked')
                assert pc('touch')['remembered'] and pc('touch')['session']['device']
                assert phone.evaluate('!location.hash && isSecureContext')
                if version==VERSION:
                    original=pc('settings/export')
                    changed=dict(original,screen=dict(original['screen'],quality='eco'))
                    preview=pc('settings/preview','POST',changed)
                    pc('settings/restore?preview='+preview['token'],'POST',changed)
                    phone.goto('about:blank')
                    p.reload()
                    phone.goto(LOCAL+'/')
                    expect(phone.locator('#mfd')).to_be_visible(timeout=30000)
                    expect(phone.locator('#mfBadge')).to_have_text('Locked')
                    assert pc('touch')['remembered'] and pc('touch')['session']['device']
                    assert pc('settings/export')==changed
                    print('PASS restored PC preferences, reloaded both displays and resumed the remembered WebRTC pairing locked')
                phone.goto('about:blank')
                pc('exit?confirm=exit','POST')
                app.wait(10)
                p.close()
        print('PASS local WebRTC service, 0.13.1 remembered mobile display reopened on',VERSION,'locked, no repeated pairing')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('previous',type=Path)
    parser.add_argument('--wrangler',type=Path,required=True)
    args=parser.parse_args()
    assert digest(args.previous)=='f1ce79fe64edcd37d376a80ba0c22f4236f74cb60d8e981d420015cc62b5b225'
    assert digest(DEFAULT_ARCHIVE)==DEFAULT_ARCHIVE.with_suffix('.zip.sha256').read_text().split()[0]
    with extracted_build() as tmp,patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/runtime'):
        work=Path(tmp)
        for folder,archive in [('before',args.previous),('after',DEFAULT_ARCHIVE)]:
            with zipfile.ZipFile(archive) as z:z.extractall(work/folder)
        with emulator(args.wrangler.resolve(),work,dict(os.environ)),sync_playwright() as engine:
            verify(engine,work/'before/Starlemetry/Starlemetry.exe',work/'after/Starlemetry/Starlemetry.exe')
