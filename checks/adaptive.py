"""Mobile Flight transitions. Caller owns an isolated simulator and paired context."""
from playwright.sync_api import expect
from integration import PROOF

def cockpit(page,phase,photos=False):
    at=lambda name:page.locator('#mf'+name)
    def view(name):
        page.tap('#mfMode')
        page.tap('#mfOptions input[value="'+name+'"]')
        page.tap('#mfOptions button')
    def bounds(name):
        for w,h in [(390,844),(320,640),(844,390),(667,375),(768,1024),(1024,768)]:
            page.set_viewport_size(dict(width=w,height=h))
            page.wait_for_timeout(420)
            if photos:page.screenshot(path=PROOF/f'{name}-{w}.png')
            overflow=page.evaluate("""()=>[...document.querySelectorAll(
              '#mfMode,#mfLanding b,#mfAltitude,#mfDestination,#mfTransit b,#mfd .mfTop button,#mfAdvisory'
            )].filter(el=>{
              const b=el.getBoundingClientRect();
              return b.height&&(b.top<0||b.bottom>innerHeight+1||b.right>innerWidth+1||b.left<0||el.scrollWidth>el.clientWidth+1)
            }).map(e=>[e.id||e.textContent,Math.round(e.getBoundingClientRect().bottom),e.scrollWidth,e.clientWidth])""")
            assert not overflow,(name,w,h,overflow)
        page.set_viewport_size(dict(width=390,height=844))
    expect(at('ModeLabel')).to_have_text('Auto')
    phase('descent')
    expect(at('Landing')).to_be_visible()
    expect(at('Altitude')).to_have_text('126 m')
    expect(at('Advisory')).to_have_text('Gear up on approach')
    expect(at('Vertical')).to_have_text('-6.5 m/s')
    phase('low')
    expect(at('Advisory')).to_have_text('High descent rate')
    expect(at('Gear')).to_have_text('Down')
    if photos:bounds('landing')
    page.tap('#mfMode')
    page.select_option('#mfOptions select[name=sink]','8')
    page.tap('#mfOptions button')
    expect(at('Advisory')).to_be_hidden()
    phase('landed')
    expect(at('LandingPhase')).to_have_text('Touchdown')
    expect(at('VerticalTitle')).to_have_text('Before contact')
    phase('climb')
    expect(at('Flight')).to_be_visible()
    view('cruise')
    phase('wiley')
    expect(at('ModeLabel')).to_have_text('Cruise')
    expect(at('Transit')).to_be_hidden()
    view('auto')
    expect(at('Destination')).to_have_text('Wiley Flats')
    expect(at('Eta')).to_have_text('01:34')
    expect(at('Vista')).to_have_attribute('data-model','Wala',timeout=20000)
    if photos:bounds('quantum')
    phase('station')
    expect(at('Vista')).to_have_attribute('data-model','Port Tressler',timeout=22000)
    if photos:
        page.wait_for_timeout(520)
        page.screenshot(path=PROOF/'quantum-station.png')
    phase('unknown')
    expect(at('Destination')).to_have_text('Unknown destination')
    expect(at('Vista').locator('canvas')).to_have_count(0)
    phase('parked')
    expect(at('Transit')).to_be_hidden()
    expect(at('Flight')).to_be_visible()
    view('quantum')
    expect(at('Destination')).to_have_text('No active jump')
    view('auto')
    expect(at('Flight')).to_be_visible()
    expect(at('Link')).to_be_hidden()
    print('PASS mobile flight, manual lock, warnings, landing, touchdown and quantum models',flush=True)
