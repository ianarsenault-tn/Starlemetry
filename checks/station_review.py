"""Exercise the station report locally, including deep links to the live renderer."""
import sys,hashlib,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from catalog import entries,review
OUT=ROOT/'output/playwright'
OUT.mkdir(parents=True,exist_ok=True)

def check(b):
    pg=b.new_page(viewport=dict(width=1440,height=960))
    errors=[]
    pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.on('console',lambda m:errors.append(m.text[:480]) if m.type=='error' else None)
    pg.goto((ROOT/'Station-review.html').as_uri())
    grid=pg.locator('#grid article')
    expect(grid).to_have_count(len(review))
    data=pg.evaluate('stations.map(({file,sha,note,sources,evidence})=>({file,sha,note,sources,evidence}))')
    for d in data:
        f=d.pop('file')
        assert d.pop('sha')==hashlib.sha256((ROOT/f).read_bytes()).hexdigest(),f
        for key in d:assert d[key]==review[f][key],f
    links=pg.locator('#grid .model').evaluate_all('aa=>aa.map(a=>a.hash.slice(1))')
    assert sorted('Models/'+s+'.glb' for s in links)==sorted(review)
    assert pg.evaluate("""async ()=>{for(const i of document.querySelectorAll('#grid article img')){
        i.loading='eager';await i.decode();if(i.naturalWidth!==400||i.naturalHeight!==400)return false
    }return true}""")
    pg.screenshot(path=OUT/'review.jpg',type='jpeg',quality=94)
    grid.first.get_by_role('button').click()
    expect(pg.locator('dialog h2')).to_contain_text('Baijini Point')
    pg.keyboard.press('ArrowRight')
    expect(pg.locator('dialog h2')).to_contain_text('Seraphim Station')
    pg.keyboard.press('Escape')
    pg.get_by_role('button',name='Nyx',exact=True).click()
    expect(grid).to_have_count(33)
    pg.locator('select').select_option('Unverified')
    expect(grid).to_have_count(3)
    pg.get_by_role('searchbox').fill('BRK-127')
    expect(grid).to_have_count(0)
    pg.get_by_text('Clear filters').click()
    pg.get_by_role('searchbox').fill('BRK127')
    expect(grid).to_have_count(1)
    pg.set_viewport_size(dict(width=390,height=844))
    assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
    pg.screenshot(path=OUT/'review-mobile.jpg',type='jpeg',quality=90)
    with pg.expect_popup() as info:
        grid.locator('a.model').click()
    viewer=info.value
    viewer.wait_for_selector('canvas[data-loaded*="BRK-127"]',timeout=20000)
    expect(viewer.locator('#title')).to_have_text('QV Breaker Station BRK-127')
    viewer.close()
    assert not errors,errors
    pg.close()
    print('PASS report hashes, source links,',len(links)*2,'images, filters, navigation, mobile and 3D deep link')
if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
