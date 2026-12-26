"""Run against the built dashboard, with the offline assets and isolated flight samples."""
from integration import ROOT, CHROME, PROOF, load_samples
from playwright.sync_api import sync_playwright, expect


def run(browser):
    pg=browser.new_page(viewport=dict(width=1440,height=900))
    pg.set_default_timeout(15000)
    errors=[]
    pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.on('request',lambda req:errors.append(req.url) if req.url.startswith('http') else None)
    pg.goto((ROOT/'Starlemetry.html').as_uri()+'#Stanton/Port-Tressler')
    def elem(name):return pg.locator('#'+name)
    def loaded(name):
        expect(elem('mapOverlay')).to_have_attribute('data-loaded',name,timeout=15000)
        expect(elem('mapNotice')).to_be_empty()
    def choose(name):
        elem('mapSearch').fill(name)
        elem('mapSearch').press('Enter')
        expect(elem('mapTitle')).to_have_text(name)
    def tab(name):
        elem('mapFilters').get_by_text(name,exact=True).click()
    def fits(width,height):
        pg.set_viewport_size(dict(width=width,height=height))
        pg.wait_for_timeout(120)
        assert pg.evaluate("""()=>['starMap','mapStage','mapResults','mapPin','mapClear','mapTrail','mapPois','mapInfo'].every(id=>{
          const el=$(id),box=el.getBoundingClientRect();
          return el.hidden||(box.left>=-1&&box.right<=innerWidth+1&&box.top>=-1&&box.bottom<=innerHeight+1)
        })"""),(width,height)
    expect(elem('space')).to_have_attribute('data-loaded','Models/Stanton/Port-Tressler.glb')
    counts=pg.evaluate("""()=>{
      const {models,all,systems}=mapDirectory(catalog,index);
      const count=t=>all.filter(n=>n.type===t).length;
      return {models:models.size,worlds:count('world'),sites:count('site'),mapped:all.filter(n=>n.coords).length,
        facilities:count('facility'),markers:count('marker'),stations:all.filter(n=>n.parent?.type==='point').length,
        valid:all.every(n=>{while(n.parent)n=n.parent;return systems.get(n.name)===n}),
        described:all.filter(n=>['site','facility'].includes(n.type)).every(n=>poiInfo(n).length>15),
        placed:all.filter(n=>n.coords).every(n=>n.parent.mapped.includes(n)&&n.parent.asset.coordinates[n.name]===n.coords&&n.parent.asset.radiusKm>0)}
    }""")
    print('Map inventory',counts,flush=True)
    assert counts['models']==237 and counts['valid'] and counts['worlds']==32
    assert counts['mapped']==489 and counts['facilities']==60 and counts['markers']==31*6
    assert counts['described'] and counts['placed']
    assert counts['stations']==27 and counts['sites']>=527
    load_samples(pg)
    pg.keyboard.press('m')
    loaded('Stanton')
    expect(elem('mapHere')).to_be_disabled()
    # Verify projection and hit testing independently of the directory.
    pg.wait_for_timeout(700)
    hud=elem('mapOverlay')
    w,h=hud.evaluate('e=>[e.clientWidth,e.clientHeight]')
    pg.mouse.move(hud.bounding_box()['x']+w/2,hud.bounding_box()['y']+h/2)
    pg.mouse.down()
    pg.mouse.move(hud.bounding_box()['x']+w*.6,hud.bounding_box()['y']+h*.7,steps=6)
    pg.mouse.up()
    elem('mapPlus').click()
    elem('mapReset').click()
    pg.wait_for_timeout(250)
    import math
    r=min(w*.406,h*.54)
    factor=1/(1-r*math.sin(.38)*math.cos(.77)/max(w,h)*.38)
    hud.click(position=dict(x=w*.5+r*math.cos(.38)*factor,y=h*.475+r*math.sin(.38)*math.sin(.77)*factor))
    loaded('Models/microTech.glb')
    tab('Lagrange')
    expect(pg.locator('.mapItem')).to_have_count(5)
    pg.locator('.mapItem').first.click()
    expect(elem('mapTitle')).to_have_text('MIC-L1')
    pg.locator('.mapItem').first.click()
    expect(elem('mapTitle')).to_contain_text('Shallow Frontier')
    for city in ['New Babbage','Lorville','Orison','Area18']:
        elem('mapSearch').fill(city)
        expect(pg.locator('.mapItem strong').first).to_have_text(city)
    elem('mapSearch').press('Enter')
    expect(elem('mapTitle')).to_have_text('Area18')
    expect(elem('mapKind')).to_contain_text('ArcCorp')
    expect(pg.locator('.mapItem[aria-current=true]')).to_have_attribute('data-category','City district')
    expect(pg.locator('.mapItem[aria-current=true] i svg')).to_be_visible()
    loaded('Models/ArcCorp.glb')
    expect(elem('mapInfo')).to_contain_text('Cityflight')
    expect(elem('mapCoverage')).to_have_text('7 of 11 mapped')
    expect(elem('mapMineables')).to_have_attribute('aria-checked','false')
    expect(elem('mapMinerals')).to_be_hidden()
    elem('mapMineables').click()
    expect(elem('mapMinerals')).to_contain_text('No local reports')
    expect(elem('mapMinerals').get_by_role('button')).to_have_text(['Lyria','Wala'])
    expect(elem('mapInfo')).to_contain_text('Cityflight')
    elem('mapMineables').click()
    expect(elem('mapPois')).to_have_attribute('aria-checked','true')
    pg.evaluate("""()=>{
      const c=$('mapOverlay').getContext('2d'), clear=c.clearRect.bind(c), text=c.fillText.bind(c);
      window.labels={};
      c.clearRect=(...a)=>{labels={};return clear(...a)};
      c.fillText=(s,x,y,...a)=>{labels[s]={x:x+7,y};return text(s,x,y,...a)};
    }""")
    pg.wait_for_function("labels.Area18")
    pg.wait_for_timeout(950)
    elem('mapPin').click()
    expect(elem('mapPlanName')).to_contain_text('Area18')
    pg.screenshot(path=PROOF/'poi-arccorp.jpg',type='jpeg',quality=90)
    hud.click(position=pg.evaluate('labels.Area06'))
    expect(elem('mapTitle')).to_have_text('Area06')
    expect(elem('mapInfo')).to_contain_text('commercial district')
    elem('mapWaypoint').click()
    elem('mapPois').click()
    pg.wait_for_function("!Object.keys(labels).length")
    expect(elem('mapTitle')).to_have_text('Area18')
    expect(elem('mapPlanName')).to_contain_text('Area18')
    expect(elem('mapInfo')).to_be_visible()
    expect(elem('mapPois')).to_have_attribute('aria-checked','false')
    choose('Wala')
    expect(elem('mapPois')).to_have_attribute('aria-checked','false')
    expect(elem('mapCoverage')).to_have_text('35 of 35 mapped')
    elem('mapPois').click()
    choose('MT SecurityCenter 4HJ-LVE-A')
    expect(elem('mapKind')).to_contain_text('microTech')
    expect(elem('mapKind')).to_contain_text('86.46° E')
    choose('MT SecurityCenter 6EE-GVH-9')
    expect(elem('mapKind')).to_contain_text('Calliope')
    choose('DefenseCon')
    expect(elem('mapKind')).to_contain_text('Area only')
    expect(elem('mapInfo')).to_contain_text('exhibition')
    choose('Port Tressler')
    loaded('Models/Stanton/Port-Tressler.glb')
    pg.locator('.mapItem').filter(has_text='Port Tressler Clinic').click()
    expect(elem('mapKind')).to_contain_text('Interior')
    expect(elem('mapPois')).to_be_hidden()
    expect(elem('mapInfo')).to_contain_text('Medical facility')
    expect(elem('mapMineables')).to_be_hidden()
    elem('mapPin').click()
    expect(elem('mapPlanName')).to_contain_text('Port Tressler Clinic')
    choose('Wiley Flats')
    loaded('Models/Wala.glb')
    expect(elem('mapKind')).to_contain_text('32° S')
    expect(elem('mapInfo')).to_contain_text('outpost on Wala')
    pg.wait_for_timeout(1100)
    pg.screenshot(path=PROOF/'poi-wala.jpg',type='jpeg',quality=90)
    expect(elem('mapMineCount')).to_have_text('8 materials')
    elem('mapMineables').click()
    report=elem('mapMinerals')
    expect(report).to_be_visible()
    expect(report.locator('div').first).to_contain_text('Wala')
    expect(report.locator('.mineMethod')).to_have_text(['Mining ship','Ground vehicle','Hand tool'])
    expect(report.locator('div > span')).to_have_text([
        'Copper · Laranite · Quantainium · Tungsten','Beradom · Feynmaline · Glacosite','Janalite'])
    elem('mapPois').click()
    expect(elem('mapPois')).to_have_attribute('aria-checked','false')
    expect(report).to_be_visible()
    expect(elem('mapInfo')).to_contain_text('outpost on Wala')
    expect(elem('mapPlanName')).to_contain_text('Port Tressler Clinic')
    elem('mapPois').click()
    pg.screenshot(path=PROOF/'mineables-wala.png')
    elem('mapMineables').click()
    expect(report).to_be_hidden()
    expect(elem('mapPois')).to_have_attribute('aria-checked','true')
    fits(390,844)
    pg.screenshot(path=PROOF/'poi-phone.jpg',type='jpeg',quality=92)
    fits(1440,900)
    tab('Markers')
    expect(pg.locator('.mapItem')).to_have_count(6)
    pg.locator('.mapItem').last.click()
    expect(elem('mapTitle')).to_have_text('OM-6')
    tab('Lagrange')
    expect(elem('mapPois')).to_be_hidden()
    pg.locator('.mapItem').last.click()
    expect(elem('mapKind')).to_contain_text('Reference only')
    expect(elem('mapPin')).to_be_hidden()
    pg.keyboard.press('Escape')
    expect(pg.locator('body > #space')).to_be_visible()
    assert pg.evaluate("wanted.name==='Port Tressler'&&engine.gl.getError()===0")
    # Deliberately move the cockpit to another model while the map is active.
    pg.evaluate("""()=>{const s=rehearsalSample(27);
      s.places=[{name:'Stanton'},{name:'ArcCorp'},{name:'Wala'},{name:'Wiley Flats'}];
      s.qt.dest={name:'New Babbage'};dataFrame(s,27000)}""")
    elem('openMap').click()
    elem('mapHere').click()
    loaded('Models/Wala.glb')
    expect(elem('mapTitle')).to_have_text('Wiley Flats')
    expect(elem('mapTarget')).to_have_text('New Babbage')
    for size in [(1440,900),(1024,768),(844,390),(390,844),(320,640)]:fits(*size)
    elem('mapJump').click()
    loaded('Models/microTech.glb')
    expect(elem('mapTitle')).to_have_text('New Babbage')
    elem('mapWaypoint').click()
    loaded('Models/Stanton/Port-Tressler.glb')
    elem('mapClear').click()
    expect(elem('mapWaypoint')).to_be_disabled()
    pg.evaluate("dataFrame({status:'stale'},29500)")
    expect(elem('mapHere')).to_be_disabled()
    expect(elem('mapJump')).to_be_hidden()
    pg.emulate_media(reduced_motion='reduce')
    elem('mapSystems').get_by_text('Pyro').click()
    loaded('Pyro')
    choose('Pyro IV')
    expect(elem('mapTrail')).to_contain_text('Pyro V')
    choose('Bueno Ravine')
    loaded('Models/Bloom.glb')
    elem('mapSystems').get_by_text('Nyx').click()
    loaded('Nyx')
    choose('Levski')
    loaded('Models/Nyx/Levski.glb')
    choose('Grand Barter Bazaar')
    expect(elem('mapInfo')).to_contain_text('Sublevel 02')
    expect(elem('mapKind')).to_contain_text('Interior')
    choose('Ore Refinery')
    expect(elem('mapInfo')).to_contain_text('Sublevel 03')
    assert pg.evaluate('''()=>{
      const d=mapDirectory(catalog,index),a=miningIndex(d);
      return a.length===30&&a.every(r=>r.target.system===r.system&&
        (r.region==='Belt'?r.target.type==='system':r.target.name===r.name&&!r.target.coords))&&
        d.all.filter(n=>n.type==='facility'&&n.parent.name==='Levski'&&namedNote(n)&&!n.coords).length===11;
    }''')
    elem('mineOpen').click()
    expect(elem('mineCount')).to_have_text('30 areas')
    elem('mineSearch').fill('lindinium')
    elem('mineList').get_by_text('Glaciem Ring').click()
    expect(elem('mapTitle')).to_have_text('Nyx system')
    expect(elem('mapInfo')).to_contain_text('Glaciem Ring')
    expect(elem('mapPin')).to_be_hidden()
    elem('mineOpen').click()
    elem('mineSearch').fill('Hadani')
    elem('mineGear').select_option('Vehicle')
    expect(elem('mineShow')).to_be_disabled()
    elem('mineGear').select_option('Hand')
    elem('mineList').get_by_text('Aberdeen').click()
    expect(elem('mapTitle')).to_have_text('Aberdeen')
    expect(elem('mapMinerals').locator('mark')).to_have_text('Hadanite')
    elem('mineOpen').click()
    elem('mineSearch').press('m')
    expect(elem('mineDialog')).to_be_visible()
    elem('mineClose').click()
    expect(elem('mapMinerals').locator('mark')).to_have_text('Hadanite')
    elem('mineOpen').click()
    elem('mineOff').click()
    expect(elem('mapInfo')).to_be_hidden()
    expect(report).to_be_hidden()
    choose('Wiley Flats')
    elem('mineOpen').click()
    elem('mineSearch').fill('Laranite')
    elem('mineShow').click()
    expect(elem('mapMineables')).to_have_attribute('aria-checked','true')
    expect(elem('mapTitle')).to_have_text('Wiley Flats')
    expect(report.locator('mark')).to_have_text('Laranite')
    choose('ArcCorp Mining Area 045')
    expect(report.locator('mark')).to_have_text('Laranite')
    expect(elem('mapInfo')).to_be_visible()
    choose('ArcCorp')
    expect(report.locator('mark')).to_have_count(0)
    report.get_by_role('button',name='Lyria').click()
    expect(elem('mapTitle')).to_have_text('Lyria')
    expect(report.locator('mark')).to_have_text('Laranite')
    expect(report).to_contain_text('Iron')
    elem('mineOpen').click()
    elem('mineOff').click()
    expect(report).to_be_hidden()
    # Exercise repeated searches and dismissal. Closed sheets must release their rows.
    assert pg.evaluate('''async()=>{
      const input=$('mineSearch'),list=$('mineList'),panel=$('mineDialog');
      for(let i=0;i<16;i++){
        $('mineOpen').click();
        if(list.childElementCount!==30||input.value)return false;
        input.value='gold';
        input.dispatchEvent(new Event('input',{bubbles:true}));
        if(list.childElementCount!==11)return false;
        const done=new Promise(resolve=>panel.addEventListener('close',resolve,{once:true}));
        $('mineClose').click();await done;
        if(list.childElementCount)return false;
      }
      return document.querySelectorAll('#mineDialog').length===1;
    }''')
    expect(pg.locator('.mapFade')).to_have_count(0)
    pg.keyboard.press('m')
    expect(pg.locator('body > #space')).to_be_visible()
    assert pg.evaluate("engine.gl.getError()===0")
    assert not errors,errors
    pg.close()
    print('PASS map hierarchy, model switching, orbit picking, POIs, personal navigation, telemetry, narrow displays and motion')


if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        try:run(b)
        finally:b.close()
