"""Visual and interaction checks for the offline phases, using the production renderer."""
from integration import load_samples, ROOT, PROOF, CHROME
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
    tabs=pg.locator('#preferences [role=tab]')
    expect(tabs).to_have_count(5)
    item('tabFlight').press('End')
    expect(item('tabPersonalization')).to_be_focused()
    item('tabPersonalization').press('ArrowDown')
    expect(item('tabFlight')).to_be_focused()
    for w,h in [(320,670),(844,390),(1440,900)]:
        pg.set_viewport_size(dict(width=w,height=h))
        expect(pg.get_by_role('tablist',name='Settings sections')).to_have_attribute('aria-orientation',
            'horizontal' if w<=700 or h<=520 else 'vertical')
        for i in range(5):
            pg.keyboard.press('ArrowRight')
            tab=tabs.nth((i+1)%5)
            expect(tab).to_be_focused()
            expect(tab).to_have_attribute('aria-selected','true')
            expect(pg.locator('#preferences [role=tabpanel]:visible')).to_have_count(1)
            panel=item(tab.get_attribute('aria-controls'))
            assert panel.evaluate('p=>p.scrollWidth<=p.clientWidth+1 && p.clientHeight>0')
    click('tabDisplay')
    pg.evaluate("""()=>{
      const save=Storage.prototype.setItem;
      try{
        Storage.prototype.setItem=()=>{throw new Error('Storage full')};
        document.getElementById('nightMode').click();
      }finally{Storage.prototype.setItem=save;}
    }""")
    expect(item('preferenceError')).to_contain_text('Could not save')
    expect(item('nightMode')).not_to_be_checked()
    click('tabFlight')
    expect(item('preferenceError')).to_be_visible()
    click('autoFinal')
    expect(item('preferenceError')).to_be_hidden()
    click('autoFinal')
    print('PASS settings keyboard navigation, narrow panes, visible save failure and recovery')
    expect(item('calls')).not_to_be_checked()
    item('sinkLimit').press('ArrowRight')
    expect(item('limitOutput')).to_have_text('4.5 m/s')
    snapshot('settings')
    item('voiceType').select_option('tone')
    click('tryCall')
    item('calls').focus()
    item('calls').press('Space')
    expect(item('calls')).to_be_checked()
    item('calls').press('Space')
    expect(item('calls')).not_to_be_checked()
    pg.keyboard.press('Escape')
    load_samples(pg);pg.evaluate('startSamples()')
    phase('surface');snapshot('foot')
    for pos,expected in enumerate(['parked','takeoff','cruise','combat','align','quantum','arrival','approach','approach','approach','touchdown']):
        pg.evaluate('advanceDemo()')
        phase(expected)
        if expected in ('takeoff','cruise'):
            expect(item('combatStrip')).to_be_visible()
            readout=item('combatStrip').locator('.cpMiniRead')
            expect(readout).to_have_text('Shields 100% · Ready 0 / 4' if expected=='takeoff' else 'Ready 0 / 4')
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
    pg.evaluate('choose(selected)')
    phase('atlas')
    assert not errors,errors
    print('PASS flight phases, callout defaults, adjustable limit, touchdown log and responsive previews')
    pg.close()

if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
