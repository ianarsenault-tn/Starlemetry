"""Test the actual touch MFD with scripted frames, without a network or game."""
from playwright.sync_api import sync_playwright, expect
from integration import CHROME, ROOT, PROOF


def mount(page):
    def read(name):
        return (ROOT/'studio'/name).read_text('utf8')
    page.set_content('<body class="touchMfd">'+read('mfd.html')+'</body>')
    for css in ['mfd.css','mfd.combat.css','mfd.icons.css','mfd.display.css','mfd.workspace.css','switcher.css']:
        page.add_style_tag(content=read(css))
    for js in ['action-info.js','mfd.icons.js','mfd.combat.js','switcher.js','mfd.workspace.js','mfd.js']:
        page.add_script_tag(content=read(js))
    page.evaluate("""async () => {
      window.calls=[];
      window.result='accepted';
      window.fetch=async (url,opts)=>{
        if(url==='/api/actions/trigger')calls.push(JSON.parse(opts.body).name);
        const data=url==='/api/mfd'?{}:url==='/api/actions/trigger'?{status:result}:
          {status:'ready',ticket:url.endsWith('/list')?'test':null,actions:layoutActions};
        return new Response(JSON.stringify(data));
      };
      const mfd=setupMfd({remote:true,simulator:true,token:'fixture'});
      const frame={seq:0,status:'online',game:3,role:1,seated:true,locomotion:3,shipClass:'ANVL_Carrack',
        ship:'Anvil Carrack',vehicleType:1,
        flight:{heading:277,speed:91,radar:860,vsi:-.1,h2:.8,qfuel:.72,gear:1,limiter:false},
        systems:{shield:.72,health:.89,lights:false,doors:1,locks:1}};
      window.feed=(patch={})=>{
        Object.assign(frame.flight,patch.flight);
        Object.assign(frame.systems,patch.systems);
        mfd.observe({...frame,status:patch.status||'online',seq:++frame.seq});
      };
      feed();
      await mfd.open();
      window.poll=setInterval(feed,100);
    }""")
    expect(page.locator('#mfLink')).to_have_text('Link simulator')
    page.tap('#mfLink')
    expect(page.locator('#mfBadge')).to_have_text('Simulator')


def run(browser):
    page=browser.new_page(viewport={'width':390,'height':844},has_touch=True)
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.set_default_timeout(3000)
    mount(page)
    keys=page.locator('#mfGrid button')
    ping,gear,lamp,dock,lock,door=[keys.nth(i) for i in range(6)]
    assert len(set(keys.evaluate_all('items=>items.map(b=>b.dataset.glyph)')))==12
    def change(**patch):
        page.evaluate('patch=>feed(patch)',patch)
        page.wait_for_timeout(175)
    def pose(key,value):
        expect(key).to_have_attribute('data-reading',value)
    def glow(key):
        return key.locator('svg').evaluate("svg=>getComputedStyle(svg).filter!='none'")
    def motion(part):
        return part.evaluate('node=>node.getAnimations({subtree:true}).length')
    pose(gear,'Up')
    pose(lamp,'Off')
    assert not glow(lamp)
    gear.tap()
    expect(page.locator('#mfMessage')).to_contain_text('Accepted')
    # Acceptance by itself must never change the instrument reading.
    pose(gear,'Up')
    for state,label in [(2,'Deploying'),(3,'Down'),(4,'Retracting'),(1,'Up')]:
        if state==4:
            gear.tap()
        change(flight={'gear':state})
        pose(gear,label)
        if state in (2,4):
            expect(gear).to_be_disabled()
            assert motion(gear.locator('.mfStrut'))
        else:
            expect(gear).to_be_enabled()
    assert page.evaluate('calls')==['v_toggle_landing_system']*2
    page.evaluate("result='filtered'")
    lamp.tap()
    expect(page.locator('#mfMessage')).to_have_attribute('data-tone','error')
    assert not glow(lamp) and not motion(lamp.locator('svg'))
    page.evaluate("result='accepted'")
    lamp.tap()
    expect(page.locator('#mfMessage')).to_contain_text('Accepted')
    assert not glow(lamp)
    change(systems={'lights':True,'locks':2,'doors':2})
    pose(lamp,'On')
    pose(lock,'Locked')
    pose(door,'Closed')
    assert glow(lamp) and motion(lock.locator('.mfShackle')) and motion(door.locator('.mfLeft'))
    page.screenshot(path=PROOF/'mfd-lamps-on.png')
    change(systems={'lights':False})
    assert not glow(lamp)
    # Capture animation start even if Playwright returns after the short sweep.
    ping.locator('.mfRotor').evaluate("""node=>{
      window.pingMoved=false;
      const deadline=performance.now()+3000;
      requestAnimationFrame(function sample(){
        if(node.getAnimations().length)window.pingMoved=true;
        else if(performance.now()<deadline)requestAnimationFrame(sample);
      });
    }""")
    ping.tap()
    page.wait_for_function('window.pingMoved')
    page.emulate_media(reduced_motion='reduce')
    change(flight={'gear':3},systems={'lights':True})
    pose(gear,'Down')
    assert glow(lamp) and not motion(gear.locator('svg')) and not motion(ping.locator('svg'))
    dock.tap()
    expect(page.locator('#mfMessage')).to_contain_text('Accepted')
    assert not motion(dock.locator('svg'))
    page.emulate_media(reduced_motion='no-preference')
    for mode in ('minimal','paused'):
        page.evaluate("""mode=>{
          document.body.classList.toggle('motionPaused',mode==='paused');
          document.body.dataset.motion=mode;
        }""",mode)
        page.evaluate("mfdIcons.acknowledge(document.querySelector('[data-glyph=ping]'))")
        assert not motion(ping.locator('svg'))
    page.evaluate("""()=>{
      document.body.dataset.motion='immersive';
      document.body.classList.remove('motionPaused');
      clearInterval(poll);
      feed({status:'lost'});
    }""")
    expect(gear).to_be_disabled()
    assert not glow(lamp) and gear.get_attribute('data-reading') is None
    # Exercise all stock assignments, including those outside the default grid.
    result=page.evaluate("""()=>{
      const b=document.querySelector('.mfKey'),svg=b.querySelector('svg'),icons=new Set();
      for(const name of Object.keys(actionHints)){
        mfdIcons.bind(b,describeAction({name}));
        icons.add(svg.innerHTML);
        mfdIcons.acknowledge(b);
        if(!svg.getAnimations({subtree:true}).length)throw Error('Missing cue for '+name);
        mfdIcons.cancel();
      }
      mfdIcons.bind(b,describeAction({name:'new_action<test>'}));
      if(svg.querySelector('test')||!svg.querySelector('.mfOther'))throw Error('Unsafe fallback');
      return [icons.size,Object.keys(actionHints).length];
    }""")
    assert result[0]==result[1],result
    assert not errors,errors
    print('PASS',result[0],'distinct controls, gear travel, lamp, lock, doors, rejection, offline and motion preferences')
    page.context.close()


if __name__=='__main__':
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=CHROME,headless=True)
        run(browser)
        browser.close()
