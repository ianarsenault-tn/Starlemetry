"""Test ship selection, cache limits and encounter-only holograms on loopback."""
from integration import CHROME, child, bridge_url
from playwright.sync_api import sync_playwright, expect

def check(b):
    p=b.new_page(viewport=dict(width=1440,height=900))
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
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
        expect(p.locator('#hangar a')).to_have_count(0)
        p.keyboard.press('Escape')
        p.goto(url+'#ship/VNCL_Mauler')
        p.reload()
        expect(p.locator('#shipViewer')).to_have_attribute('data-ship','VNCL_Mauler',timeout=15000)
        expect(p.locator('#editShipLayout')).to_be_hidden()
    assert not errors,errors[:3]
    p.close()
    print('PASS loopback selection race, bounded cache, direct links and encounter-only preview')

if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:check(b)
        finally:b.close()
