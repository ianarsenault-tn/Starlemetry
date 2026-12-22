"""Check the actual SVG path center against each button, independently of font metrics."""
from playwright.sync_api import expect,sync_playwright
from integration import ROOT,PROOF,CHROME

def run(browser):
    page=browser.new_page(viewport=dict(width=1440,height=900),device_scale_factor=1.25)
    page.set_default_timeout(8000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((ROOT/'Starlemetry.html').as_uri())
    triggers={'flightSettings':'preferences','signal':'connect','diagnose':'diagnostics',
              'browse':'library','browseShips':'hangar','i':'metricPanel','openActions':'actionDeck','openMap':'starMap',
              'v':'mfd','openTouch':'touchDialog','openPilot':'pilotDialog'}
    assert len(triggers)==page.locator('dialog .close').count()
    def aligned(button,both=True):
        dx,dy=button.evaluate("""b=>{
          const a=b.getBoundingClientRect(),p=b.querySelector('svg path').getBoundingClientRect();
          return [(p.left+p.right-a.left-a.right)/2,(p.top+p.bottom-a.top-a.bottom)/2]
        }""")
        assert abs(dy)<=.5 and (not both or abs(dx)<=.5),(dialog,dx,dy)
    for width,height in [(1440,900),(390,844),(844,390)]:
        page.set_viewport_size(dict(width=width,height=height))
        for trigger,dialog in triggers.items():
            if trigger in ('openTouch','openPilot'):
                page.locator('#flightSettings').click()
                page.locator('#tabDevices' if trigger=='openTouch' else '#tabPersonalization').click()
            if trigger in ('i','v'):page.keyboard.press(trigger)
            else:page.locator('#'+trigger).click()
            panel=page.locator('#'+dialog)
            close=panel.locator('.close')
            expect(close).to_be_visible()
            # Wait for opening motion without assuming a fixed duration.
            panel.evaluate("el=>Promise.all(el.getAnimations().filter(a=>a.effect.getTiming().iterations===1).map(a=>a.finished.catch(()=>{})))")
            aligned(close)
            if dialog=='metricPanel':
                speed=panel.locator('[data-key=speed]')
                speed.click()
                chip=panel.locator('button.pinChip').first
                aligned(chip,False)
                chip.click()
                if width==1440:
                    panel.locator('header').screenshot(path=PROOF/'close-header.png')
            close.click()
            expect(panel).to_be_hidden()
            if trigger in ('openTouch','openPilot'):page.keyboard.press('Escape')
    assert not errors,errors
    page.close()
    print('PASS centered vector X and dismissal in all dialogs and pin controls at three sizes')

if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(b)
        finally:b.close()
