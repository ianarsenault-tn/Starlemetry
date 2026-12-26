"""Assemble the instrument display. File mode loads one compressed GLB at a time.
The live bridge streams the originals instead. No network builds or external CDNs.
"""
from branding import branded
from xml.etree import ElementTree
from html import escape
import gzip, json, base64, os, sys, subprocess
from catalog import HERE,ROOT,entries

def read(name):return (HERE/name).read_text(encoding='utf8')
def b64(data):return base64.b64encode(data).decode('ascii')
def bundle():
    (ROOT/'.build').mkdir(exist_ok=True)
    exe=HERE/'node_modules'/'.bin'/('esbuild.cmd' if os.name=='nt' else 'esbuild')
    subprocess.run([exe,'station-renderer.js','--bundle','--minify','--format=iife','--outfile=../.build/shipyard.js'],check=True,cwd=HERE)
    return '/*\n'+read('node_modules/three/LICENSE')+'\n*/\n'+read('../.build/shipyard.js').replace('</script','<\\/script')
def assets():
    refs=json.loads(read('ship-references.json'))
    fleet=set(refs['models'])-set(refs['sharedScans'])
    ground={row['scan'] for row in json.loads(read('ground-vehicles.json'))}
    files=[e['file'] for e in entries]+[f'Models/Fleet/{id}.glb' for id in sorted(set(fleet)|ground)]
    for name in files:
        src=ROOT/name
        dest=ROOT/'Offline'/name.replace('.glb','.js')
        if dest.is_file() and src.stat().st_mtime<=dest.stat().st_mtime:continue
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_text('window.downlinkModel('+json.dumps(name)+',"'+
                        b64(gzip.compress(src.read_bytes(),compresslevel=2,mtime=0))+'");',encoding='ascii')
    print('Offline cache ready',flush=True)
def thumbnails():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROME',r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
                                  headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        pg=browser.new_page()
        pg.set_content('<canvas width="128" height="128"></canvas>')
        pg.add_script_tag(content=three+read('renderer.js')+read('viewer.js').split('const $=')[0])
        pg.evaluate("window.c=document.querySelector('canvas');window.r=makeRenderer(c);void(0)")
        thumbs=[]
        for i,e in enumerate(entries):
            data=b64((ROOT/e['file']).read_bytes())
            thumb=pg.evaluate("""async ([i,data,e])=>{
              const m=await r.readModel(data),w=e.view||worlds[i],port=!!e.style;
              const k=port?20:e.kind.endsWith('giant')?1:i<4?i:4;
              const shade=(e.color||'6999be').match(/../g).map(s=>parseInt(s,16)/255);
              r.draw(m,{k,angle:w?.yaw??.52,haze:shade,pitch:e.view?.pitch??(port?.49:-.21),tilt:w?.tilt??(e.style==='hub'?-.57:-.21),
                radius:port?.51:.455,cx:.5,cy:.5,light:(w?.sun??.38)+.18,shift:.05,zoom:1,atmosphere:e.atmosphere,clouds:e.cloudLayer?1:0,nebula:!!e.view&&!e.parent});
              if(r.gl.getError())throw Error('Render error '+e.file);
              const url=c.toDataURL('image/webp',.84);
              r.dispose(m);return url
            }""",[i,data,e])
            thumbs.append(thumb)
            if (i+1)%50==0:print(i+1,'previews',flush=True)
        browser.close()
    (HERE/'thumbs.json').write_text(json.dumps(dict(zip([e['file'] for e in entries],thumbs))),encoding='ascii')
    print('All models rendered',flush=True)
def verify_map_ids():
    # 0.13 clients and launchers use positional IDs. Changing this contract
    # requires negotiating a new catalog before shipping either side.
    import hashlib
    ids='\n'.join(e['file'] for e in entries).encode('utf8')
    if hashlib.sha256(ids).hexdigest()!='c0d1d98058174697e1c433028692bca857ce2af66455b3e4b7d2c87ccf9d63f4':
        raise ValueError('Mobile catalog IDs differ from 0.13. Preserve the mapping or version the protocol.')

def atlas_script(three,thumb_path=None):
    verify_map_ids()
    # Same directory, pilot notes, model renderer and projection on both transports.
    thumbs={} if thumb_path else json.loads(read('thumbs.json'))
    data=[dict(e,thumb=thumbs.get(e['file'])) for e in entries]
    wiki=json.loads(read('wiki-positions.json'))
    credits='\n'.join([wiki['source'],wiki['attribution'],wiki['version'],json.loads(read('map-coordinates.json'))['license']])
    return '/*\n'+credits+'\n*/\n'+three+'\nfunction createTouchMap(request,fixture,onClose,plans){\n'+'\n'.join([
        'const thumbnailUrl='+json.dumps(thumb_path)+';',
        'const catalog='+json.dumps(data,separators=(',',':'))+';',
        read('viewer.js').split('const $=')[0],read('renderer.js'),read('flight.js'),read('map-shared.js'),
        read('navigation.js'),read('map-plan.js'),read('map-mining.js'),read('map-scene.js'),read('touch-map.js')])+'\n}\n'

def build():
    from touch_atlas import build_index,build_models
    build_index()
    build_models()
    (ROOT/'.build/atlas.js.gz').write_bytes(gzip.compress(atlas_script(three).encode('utf8'),mtime=0))
    thumbs=json.loads(read('thumbs.json'))
    for e in entries:
        assert (ROOT/e['file']).is_file()
        e['thumb']=thumbs[e['file']]
    parts={'STYLE':read('live.css')+read('diagnostics.css')+read('deck.css'),'THREE':three,'RENDERER':read('renderer.js'),'ORIGINAL':read('viewer.js').split('const $=')[0],
           'DATA':'const catalog='+json.dumps(entries,ensure_ascii=False,separators=(',',':'))+';',
           'FLIGHT':read('flight.js')+read('recordings.js'),'APP':read('live.js'),'RECORDER':read('diagnostics.js'),
           'DECK':read('deck.js')}
    html=branded(read('live.html'))
    wiki=json.loads(read('wiki-positions.json'))
    credits='\n'.join([wiki['source'],wiki['attribution'],wiki['version'],json.loads(read('map-coordinates.json'))['license']])
    html=html.replace('<!--MAP_LICENSE-->','<!--\n'+credits+'\n-->')
    parts['STYLE']+=read('hangar.css')+read('motion.css')+read('instruments.css')+read('operations.css')+read('focus.css')+read('guidance.css')+read('actions.css')
    ships=json.loads(read('ships.json'))
    references=json.loads(read('ship-references.json'))
    lookup=references['classes']
    for row in ships:
        model=lookup[row['id']]
        row['scan']=references['sharedScans'].get(model,model)
        angle=references['models'][model].get('angle')
        if angle:row['angle']=angle
        assert (ROOT/'Models/Fleet'/f"{row['scan']}.glb").is_file()
    vehicles=json.loads(read('ground-vehicles.json'))
    for row in vehicles:assert (ROOT/'Models/Fleet'/f"{row['scan']}.glb").is_file()
    previews=json.loads(read('ship-previews.json'))
    previews.update(json.loads(read('ground-previews.json')))
    parts['DATA']+='const fleet='+json.dumps(ships+vehicles,ensure_ascii=False,separators=(',',':'))+';const shipPreviews='+json.dumps(previews)+';'
    parts['DECK']+=read('hangar.js')+read('flight-art.js')+read('motion.js')+read('trace.js')+read('instruments.js')+read('operations.js')+read('portrait.js')+read('guidance.js')
    parts['DECK']+=read('action-info.js')+read('actions.js')+read('share.js')
    parts['DECK']+=read('node_modules/qrcode-generator/dist/qrcode.js')+read('mfd.icons.js')+read('mfd.combat.js')+read('mfd.workspace.js')+read('mfd.js')+read('direct.js')+read('direct-host.js')+read('cockpit.js')
    parts['STYLE']+=read('mfd.css')+read('mfd.combat.css')+read('mfd.icons.css')+read('cockpit.css')
    parts['DECK']+=read('map-shared.js')+read('navigation.js')+read('map-plan.js')+read('map-mining.js')+read('map-scene.js')+read('switcher.js')
    parts['STYLE']+=read('navigation.css')+read('preferences.css')+read('mfd.display.css')+read('mfd.workspace.css')
    parts['STYLE']+=read('switcher.css')+read('updates.css')+read('recovery.css')
    parts['DECK']+=read('updates.js')+read('recovery.js')
    parts['DECK']+=read('preferences.js')+read('companion.js')
    parts['STYLE']+=read('companion.css')
    for section in ('diagnostics','deck','preferences','hangar','instruments','actions','navigation','mfd','cockpit','updates','recovery','companion'):
        html=html.replace('<!--'+section.upper()+'-->',read(section+'.html'))
    version=ElementTree.parse(ROOT/'bridge/Starlemetry.csproj').findtext('PropertyGroup/Version')
    html=html.replace('<!--APP_VERSION-->',escape(version))
    for key,value in parts.items():html=html.replace('/*'+key+'*/',value)
    assert '<!--BRIDGE-->' in html and len(entries)==len(thumbs)
    (ROOT/'Starlemetry.html').write_text(html,encoding='utf8')
    print('Starlemetry ready,',len(entries),'destinations')
if __name__=='__main__':
    three=bundle()
    if '--assets' in sys.argv:assets()
    if '--thumbs' in sys.argv:thumbnails()
    if '--only-assets' not in sys.argv:build()
