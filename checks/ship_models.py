"""Cross-check local ship designs and render the full catalog in Chrome."""
from integration import ROOT, CHROME
from playwright.sync_api import sync_playwright
import json

def run():
    fleet=json.loads((ROOT/'studio/ships.json').read_text('utf8'))
    audit=json.loads((ROOT/'studio/ship-coverage.json').read_text('utf8'))
    keys={x['id'] for x in fleet}
    assert len(keys)==len(fleet) and all(m in keys for m in audit['packs'].values())
    active={str(x.get('matrix')) for x in fleet}|set(audit['packs'])
    assert set(audit['flightReady'])<=active
    assert not set(audit['excluded'])&active
    assert len(audit['flightReady'])==189 and len(audit['excluded'])==39
    print('PASS',len(audit['flightReady']),'RSI ready spacecraft listings including',len(audit['packs']),'packs,',len(keys),'keys')
    refs=json.loads((ROOT/'studio/ship-references.json').read_bytes())
    shared=refs['sharedScans']
    scans={k:v for k,v in refs['models'].items() if k not in shared}
    assert keys==set(refs['classes']) and set(refs['classes'].values())==set(refs['models'])
    assert set(shared.values())<=set(scans) and set(shared)<=set(refs['models'])
    refs['classes']={k:shared.get(v,v) for k,v in refs['classes'].items()}
    assert set(scans)==set(json.loads((ROOT/'studio/ship-previews.json').read_bytes()))
    vehicles=json.loads((ROOT/'studio/ground-vehicles.json').read_bytes())
    ground={row['scan'] for row in vehicles}
    assert set(audit['excluded'])<={str(row.get('matrix')) for row in vehicles}
    assert len(vehicles)==len({row['id'] for row in vehicles})==53
    assert not keys.intersection(row['id'] for row in vehicles)
    assert len(ground)==40 and ground==set(json.loads((ROOT/'studio/ground-previews.json').read_bytes()))
    studies=json.loads((ROOT/'studio/vehicle-references.json').read_bytes())
    revised={'gv-'+key for key in studies}
    assert len(revised)==31 and revised<=ground
    assert sum(row['scan'] in revised for row in vehicles)==42
    assert len({row['sha256'] for row in studies.values()})==30
    assert studies['x1-force']['reference']=='x1'
    shipped={name:digest for digest,name in (line.split('  ',1) for line in (ROOT/'tools/assets.sha256').read_text().splitlines())}
    assert {f'Models/Fleet/{k}.glb' for k in set(scans)|ground}=={n for n in shipped if n.startswith('Models/Fleet/')}
    refs['classes'].update({row['id']:row['scan'] for row in vehicles})
    print('PASS',len(vehicles),'vehicle classes and',len(ground),'ground designs',flush=True)
    import gzip,base64,hashlib
    digests=set()
    for code in sorted(set(scans)|ground):
        name=f'Models/Fleet/{code}.glb'
        raw=(ROOT/name).read_bytes()
        assert raw[:4]==b'glTF' and int.from_bytes(raw[8:12],'little')==len(raw)
        doc=json.loads(raw[20:20+int.from_bytes(raw[12:16],'little')])
        assert doc['meshes'][0]['primitives'][0]['mode']==0 and doc['accessors'][0]['count']>15000
        digest=hashlib.sha256(raw).hexdigest()
        assert digest==shipped[name],name
        if code in revised:
            assert doc['meshes'][0]['extras']['pitch']==2/(352-4),code
            assert doc['accessors'][0]['count']>=75000,code
        digests.add(digest)
        pack=(ROOT/'Offline'/name).with_suffix('.js').read_text('ascii')
        file,blob=json.loads('['+pack.removeprefix('window.downlinkModel(').removesuffix(');')+']')
        assert name==file and gzip.decompress(base64.b64decode(blob))==raw
        if code in scans:
            info=scans[code]
            assert info['pictures'] and refs['classes'][info['primary']]==code
    assert len(digests)==len(scans)+len(ground)
    assert all(1.57<row['angle'][0]<3.15 and 0<row['angle'][1]<1.57 for row in vehicles)
    print('PASS',len(scans)+len(ground),'surveys,',len(digests),'distinct payloads with equivalent offline files',flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--enable-unsafe-swiftshader','--disable-background-networking','--disable-extensions'])
        page=browser.new_page(viewport=dict(width=1280,height=900))
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda c:errors.append(c.text[:500]) if c.type=='error' else None)
        page.goto((ROOT/'Starlemetry.html').as_uri())
        page.evaluate("""()=>{
          pause(true);
          const renderer=window.createHangar(),surface=document.createElement('canvas');
          document.body.append(surface);
          surface.style.cssText='position:fixed;top:0;left:0;width:256px;height:230px';
          const seen=new Set();
          window.drawRows=async rows=>{
            for(const {id,scan} of rows){
              const row=shipIndex.resolve({shipClass:id});
              if(!row||row.scan!==scan)throw Error('Misidentified class '+id);
              const data=await getScan(row);
              renderer.render(data,surface,0,Math.PI/2,1,true);
              const pixels=surface.getContext('2d').getImageData(0,0,544,544).data;
              let opaque=0,bright=0;
              for(let j=0;j<pixels.length;j+=4){
                if(pixels[j+3]>160){opaque++;if(pixels[j+2]>90)bright++;}
              }
              if(opaque<4200||bright<1500||opaque>261000)throw Error(id+' '+opaque+' '+bright);
              if(seen.has(scan))continue;
              seen.add(scan);
              for(const [yaw,tilt] of [row.angle||[2.42,.61],[-Math.PI/2,0]]){
                renderer.render(data,surface,yaw,tilt,1,false);
                const p=surface.getContext('2d').getImageData(0,0,surface.width,surface.height).data;
                if(!p.some((x,i)=>i%4===3&&x>170))throw Error('Empty projection '+id);
              }
            }
            return seen.size;
          };
        }""")
        rows=sorted([dict(id=id,scan=scan) for id,scan in refs['classes'].items()],key=lambda r:r['scan'])
        for i in range(0,len(rows),32):
            count=page.evaluate('rows=>window.drawRows(rows)',rows[i:i+32])
        browser.close()
        assert count==len(scans)+len(ground) and not errors, errors[:4]
        print('PASS',len(fleet)+len(vehicles),'class renders,',count,'side and 3D projections with no WebGL errors')
if __name__=='__main__':run()
