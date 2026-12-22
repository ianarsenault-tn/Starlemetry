"""Check atmospheric text and quantum target art at the reported display scale."""
from integration import load_samples, ROOT, PROOF, CHROME
from playwright.sync_api import expect, sync_playwright

def check(browser):
    page=browser.new_page(viewport=dict(width=1600,height=900),device_scale_factor=1.6)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((ROOT/'Starlemetry.html').as_uri())
    load_samples(page)
    page.evaluate("""() => {
        pause(true);
        const s=rehearsalSample(0);
        s.mission=null;
        s.places=[{name:'Stanton'},{name:'ArcCorp'},{name:'Wala'}];
        s.surroundings={air:false,temp:-5.7,gravity:.36,pressure:.03};
        s.vitals={pulse:59,health:1,oxygen:1,core:36.5};
        dataFrame(s,0);
    }""")
    expect(page.locator('#space')).to_have_attribute('data-loaded','Models/Wala.glb')
    air=page.locator('.readingSlot[data-metric=air] b')
    expect(air).to_have_text('Unbreathable')
    expect(page.locator('#title')).to_have_text('Wala')
    page.screenshot(path=PROOF/'wala-surface.jpg',type='jpeg',quality=93)
    def fits():
        value=air.evaluate("""el=>({w:el.clientWidth,full:el.scrollWidth,size:getComputedStyle(el).fontSize,
            visible:el.getBoundingClientRect().bottom<=innerHeight+1})""")
        assert value['visible'] and value['full']<=value['w']+1,(page.viewport_size,value)
    fits()
    for position in (0,1,5):
        if position:
            page.keyboard.press('i')
            page.locator('#readingGroups').get_by_text('Vitals',exact=True).click()
            if position==5:page.locator('#resetPins').click()
            for key in ['health','pulse','food','water','core'][:position]+['air']:
                page.locator('.metricChoice[data-key="'+key+'"]').click()
            page.locator('#closeMetrics').click()
        for width,height in [(2560,1440),(1600,900),(1440,900),(1280,720),(1121,768),(1024,768),
                             (844,390),(740,680),(600,380),(390,844),(320,670)]:
            page.set_viewport_size(dict(width=width,height=height))
            fits()
        page.set_viewport_size(dict(width=1440,height=900))
    print('PASS complete atmosphere warning across resolutions and pin placements')
    page.keyboard.press('i')
    page.locator('#resetPins').click()
    page.locator('#closeMetrics').click()
    page.set_viewport_size(dict(width=1600,height=900))
    for t,state in [(1000,3),(1050,4)]:
        page.evaluate("""([t,state])=>{
            const s=rehearsalSample(27);
            s.mission=null;
            s.places=[{name:'Stanton'},{name:'Hurston'}];
            s.qt={...s.qt,state,dest:{name:'Wiley Flats'}};
            dataFrame(s,t);
        }""",[t,state])
        expect(page.locator('#title')).to_have_text('Wiley Flats')
        expect(page.locator('#space')).to_have_attribute('data-loaded','Models/Wala.glb')
        expect(page.locator('#sceneNote')).to_contain_text('Wala')
    page.screenshot(path=PROOF/'wiley-quantum.jpg',type='jpeg',quality=91)
    assert not errors,errors
    page.close()
    print('PASS named surface destination with matching moon in alignment and transit')

if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
