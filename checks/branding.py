"""Check the shipped logo, palette, embedded Windows icons and responsive header."""
import base64,struct
from playwright.sync_api import sync_playwright,expect
from integration import ROOT,CHROME

def icons():
    data=(ROOT/'brand/Starlemetry.ico').read_bytes()
    app=(ROOT/'Starlemetry.exe').read_bytes()
    sizes=[]
    for i in range(struct.unpack_from('<H',data,4)[0]):
        w,h,_,_,_,_,length,start=struct.unpack_from('<BBBBHHII',data,6+i*16)
        png=data[start:start+length]
        assert w==h and len(png)==length and png.startswith(b'\x89PNG') and png in app
        sizes.append(w or 256)
    assert sizes==[16,20,24,32,40,48,64,128,256]
    print('PASS all nine Starlemetry icons embedded in the Windows executable')

def check(browser):
    errors=[]
    pg=browser.new_page(viewport={'width':1440,'height':900})
    pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.on('request',lambda req:errors.append(req.url[:120]) if req.url.startswith('http') else None)
    tile=(ROOT/'brand/Starlemetry-app.svg').read_text('utf8').encode()
    for name in ('Ship-review','Station-review','Stanton-preview','Starlemetry'):
        pg.goto((ROOT/(name+'.html')).as_uri())
        assert 'Starlemetry' in pg.title()
        expect(pg.get_by_role('img',name='Starlemetry',exact=True)).to_be_visible()
        assert base64.b64decode(pg.locator('link[rel=icon]').get_attribute('href').split(',')[1])==tile
        assert pg.evaluate("""() => {
          const style=getComputedStyle(document.documentElement);
          return ['--cyan','--paper','--gold'].every(key=>
            document.querySelector('.emblem [fill="'+style.getPropertyValue(key).trim()+'"]'));
        }""")
        for width in [1440,1024,981,840,768,660,576,390,320]:
            pg.set_viewport_size({'width':width,'height':844})
            ok=pg.evaluate("""()=>{
              const mark=document.querySelector('.emblem'),word=document.querySelector('.wordmark');
              const entries=[mark,word,...document.querySelectorAll('.head .mono,header.top .right')]
                .map(el=>el.getBoundingClientRect()).filter(r=>r.width>0);
              return entries.every((rect,i)=>rect.x>=0&&rect.right<=innerWidth+1&&(!i||entries[i-1].right<=rect.left+1));
            }""")
            assert ok,(name,width)
        pg.set_viewport_size({'width':1440,'height':900})
    pg.locator('#rehearse').click()
    if pg.locator('#pause').get_attribute('aria-label')=='Pause motion':pg.locator('#pause').click()
    pg.locator('#advance').click()
    expect(pg.locator('body')).to_have_attribute('data-phase','parked')
    expect(pg.locator('#shipPlan')).to_be_visible()
    expect(pg.locator('#healthBar')).to_have_css('background-color','rgb(41, 222, 255)')
    expect(pg.locator('#shieldBar')).to_have_css('background-color','rgb(86, 196, 255)')
    expect(pg.locator('.shieldGlow').first).to_have_css('stroke','rgb(86, 196, 255)')
    assert not errors,errors[:2]
    pg.close()
    print('PASS all four local views, nine header widths, health and shield colors')

if __name__=='__main__':
    icons()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
