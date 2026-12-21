"""Verify the illustrated hull review and its relationship to the ship picker."""
from integration import ROOT,CHROME,PROOF,child,bridge_url
from playwright.sync_api import sync_playwright,expect
import hashlib,json

def check(b):
    p=b.new_page(viewport=dict(width=1440,height=965))
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m:errors.append(m.text[:300]) if m.type=='error' else None)
    p.on('request',lambda r:errors.append(r.url[:65]) if r.url.startswith('https:') else None)
    p.goto((ROOT/'Ship-review.html').as_uri())
    grid=p.locator('#grid article')
    refs=json.loads((ROOT/'studio/ship-references.json').read_bytes())
    expect(grid).to_have_count(len(refs['models']))
    meta=p.evaluate('ships.map(({id,key,after,links,note})=>[id,key,after.sha,links,note])')
    for name,scan,sha,links,note in meta:
        assert refs['classes'][name]==scan
        assert hashlib.sha256((ROOT/f'Models/Fleet/{scan}.glb').read_bytes()).hexdigest()==sha
        assert note and all(url.startswith('https://') for label,url in links)
    for mode in ('iso','top'):
        p.locator('#systems [data-mode="'+mode+'"]').click()
        assert p.evaluate("""async()=>{
          for(const img of document.querySelectorAll('#grid img')){
            img.loading='eager';await img.decode();
            if(img.naturalWidth!==360||img.naturalHeight!==360)return false;
          }
          return true;
        }""")
        p.screenshot(path=PROOF/f'ship-review-{mode}.jpg',type='jpeg',quality=93)
    grid.first.locator('button').click()
    expect(p.locator('dialog h2')).to_contain_text('Cutlass Black')
    p.keyboard.press('ArrowRight')
    expect(p.locator('dialog h2')).to_contain_text('Corsair')
    p.locator('#angle [data-mode="iso"]').click()
    p.screenshot(path=PROOF/'ship-compare.jpg',type='jpeg',quality=93)
    p.keyboard.press('Escape')
    p.locator('#filter').select_option('Family')
    expect(grid).to_have_count(2)
    p.get_by_role('searchbox').fill('unknown reference')
    expect(grid).to_have_count(0)
    p.locator('#clear').click()
    p.get_by_role('searchbox').fill('ORIG_85X')
    expect(grid).to_have_count(1)
    p.set_viewport_size(dict(width=390,height=844))
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.screenshot(path=PROOF/'ship-review-mobile.jpg',type='jpeg',quality=93)
    with p.expect_popup() as result:grid.locator('a.model').click()
    v=result.value
    expect(v.locator('#shipViewer')).to_have_attribute('data-ship','ORIG_85X',timeout=15000)
    v.close()
    print('PASS references, local payload hashes, 712 views, search, navigation and offline 3D links',flush=True)
    with child('Starlemetry.exe','--no-browser') as proc:
        url=bridge_url(proc)
        p.set_viewport_size(dict(width=1440,height=900))
        p.goto(url+'#ship/DRAK_Cutlass_Black')
        expect(p.locator('#shipViewer')).to_have_attribute('data-ship','DRAK_Cutlass_Black',timeout=15000)
        # Change the selected class several times before any network response arrives.
        p.evaluate("""()=>{for(const id of ['AEGS_Avenger_Titan','RSI_Polaris','DRAK_Corsair'])
            pickShip(shipIndex.resolve({shipClass:id}),true)}""")
        assert p.evaluate('async()=>{await Promise.all(pendingScans.values());return pendingScans.size===0}')
        expect(p.locator('#shipViewer')).to_have_attribute('data-ship','DRAK_Corsair')
        assert p.evaluate('recentScans.size<=2')
        with p.expect_popup() as popup:p.locator('#reviewShip').click()
        audit=popup.value
        expect(audit.locator('dialog h2')).to_contain_text('Corsair',timeout=12000)
        audit.close()
        p.keyboard.press('Escape')
        p.goto(url+'Ship-review.html#mauler')
        with p.expect_popup() as extra:p.locator('dialog a.model').click()
        viewer=extra.value
        expect(viewer.locator('#shipViewer')).to_have_attribute('data-ship','VNCL_Mauler',timeout=15000)
        expect(viewer.locator('#tryShip')).to_be_hidden()
        viewer.close()
    assert not errors,errors[:3]
    p.close()
    print('PASS loopback selection race, bounded cache, report deep links and encounter-only preview')

if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
