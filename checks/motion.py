"""Check the shipped motion settings, local model layers and event-driven overlays."""
import json
from integration import load_samples, ROOT, PROOF, CHROME
from playwright.sync_api import sync_playwright,expect

def layers():
    html=(ROOT/'Starlemetry.html').read_text('utf8')
    entries=json.JSONDecoder().raw_decode(html.split('const catalog=',1)[1])[0]
    bodies=[e for e in entries if not e.get('style')]
    assert len(bodies)==32
    for e in bodies:
        with (ROOT/e['file']).open('rb') as f:
            head=f.read(20)
            doc=json.loads(f.read(int.from_bytes(head[12:16],'little')))
        cloudy=e['cloudLayer']
        assert cloudy==(e['atmosphere'] in ('thin','weather'))
        assert cloudy==any(i['name']=='Clouds' for i in doc['images']),e['name']
        assert len(doc['nodes'])==len(doc['meshes'])==len(doc['animations'][0]['channels'])==1+cloudy
    assert {e['name'] for e in bodies if not e['cloudLayer']}=={'Adir','Delamar'}
    print('PASS atmospheric profiles, geometry, textures and animation tracks for all 32 bodies')

def check(browser):
    page=browser.new_page(viewport=dict(width=1350,height=810))
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(7500)
    page.goto((ROOT/'Starlemetry.html').as_uri())
    item=lambda k:page.locator('#'+k)
    body=page.locator('body')
    def loaded(name):
        expect(item('space')).to_have_attribute('data-loaded','Models/'+name+'.glb')
    def shot(name):
        page.screenshot(path=PROOF/('motion-'+name+'.jpg'),type='jpeg',quality=94)
    def level(value):
        item('flightSettings').click()
        item('tabDisplay').click()
        item('motionLevel').get_by_text(value,exact=True).click()
        page.keyboard.press('Escape')
        expect(body).to_have_attribute('data-motion',value.lower())
    def select(name):
        page.evaluate("name=>choose(catalog.find(row=>row.name===name))",name)
        loaded(name)
    loaded('microTech')
    expect(body).to_have_attribute('data-motion','immersive')
    level('Minimal')
    before=page.evaluate('angle')
    page.wait_for_timeout(180)
    assert page.evaluate('angle')==before
    for name in ['Delamar','Adir']:
        select(name)
        assert page.evaluate("camera().clouds===0 && model.geo.length===1 && !model.images.Clouds")
        expect(item('cloud')).to_be_hidden()
        expect(item('cloud')).to_be_disabled()
        shot(name)
        item('fly').click()
        assert page.evaluate("camera().clouds===0")
        item('exit').click()
    select('microTech')
    expect(item('cloud')).to_have_attribute('aria-pressed','true')
    item('cloud').click()
    assert page.evaluate('camera().clouds===0')
    select('Adir');select('microTech')
    expect(item('cloud')).to_have_attribute('aria-pressed','false')
    item('cloud').click()
    assert page.evaluate('camera().clouds===1 && model.geo.length===2')
    level('Cinematic')
    page.emulate_media(reduced_motion='reduce')
    expect(body).to_have_attribute('data-motion','minimal')
    for radio in item('motionLevel').locator('input').all():
        expect(radio).to_be_disabled()
    page.emulate_media(reduced_motion='no-preference')
    expect(body).to_have_attribute('data-motion','cinematic')
    load_samples(page)
    page.evaluate("demoShip=shipIndex.resolve({shipClass:'RSI_Polaris'});void 0")
    page.evaluate('startSamples(true)')
    assert page.evaluate("body.classList.contains('instrumentBoot')")
    item('pause').click()
    expect(item('shieldFX')).to_be_hidden()
    item('pause').click()
    page.evaluate('advanceDemo()')
    expect(item('shipPlan')).to_have_attribute('data-ship','RSI_Polaris')
    expect(item('shieldFX')).to_have_attribute('data-scan','')
    page.wait_for_function('simTime>4.96')
    shot('hologram')
    page.evaluate('advanceDemo()')
    page.evaluate('advanceDemo()')
    page.evaluate('advanceDemo()')
    expect(item('missileFrame')).to_be_visible()
    page.wait_for_function('simTime>18.02')
    expect(item('shieldFX')).to_be_visible()
    assert page.evaluate("getComputedStyle($('power-shields').parentElement,'::before').animationName==='faultLine'")
    shot('shield')
    page.wait_for_function('simTime>19.35')
    expect(item('shieldFX')).to_be_visible()
    page.evaluate('advanceDemo()')
    loaded('microTech')
    expect(item('missileFrame')).to_be_hidden()
    expect(item('shieldFX')).to_be_hidden()
    expect(item('sceneFX')).to_be_visible()
    page.wait_for_function('simTime>22.4')
    shot('alignment')
    page.evaluate('advanceDemo()')
    page.wait_for_function('simTime>26.2')
    item('pause').click()
    shot('jump')
    stamp=page.evaluate('clock')
    page.wait_for_timeout(140)
    assert page.evaluate('clock')==stamp
    level('Minimal')
    expect(item('sceneFX')).to_be_hidden()
    expect(item('trip')).to_be_visible()
    level('Immersive')
    item('pause').click()
    page.evaluate('advanceDemo()')
    expect(body).to_have_attribute('data-phase','arrival')
    page.wait_for_function('simTime>35.7')
    shot('arrival')
    page.evaluate('advanceDemo()')
    expect(body).to_have_attribute('data-atmospheric','')
    page.wait_for_function('simTime>39.8')
    shot('entry')
    page.evaluate('advanceDemo()');page.evaluate('advanceDemo()')
    expect(item('approachFX')).to_be_visible()
    expect(item('sceneFX')).to_be_hidden()
    page.wait_for_function('simTime>64.18')
    shot('landing')
    expect(body).to_have_attribute('data-phase','touchdown')
    page.wait_for_function('simTime===66')
    shot('contact')
    # Contact preserves the actual final airborne sample, even at low frame rates.
    assert -1.4<=float(item('vsi').text_content())<=-1.2
    page.evaluate('choose(selected)')
    expect(item('approachFX')).to_be_hidden()
    expect(item('sceneFX')).to_be_hidden()
    # Deliberately feed contradictory density for a dry destination and check
    # the instrument still displays the reading even though art is suppressed.
    for name in ['Delamar','Adir','microTech']:
        select(name)
        page.evaluate("""name=>{
          const s=rehearsalSample(40);
          s.flight.density=name==='microTech'?0:.88;
          dataFrame(s,40000);
        }""",name)
        expect(body).to_have_attribute('data-phase','approach')
        expect(item('sceneFX')).to_be_hidden()
        assert page.evaluate('camera().clouds')==(name=='microTech')
    page.evaluate('choose(selected)')
    for width in [320,390,844,1280,1920]:
        page.set_viewport_size(dict(width=width,height=844 if width<1280 else 900))
        item('flightSettings').click()
        assert item('preferences').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1')
        page.keyboard.press('Escape')
    assert not errors,errors
    page.close()
    print('PASS live renderer, pause, settings, reduced motion, atmosphere gates, hologram, combat, quantum, arrival and landing')

if __name__=='__main__':
    layers()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(browser)
        finally:browser.close()
