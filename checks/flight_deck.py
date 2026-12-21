"""Visual and interaction checks for the offline phases, using the production renderer."""
from integration import ROOT, PROOF, CHROME
from playwright.sync_api import sync_playwright, expect

def check(browser):
    pg=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.set_default_timeout(6000)
    pg.goto((ROOT/'Starlemetry.html').as_uri()+'#Stanton/Port-Tressler')
    def item(name):return pg.locator('#'+name)
    def click(name):item(name).click()
    def phase(name):
        expect(pg.locator('body')).to_have_attribute('data-phase',name,timeout=2500)
    def snapshot(name,w=1440,h=900):
        pg.set_viewport_size(dict(width=w,height=h))
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(PROOF/('deck-'+name+'.jpg')),quality=93,type='jpeg')
    expect(item('space')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
    click('flightSettings')
    expect(item('calls')).not_to_be_checked()
    item('sinkLimit').press('ArrowRight')
    expect(item('limitOutput')).to_have_text('4.5 m/s')
    snapshot('settings')
    item('voiceType').select_option('tone')
    click('tryCall')
    item('calls').check()
    item('calls').uncheck()
    pg.keyboard.press('Escape')
    click('rehearse')
    if item('pause').get_attribute('aria-label')=='Pause motion':click('pause')
    phase('surface');snapshot('foot')
    for pos,expected in enumerate(['parked','takeoff','cruise','combat','align','quantum','arrival','approach','approach','approach','touchdown']):
        click('advance')
        phase(expected)
        if expected in ('cruise','arrival','takeoff','parked'):snapshot(expected)
        if expected=='combat':
            snapshot('combat')
            snapshot('combat-narrow',390,844)
            snapshot('combat-laptop',1280,720)
            pg.set_viewport_size({'width':1440,'height':900})
        if pos==8:
            assert len(item('curve').get_attribute('d'))>300
            expect(item('projection')).to_have_text('5.9 s')
            snapshot('landing')
            snapshot('landing-narrow',390,844)
            snapshot('landing-wide',2100,900)
            snapshot('landing-laptop',1280,720)
            pg.set_viewport_size({'width':1440,'height':900})
        if pos==9:snapshot('final')
    expect(item('trigger')).to_have_text('Last airborne sample')
    snapshot('touchdown')
    click('flightSettings')
    expect(item('touchHistory')).to_contain_text('Port Tressler')
    pg.keyboard.press('Escape')
    click('pause')
    phase('surface')
    click('stop')
    phase('atlas')
    assert not errors,errors
    print('PASS complete rehearsal, callout defaults, adjustable limit, touchdown log and responsive previews')
    pg.close()

if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
