"""Build an offline, illustrated report without copying third-party photographs.
The original renders are captured once from the preserved pre-review assets.
"""
import json,sys,os,base64,hashlib
from branding import branded
from pathlib import Path
from playwright.sync_api import sync_playwright
from catalog import entries,review,HERE,ROOT
from build_live import b64,bundle,read

def render(original=False):
    directory=ROOT/'.build/pre-station-review' if original else ROOT
    script=(directory/'studio/renderer.js').read_text('utf8')
    result={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                                  headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        pg=browser.new_page()
        errors=[]
        pg.on('console',lambda m:errors.append(m.text[:1400]) if m.type=='error' else None)
        pg.set_content('<canvas width="400" height="400"></canvas>')
        pg.add_script_tag(content=bundle()+script)
        pg.evaluate("window.c=document.querySelector('canvas');window.r=makeRenderer(c);void(0)")
        for e in entries:
            name=e['file']
            if name not in review:continue
            data=(directory/name).read_bytes()
            yaw=0.51
            oldview=dict(yaw=yaw,pitch=.49,tilt=-.57 if e['style']=='hub' else -.19)
            view=oldview if original else e['view']
            shade={'Stanton':'69a3cf','Nyx':'50a5ab','Pyro':'eb7749'}[e['system']] if original else e['color']
            pic=pg.evaluate("""async ([data,w,color,nebula])=>{
              const m=await r.readModel(data),haze=color.match(/../g).map(s=>parseInt(s,16)/255)
              r.draw(m,{k:20,angle:w.yaw,haze,pitch:w.pitch,tilt:w.tilt,radius:.489,cx:.5,cy:.5,
                light:w.sun??.61,shift:.05,zoom:1,clouds:1,nebula})
              if(r.gl.getError())throw Error('Render error')
              const url=c.toDataURL('image/webp',.91)
              r.dispose(m);return url
            }""",[b64(data),view,shade,not original and not e.get('parent')])
            if errors:raise ValueError(errors[0])
            assert pic.startswith('data:image/webp;base64,') and len(pic)>800
            result[name]=dict(image=pic,sha=hashlib.sha256(data).hexdigest())
            if len(result)%25==0:print(len(result),'views',flush=True)
        browser.close()
    return result

def generate():
    before=json.loads(read('station-originals.json'))
    after=render()
    assert set(before)==set(after)==set(review)
    records=[]
    for e in entries:
        f=e['file']
        if f not in review:continue
        assert before[f]['sha']!=after[f]['sha'],f
        meta=review[f]
        records.append(dict(name=e['name'],system=e['system'],kind=e['kind'],file=f,
                            then=before[f]['image'],now=after[f]['image'],evidence=meta['evidence'],
                            sources=meta['sources'],note=meta['note'],sha=after[f]['sha']))
    data=json.dumps(records,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=branded(read('comparison.html')).replace('/*STATIONS*/',data)
    (ROOT/'Station-review.html').write_text(html,encoding='utf8')
    print('Wrote',len(records),'comparisons',flush=True)

if __name__=='__main__':
    if '--baseline' in sys.argv:
        target=HERE/'station-originals.json'
        if target.exists():raise FileExistsError('Original views are already saved')
        target.write_text(json.dumps(render(True),separators=(',',':')),encoding='ascii')
    else:generate()
