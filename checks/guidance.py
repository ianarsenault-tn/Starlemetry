"""Exercise live-only setup help and landing tooltips in an isolated browser."""
from playwright.sync_api import sync_playwright, expect
from integration import load_samples, ROOT, CHROME, PROOF

def check(browser):
    page=browser.new_page(viewport=dict(width=1440,height=900))
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(4000)
    def item(name):return page.locator('#'+name)
    def click(name):item(name).click()
    def shot(name):page.screenshot(path=PROOF/('help-'+name+'.jpg'),type='jpeg',quality=92)
    def fits(node):
        rect=node.bounding_box()
        assert rect and rect['x']>=0 and rect['y']>=0, rect
        assert rect['x']+rect['width']<=page.viewport_size['width']+1,rect
        assert rect['y']+rect['height']<=page.viewport_size['height']+1,rect

    # File mode has no live listener. Feed synthetic SDK-shaped samples directly
    # into the normal receive path and never contact the game or a real launcher.
    page.add_init_script("localStorage.setItem('starlemetry.instruments.v1',JSON.stringify(['server','ping']))")
    page.goto((ROOT/'Starlemetry.html').as_uri()+'#Wala')
    expect(item('space')).to_have_attribute('data-loaded','Models/Wala.glb')
    notice=item('debugNotice')
    tip=item('flightTip')
    expect(notice).to_be_hidden()
    page.evaluate("""()=>{
      if(key)throw Error('Offline checks only');
      pause(true);
      let seq=0;
      window.deliver=performance=>receive({status:'online',seq:String(++seq),game:3,
        places:[{name:'Stanton'},{name:'Wala'}],role:0,performance,
        vitals:{health:1,pulse:61,oxygen:1,core:36.5},surroundings:{temp:21,gravity:1}});
      deliver(null);
    }""")
    expect(item('flightNotice')).to_be_visible()
    expect(item('flightNotice')).to_have_text('Telemetry connected')
    expect(notice).to_be_hidden()
    page.evaluate("deliver({fps:88,server:null,ping:null})")
    expect(notice).to_be_hidden()
    page.evaluate("deliver(null)")
    page.wait_for_timeout(2100)
    page.evaluate("deliver(null)")
    expect(notice).to_be_visible()
    expect(item('flightNotice')).to_be_hidden()
    expect(notice).to_contain_text('Game Telemetry Debug Info')
    expect(item('h2')).to_have_text('—')
    for w,h in [(1440,900),(967,1008),(390,844),(320,670),(844,390)]:
        page.set_viewport_size(dict(width=w,height=h))
        fits(notice)
        if w in (967,390):shot('setup-'+str(w))
    click('dismissDebug')
    page.evaluate("deliver(null)")
    expect(notice).to_be_hidden()
    def hover(selector,text):
        page.locator(selector).hover()
        expect(tip).to_be_visible()
        expect(tip).to_contain_text(text)
        fits(tip)
    hover('[data-metric=server] button','Game Telemetry Debug Info')
    hover('[data-metric=ping] button','Game Telemetry Debug Info')
    page.evaluate("deliver({fps:82,ping:0,server:12.45})")
    expect(item('qf')).to_have_text('0 ms')
    expect(item('h2')).not_to_have_text('—')
    expect(tip).to_be_hidden()
    page.evaluate("performanceNotice({status:'online'},performance.now()-3000);deliver(null)")
    expect(notice).to_be_visible()
    page.evaluate("deliver({fps:80})")
    expect(notice).to_be_hidden()
    page.evaluate("performanceNotice({status:'online',performance:{fps:80}},performance.now()+3000)")
    expect(notice).to_be_hidden()
    click('flightSettings')
    page.evaluate("performanceNotice({status:'online'},performance.now()-3000);deliver(null)")
    expect(notice).to_be_hidden()
    page.keyboard.press('Escape')
    page.evaluate("deliver(null)")
    expect(notice).to_be_visible()
    page.mouse.move(2,2)
    page.evaluate("performanceNotice({status:'online'},performance.now()+17000);deliver(null)")
    expect(notice).to_be_hidden()
    page.evaluate("receive({status:'off'});performanceNotice({status:'online'},performance.now()-3000);deliver(null)")
    expect(notice).to_be_visible()
    page.evaluate("receive({status:'off'})")
    expect(notice).to_be_hidden()
    expect(item('flightNotice')).to_have_text('Telemetry disconnected')
    expect(item('flightNotice')).to_be_visible()
    expect(item('flightNotice')).to_be_hidden(timeout=4500)

    page.set_viewport_size(dict(width=1440,height=900))
    click('flightSettings')
    item('tabFlight').focus()
    page.keyboard.press('Tab')
    expect(item('configureMetrics')).to_be_focused()
    expect(tip).to_contain_text('six readings')
    expect(item('configureMetrics')).to_have_attribute('aria-describedby','flightTip')
    click('tabDisplay')
    hover('label[for=quality]','GPU')
    shot('settings')
    hover('#motionLevel label:has-text("Cinematic")','trails')
    hover('#motionLevel label:has-text("Immersive")','beacons')
    hover('#motionLevel label:has-text("Minimal")','still')
    click('tabFlight')
    hover('label[for=autoFinal]','100 m')
    hover('#voiceType','tones')
    hover('#tryCall','50 m')
    hover('#autoCombat','damage')
    hover('#touchHistory','airborne')
    hover('#sinkLimit','threshold')
    page.keyboard.press('Escape')
    expect(tip).to_be_hidden()
    expect(item('preferences')).to_be_hidden()
    # Tab through controls that scroll into view in a short viewport.
    page.set_viewport_size(dict(width=844,height=390))
    click('flightSettings')
    page.mouse.move(0,0)
    item('tabFlight').focus()
    for _ in range(14):
        page.keyboard.press('Tab')
        expect(tip).to_be_visible()
        if item('historyTitle').evaluate('el=>el===document.activeElement'):break
    expect(item('historyTitle')).to_be_focused()
    expect(tip).to_contain_text('newest first')
    fits(tip)
    page.keyboard.press('Escape')
    page.set_viewport_size(dict(width=1440,height=900))
    load_samples(page);page.evaluate('startSamples()')
    for n in range(11):
        page.evaluate('advanceDemo()')
        if n==8:
            hover('.projection','steady descent')
            hover('.dial','positive')
        if n==9:
            hover('#sinkLabel','chosen limit')
    expect(page.locator('body')).to_have_attribute('data-phase','touchdown')
    expect(notice).to_be_hidden()
    hover('.projection','ground contact')
    hover('#msl','mean sea level')
    hover('#vtol','Vertical takeoff')
    hover('#speed','Overall ship speed')
    hover('.trend .label','stops')
    hover('[data-metric=h2] button','Hydrogen')
    hover('.dial','last airborne')
    shot('touchdown')
    for w,h in [(390,844),(844,390),(1440,900)]:
        page.set_viewport_size(dict(width=w,height=h))
        hover('#landGear','deploying')
        click('flightSettings')
        hover('#touchHistory b','Negative')
        if w==390:shot('history-mobile')
        item('sinkLimit').press('Home')
        expect(page.locator('#touchHistory b')).to_have_class('warn')
        item('sinkLimit').press('End')
        expect(page.locator('#touchHistory b')).to_have_class('ok')
        page.keyboard.press('Escape')
        expect(tip).to_be_hidden()
    assert not errors,errors
    page.close()
    print('PASS missing debug, partial data, live recovery, dismissal, keyboard help and responsive landing tooltips')

if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CHROME,headless=True,
            args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(browser)
        finally:browser.close()
