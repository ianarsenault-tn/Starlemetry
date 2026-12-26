"""Test a remembered Starlemetry.com pairing across versions with a local Worker."""
import argparse, os, re, zipfile
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from direct_mfd import LOCAL, local, serve_local
from integration import VERSION, bridge_url, child
from installation import digest
from portable import DEFAULT_ARCHIVE, extracted_build
from upgrade import session
from verify_windows import emulator

def exercise_map(phone, client, host):
    # Only the HTML and first script were loaded before the release. The
    # already-open display still requests its original immutable map URL.
    responses=[]
    def remember(response):
        if response.url.startswith(LOCAL+'/atlas-') or response.url.startswith(LOCAL+'/thumbs-'):
            responses.append((response.url.split('/')[-1],response.status))
    phone.on('response',remember)
    try:
        phone.tap('#mfSwitch')
        phone.tap('#mfd [data-screen=map]')
        phone.wait_for_selector('#mapOverlay[data-loaded]:not([data-loaded=""]), #mfMapStatus[data-tone=error]',state='attached',timeout=24000)
        assert responses and responses[0][1]==200, (client,host,responses)
        expect(phone.locator('#mapNotice')).to_be_empty()
        phone.tap('#mapBrowse')
        preview=phone.locator('#mapResults img[src]').first
        expect(preview).to_have_attribute('src',re.compile('^data:image/webp;base64,'),timeout=12000)
        assert preview.evaluate('async img=>{await img.decode();return img.naturalWidth}')>0
        assert any(name.startswith('thumbs-') for name,_ in responses),responses
        phone.tap('#mapBrowse')
        phone.fill('#mapSearch','Wiley Flats')
        expect(phone.locator('#mapResults')).to_be_visible()
        phone.press('#mapSearch','Enter')
        expect(phone.locator('#mapTitle')).to_have_text('Wiley Flats')
        expect(phone.locator('#mapOverlay')).to_have_attribute('data-loaded','Models/Wala.glb',timeout=18000)
        expect(phone.locator('#mapNotice')).to_be_empty()
        assert all(status==200 for _,status in responses),responses
        print('PASS first map load and Wiley Flats on Wala, phone',client,'PC',host,flush=True)
    finally:
        phone.remove_listener('response',remember)


def verify(engine,old,new,source,previous_mobile=None):
    with engine.chromium.launch(headless=True) as desktop,engine.chromium.launch(headless=True) as mobile:
        phone=mobile.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        def initial(route):
            if not previous_tab:
                return local(route)
            # Serve the public baseline document and app with the local
            # Worker's normal headers. All map requests hit the new Worker.
            path=previous_mobile/('app.js' if route.request.url.endswith('/app.js') else 'index.html')
            serve_local(route,source=path)
        phone.route(LOCAL+'/',initial)
        phone.route(LOCAL+'/app.js',initial)
        errors=[]
        phone.on('pageerror',lambda err:errors.append(type(err).__name__))
        for version,exe in [(source,old),(VERSION,new)]:
            with child(exe,'--no-browser','--simulator') as app:
                previous_tab=previous_mobile is not None
                base=bridge_url(app,version)
                p=desktop.new_page()
                p.route(base,local)
                p.goto(base)
                pc=session(p,base)
                if version==source:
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
                if previous_mobile is not None:
                    exercise_map(phone,source,version)
                    previous_tab=False
                    phone.goto('about:blank')
                    phone.goto(LOCAL+'/')
                    expect(phone.locator('#mfd')).to_be_visible(timeout=30000)
                    expect(phone.locator('#mfBadge')).to_have_text('Locked')
                    exercise_map(phone,VERSION,version)
                    assert not errors,errors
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
        print('PASS local WebRTC service,',source,'remembered mobile display reopened on',VERSION,'locked, no repeated pairing')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('previous',type=Path)
    parser.add_argument('--previous-mobile',type=Path,help='Test first map load on both sides of the mobile rollout')
    parser.add_argument('--wrangler',type=Path,required=True)
    args=parser.parse_args()
    baselines={
        'f1ce79fe64edcd37d376a80ba0c22f4236f74cb60d8e981d420015cc62b5b225':(
            '0.13.1','b67e03a7369c67a60d4659f764744b399047fdb51daa664bd192fb33afbaeb99',
            'a3b743c1a5ad631fb593f649d1d3de8d62d5493b64425e93ec907c20af36a54c'),
        '20d7e7860115303b4c64350e7c694b24984f1eaad1d90e3a6acaa3ee4e477b8b':(
            '1.0','aef53dedb9bc97a918ad049f83edf8611a46551dfc5362c6476e5dc4331fd13d',
            '7966ed264c68407ee25907cdbc5b59eb09696993a42998c368be5253a32e7379'),
    }
    source,script,document=baselines[digest(args.previous)]
    if args.previous_mobile:
        assert digest(args.previous_mobile/'app.js')==script
        assert digest(args.previous_mobile/'index.html')==document
    assert digest(DEFAULT_ARCHIVE)==DEFAULT_ARCHIVE.with_suffix('.zip.sha256').read_text().split()[0]
    with extracted_build() as tmp,patch.dict(os.environ,TEMP=tmp,TMP=tmp,DOTNET_BUNDLE_EXTRACT_BASE_DIR=tmp+'/runtime'):
        work=Path(tmp)
        for folder,archive in [('before',args.previous),('after',DEFAULT_ARCHIVE)]:
            with zipfile.ZipFile(archive) as z:z.extractall(work/folder)
        with emulator(args.wrangler.resolve(),work,dict(os.environ)),sync_playwright() as engine:
            verify(engine,work/'before/Starlemetry/Starlemetry.exe',work/'after/Starlemetry/Starlemetry.exe',source,args.previous_mobile)
