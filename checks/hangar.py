"""Test resolving, inspecting and swapping a ship in the shipping viewer."""
from integration import load_samples, PROOF, ROOT, CHROME
import json
from playwright.sync_api import sync_playwright,expect

def run(browser):
    pg=browser.new_page(viewport={'width':1440,'height':900})
    pg.set_default_timeout(8000)
    errors=[]
    pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.on('console',lambda c:errors.append(c.text[:250]) if c.type=='error' else None)
    def item(key):return pg.locator('#'+key)
    def click(key):item(key).click()
    def capture(name,w=1440,h=900):
        pg.set_viewport_size(dict(width=w,height=h))
        pg.wait_for_timeout(510)
        pg.screenshot(path=PROOF/(name+'.jpg'),quality=95,type='jpeg')
    def model(code):
        expect(item('shipViewer')).to_have_attribute('data-ship',code)
        expect(item('hullError')).to_be_hidden()
    pg.goto((ROOT/'Starlemetry.html').as_uri()+'#Stanton/Port-Tressler')
    expect(item('space')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
    capture('hangar-atlas')
    checks=pg.evaluate("""() => ({
      classes:fleet.filter(row=>shipIndex.resolve({shipClass:row.id})!==row).map(row=>row.id),
      names:shipIndex.roster.filter(row=>shipIndex.resolve({ship:row.name})?.hull!==row.hull).map(row=>row.name),
      invalid: shipIndex.resolve({shipClass:'unknown',ship:'The Gladius Club'}),
      old:shipIndex.resolve({shipClass:'RSI_Aurora_MR'})?.hull,
      edition:shipIndex.resolve({shipClass:'DRAK_Caterpillar_Boarded_001'})?.hull,
      priority:shipIndex.resolve({shipClass:'DRAK_Corsair',ship:'Anvil Carrack'})?.hull,
      roster:shipIndex.roster.length
    })""")
    print(checks,flush=True)
    assert not checks['classes'] and not checks['names'] and not checks['invalid']
    assert checks['old']=='aurora' and checks['edition']=='caterpillar' and checks['priority']=='corsair'
    audit=json.loads((ROOT/'studio/ship-coverage.json').read_text('utf8'))
    missing=pg.evaluate("""audit=>Object.entries(audit.flightReady).filter(([id,ship])=>{
      const row=shipIndex.resolve({ship});
      return !row||(audit.packs[id]?audit.packs[id]!==row.id:row.matrix!==Number(id));
    })""",audit)
    assert not missing,missing
    click('browseShips');item('shipSearch').fill('DRAK_Cutlass_Black');model('DRAK_Cutlass_Black')
    item('shipSearch').fill('')
    expect(item('shipList').locator('button')).to_have_count(checks['roster'])
    capture('hangar-cutlass')
    click('viewTop');expect(item('viewTop')).to_have_attribute('aria-pressed','true')
    click('viewSide');item('shipViewer').press('ArrowLeft');expect(item('viewSide')).to_have_attribute('aria-pressed','false')
    click('view3d')
    item('shipSearch').fill('unlisted ship')
    expect(item('editShipLayout')).to_be_disabled()
    for code,slug in [('RSI_Constellation_Andromeda_GS','andromeda'),('DRAK_Corsair','corsair'),('AEGS_Avenger_Titan','avenger'),('RSI_Polaris','polaris'),('ANVL_Hornet_F7A_Mk2','hornet')]:
        item('shipSearch').fill(code)
        pg.locator('#shipList button[data-ship="'+code+'"]').click()
        model(code);capture('hangar-'+slug)
    capture('hangar-narrow',390,844)
    assert item('hangar').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1&&d.scrollHeight<=d.clientHeight+1')
    capture('hangar-laptop',1280,720)
    click('editShipLayout')
    expect(item('layoutScope')).to_have_value('ANVL_Hornet_F7A_Mk2')
    expect(item('layoutAction')).to_have_text('Save layout')
    expect(pg.locator('body')).to_have_attribute('data-phase','atlas')
    pg.keyboard.press('Escape')
    click('browseShips')
    model('ANVL_Hornet_F7A_Mk2')
    item('fleetType').select_option('2')
    item('shipSearch').fill('ANVL_Centurion')
    model('ANVL_Centurion')
    click('editShipLayout')
    expect(item('layoutScope')).to_have_value('ANVL_Centurion')
    click('reading-road')
    expect(item('layoutStatus')).to_have_text('Layout saved in this browser')
    pg.keyboard.press('Escape')
    click('browseShips');click('editShipLayout')
    expect(item('layoutScope')).to_have_value('ANVL_Centurion')
    expect(item('pinCount')).to_have_text('1 / 6')
    pg.keyboard.press('Escape')
    load_samples(pg)
    pg.evaluate("demoShip=shipIndex.resolve({shipClass:'ANVL_Hornet_F7A_Mk2'});startSamples();advanceDemo()")
    expect(pg.locator('body')).to_have_attribute('data-phase','parked')
    expect(item('shipPlan')).to_have_attribute('data-ship','ANVL_Hornet_F7A_Mk2')
    expect(item('shipPlan')).to_be_visible()
    capture('hangar-systems')
    click('inspectShip');model('ANVL_Hornet_F7A_Mk2')
    expect(item('editShipLayout')).to_be_hidden()
    capture('hangar-inspect')
    pg.keyboard.press('Escape')
    assert not errors,errors[:4]
    print('PASS class and display-name resolution, search, presets, responsive inspector, layout editing and orientation')
    pg.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(browser)
        finally:browser.close()
