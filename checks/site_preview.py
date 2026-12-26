"""Exercise the isolated Pages tree and simulated GitHub responses with no network access."""
import argparse
from pathlib import Path
import re
from urllib.parse import urlsplit,unquote

from playwright.sync_api import sync_playwright,expect
from release_site import ROUTES,RELEASES,ZIP,SETUP,SITE,VERSION,REPO


def run(site,proof):
    js=(site/'site.js').read_text('utf8')
    tag=re.search(r"const bundled='(v"+VERSION+r")'",js)[1]
    future='v'+str(int(tag.split('.')[0][1:])+1)+'.1'
    api='https://api.github.com/repos/'+REPO+'/releases/latest'
    errors=[]
    mode='offline'
    def serve(route):
        req=route.request.url
        if req==api:
            if mode=='offline':return route.abort()
            assets=[dict(name=n,state='uploaded',size=(i+2)*1048576,browser_download_url=RELEASES+'download/'+future+'/'+n)
                    for i,n in enumerate([SETUP,SETUP+'.sha256',ZIP,ZIP+'.sha256'])]
            if mode=='partial':assets.pop()
            if mode=='wrong':assets[0]['browser_download_url']='https://invalid.example/setup.exe'
            return route.fulfill(json=dict(tag_name=future,draft=False,prerelease=mode=='preview',published_at='2026-01-01T00:00:00Z',assets=assets),
                                 headers={'Access-Control-Allow-Origin':SITE})
        if req.startswith(SITE+'/'):
            path=(site/unquote(urlsplit(req).path).lstrip('/')).resolve()
            if path.is_dir():path=path/'index.html'
            if path.is_relative_to(site) and path.is_file():
                return route.fulfill(path=path)
        errors.append(req)
        return route.abort()
    def check_image(img,width):
        # Wait for the visible chapter's lazy image to actually arrive before decoding.
        img.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
        expect(img).to_be_in_viewport()
        expect(img).to_have_js_property('naturalWidth',width)
        assert img.evaluate('async e=>{await e.decode();return e.naturalWidth}')==width
    def checked(page,url):
        page.goto(SITE+url,wait_until='load')
        page.wait_for_function('document.fonts.status==="loaded"')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(page.viewport_size,url)
        assert page.evaluate("Array.from(document.querySelectorAll('a[href^=\"#\"]')).every(a=>!a.hash || document.getElementById(a.hash.slice(1)))"),url
    with sync_playwright() as pw,pw.chromium.launch(headless=True) as browser:
        for width,height in [(1440,900),(390,844),(320,640)]:
            page=browser.new_page(viewport=dict(width=width,height=height),is_mobile=width<700,has_touch=width<700,
                                  reduced_motion='reduce' if width==320 else 'no-preference',service_workers='block')
            page.route('**/*',serve)
            page.on('pageerror',lambda error:errors.append(str(error)))
            for path in ROUTES:
                checked(page,path)
                if proof and path in ['/download/','/patch-notes/']:
                    page.screenshot(path=proof/f'site-{path.strip("/")}-{width}.png',animations='disabled')
                if path=='/screenshots/':
                    page.click('[data-filter=controls]')
                    page.locator('.gallery button').filter(has_text='Control pages').click()
                    expect(page.locator('#viewer')).to_be_visible()
                    page.wait_for_function('document.getElementById("largeImage").naturalWidth>0')
                    page.click('#close')
                    if tuple(map(int,tag[1:].split('.'))) >= (0,16):
                        page.click('[data-filter=map]')
                        page.locator('.gallery button').filter(has_text='Multi-stop route').click()
                        expect(page.locator('#largeImage')).to_have_attribute('src','/media/mobile-plan.png?v='+tag)
                        page.wait_for_function('document.getElementById("largeImage").naturalWidth>0')
                        page.click('#close')
                        for title,slug in [('Mining reference','mining-mobile'),('Mining by ship','mining-desktop')]:
                            page.locator('.gallery button').filter(has_text=title).click()
                            expect(page.locator('#largeImage')).to_have_attribute('src','/media/'+slug+'.png?v='+tag)
                            assert page.locator('#largeImage').evaluate('async e=>{await e.decode();return e.naturalWidth}')>0
                            page.click('#close')
                    if tuple(map(int,tag[1:].split('.'))) >= (0,18):
                        page.click('[data-filter=setup]')
                        for title,slug in [('Your first flight','setup-guide'),('Back up and restore','settings-backup')]:
                            page.locator('.gallery button').filter(has_text=title).click()
                            expect(page.locator('#largeImage')).to_have_attribute('src','/media/'+slug+'.png?v='+tag)
                            assert page.locator('#largeImage').evaluate('async e=>{await e.decode();return e.naturalWidth}')==1440
                            page.click('#close')
                    if tuple(map(int,tag[1:].split('.'))) >= (1,0):
                        for group,title,file in [
                            ('map','Route sharing','route-preview.png'),
                            ('map','Exploration journal','exploration-journal.jpg'),
                            ('map','Local mineables','local-mineables.png'),
                            ('setup','Flight assistant','flight-assistant.jpg'),
                            ('flight','Manage flights','manage-flights.png')
                        ]:
                            page.click(f'[data-filter={group}]')
                            page.locator('.gallery button').filter(has_text=title).click()
                            expect(page.locator('#largeImage')).to_have_attribute('src','/media/'+file+'?v='+tag)
                            assert page.locator('#largeImage').evaluate('async e=>{await e.decode();return e.naturalWidth}')>0
                            page.click('#close')
                if path=='/guide/':
                    if not page.locator('#query').is_visible():page.click('#topics')
                    page.fill('#query','Organize control pages')
                    page.locator('#results a[href="#organize-control-pages"]').first.click()
                    expect(page.locator('#organize-control-pages')).to_be_visible()
                    if proof:page.screenshot(path=proof/f'site-guide-{width}.png',animations='disabled')
                    checked(page,'/guide/#update-or-uninstall')
                    expect(page.locator('#install')).to_contain_text('Install & restart')
                    if tuple(map(int,tag[1:].split('.'))) >= (0,16):
                        checked(page,'/guide/#save-places-and-plan-a-trip')
                        expect(page.locator('#save-places-and-plan-a-trip')).to_be_visible()
                        expect(page.locator('#star-map')).to_contain_text('Add stop')
                        if proof:page.screenshot(path=proof/f'site-planning-{width}.png',animations='disabled')
                        checked(page,'/guide/#find-mining-areas')
                        expect(page.locator('#find-mining-areas')).to_be_visible()
                        expect(page.locator('#star-map')).to_contain_text('Clear layer')
                        img=page.locator('#star-map img[src*="mining-mobile"]')
                        assert page.locator('#star-map .example img').evaluate_all('''images=>images.every(i=>
                            i.width<=i.getAttribute('width')||+i.getAttribute('width')>=+i.getAttribute('height'))''')
                        check_image(img,390)
                        if proof:page.screenshot(path=proof/f'site-mining-{width}.png',animations='disabled')
                    if tuple(map(int,tag[1:].split('.'))) >= (0,17):
                        checked(page,'/guide/#choose-flight-warnings')
                        expect(page.locator('#choose-flight-warnings')).to_be_visible()
                        checked(page,'/guide/#bookmark-and-review-a-flight')
                        expect(page.locator('#bookmark-and-review-a-flight')).to_be_visible()
                        img=page.locator('img[src*="flight-moments"]')
                        check_image(img,1440)
                        if proof:page.screenshot(path=proof/f'site-moments-{width}.png',animations='disabled')
                    if tuple(map(int,tag[1:].split('.'))) >= (0,18):
                        checked(page,'/guide/#set-up-your-first-flight')
                        expect(page.locator('#set-up-your-first-flight')).to_be_visible()
                        expect(page.locator('#install')).to_contain_text('Get started')
                        checked(page,'/guide/#back-up-and-restore-settings')
                        expect(page.locator('#back-up-and-restore-settings')).to_be_visible()
                        expect(page.locator('#install')).to_contain_text('Review previous settings')
                        for slug in ('setup-guide-narrow','settings-backup-narrow'):
                            img=page.locator('img[src*="'+slug+'"]')
                            check_image(img,390)
                        if proof:page.screenshot(path=proof/f'site-backup-{width}.png',animations='disabled')
                    if tuple(map(int,tag[1:].split('.'))) >= (1,0):
                        checked(page,'/guide/#windows-setup')
                        img=page.locator('img[src*="windows-setup.png"]')
                        check_image(img,int(img.get_attribute('width')))
                        img.click()
                        expect(page.locator('#example-view')).to_be_visible()
                        page.keyboard.press('Escape')
                        expect(page.locator('#example-view')).to_be_hidden()
                        if proof:page.screenshot(path=proof/f'site-setup-{width}.png',animations='disabled')
                    if tuple(map(int,tag[1:].split('.'))) >= (0,19):
                        checked(page,'/guide/#navigate-on-a-phone-or-tablet')
                        expect(page.locator('#navigate-on-a-phone-or-tablet')).to_be_visible()
                        expect(page.get_by_text('the display requests fresh readings')).to_be_visible()
            assert not errors,errors
            print('PASS six routes with offline release API, gallery, guide search, links and width',width)
            if width==1440:
                for mode in ['partial','wrong','preview','valid']:
                    checked(page,'/download/')
                    page.wait_for_load_state('networkidle')
                    current=future if mode=='valid' else tag
                    expect(page.locator('[data-version]')).to_have_text('Version '+current[1:])
                    for label,name in [('setup',SETUP),('zip',ZIP)]:
                        target=RELEASES+'download/'+current+'/'+name
                        expect(page.locator('[data-'+label+']')).to_have_attribute('href',target)
                        expect(page.locator('[data-'+label+'-checksum]')).to_have_attribute('href',target+'.sha256')
                expect(page.locator('[data-size]')).to_have_text('2 MiB')
                expect(page.locator('[data-zip-size]')).to_have_text('4 MiB')
                print('PASS stable, incomplete, unexpected URL and prerelease download behavior')
                mode='offline'
            page.close()
    assert not errors,errors


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site',type=Path,required=True)
    parser.add_argument('--proof',type=Path)
    args=parser.parse_args()
    if args.proof:args.proof.mkdir(parents=True,exist_ok=True)
    run(args.site.resolve(),args.proof)
