"""Regression checks for texture ownership and telemetry-driven instrument work."""
from playwright.sync_api import sync_playwright
from integration import ROOT, CHROME, load_samples


def check(browser):
    page = browser.new_page(viewport={'width': 1280, 'height': 720})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto((ROOT / 'Starlemetry.html').as_uri() + '#microTech')
    page.locator('#space[data-loaded]').wait_for()
    page.evaluate('pause(true)')
    load_samples(page)
    page.evaluate("""async () => {
      const gl=engine.gl;
      const destination=name=>catalog.find(e=>e.name===name);
      const planet=destination('microTech'), port=destination('Port Tressler');
      await loadScene(planet);
      const first=model;
      if(!first.images.Clouds || !first.images.Cities || !first.images.Roughness)
        throw Error('Lost variable textures');
      await loadScene(port);
      if(!model.mesh || orbit?.model!==first)throw Error('Reloaded orbital background');
      engine.draw(model,camera());
      await loadScene(planet);
      if(model!==first || orbit || !gl.isTexture(first.images.Albedo))throw Error('Lost parent on return');
      await loadScene(destination('Wala'));
      if(gl.isTexture(first.images.Albedo))throw Error('Old globe retained');
      if(!model.noCities || model.images.Cities || model.flatRoughness!==237/255 || model.images.Roughness)
        throw Error('Uniform textures were uploaded');
      engine.draw(model,camera());
      if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL draw failed');

      // Cancel during the second decode, after the first texture was uploaded.
      const ctrl=new AbortController(), bytes=await binary(planet.file,ctrl.signal);
      const decode=window.createImageBitmap, create=gl.createTexture, buffer=gl.createBuffer;
      const pending=[],buffers=[];
      let count=0;
      try{
        gl.createTexture=()=>{const t=create.call(gl);pending.push(t);return t;};
        gl.createBuffer=()=>{const b=buffer.call(gl);buffers.push(b);return b;};
        window.createImageBitmap=async (...args)=>{
          const bitmap=await decode(...args);
          if(++count===2)ctrl.abort();
          return bitmap;
        };
        await engine.readModel(bytes,ctrl.signal);
        throw Error('Aborted decode was accepted');
      }catch(error){
        if(error.name!=='AbortError')throw error;
      }finally{
        window.createImageBitmap=decode; gl.createTexture=create; gl.createBuffer=buffer;
      }
      if(pending.length!==1 || pending.some(t=>gl.isTexture(t)) ||
         !buffers.length || buffers.some(b=>gl.isBuffer(b)))throw Error('Partial model leaked');
    }""")
    print('PASS orbital globe reuse, texture selection, disposal and cancelled loads')
    page.evaluate("""() => {
      const cruise=rehearsalSample(12), curve=$('curve');
      const before=curve.getAttribute('d');
      for(let i=0;i<=240;i++)dataFrame(cruise,i*100);
      if(body.dataset.phase!=='cruise'||curve.getAttribute('d')!==before||historyV.length!==201)
        throw Error('Cruise must retain history without drawing it');
      $('pin').click();
      if(body.dataset.phase!=='approach'||curve.getAttribute('d').split('L').length!==201)
        throw Error('Manual view did not restore the entire trend immediately');
      const tape=$('altTape');
      drawTape(52);
      const observer=new MutationObserver(()=>{});
      observer.observe(tape,{attributes:true,childList:true,subtree:true});
      drawTape(52.5);
      const changes=observer.takeRecords();
      if(changes.length!==1||changes[0].target!==$('tapeScale'))throw Error('Excessive tape updates');
      drawTape(52.5);
      if(observer.takeRecords().length)throw Error('Repeated altitude changed the tape');
      observer.disconnect();
      drawTape(null);
      if($('tapeScale').style.display!=='none')throw Error('Missing radar still visible');
      for(const height of [52.5,0,39.5,40,175,850,3500,10000]){
        drawTape(height);
        const scale=$('tapeScale'), step=height<40?1:height<175?5:height<850?20:height<3500?100:height<10000?500:1000;
        const n=Math.floor(height/step/5)*5;
        const tick=Array.from(scale.children).find(el=>el.textContent===String(n*step));
        const y=scale.transform.baseVal[0].matrix.f+tick.transform.baseVal[0].matrix.f;
        if(scale.style.display==='none'||tick.style.display==='none'||Math.abs(y-(140+(height/step-n)*14))>.01)
          throw Error('Incorrect altitude tick at '+height);
      }
    }""")
    assert not errors, errors
    print('PASS hidden trend, manual approach history, altitude tape updates and scale changes')
    page.close()


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True,
            args=['--enable-unsafe-swiftshader', '--disable-background-networking', '--disable-extensions'])
        try:
            check(browser)
        finally:
            browser.close()
