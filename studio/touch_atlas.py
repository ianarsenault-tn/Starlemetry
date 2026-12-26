"""Build mobile globe LODs and a fixed index of public map assets."""
import gzip
import io
import json
import struct
import subprocess
import zipfile
from pathlib import Path
from PIL import Image
from catalog import ROOT, entries


def globe(source):
    # Keep the original UVs, tangent frame and displaced positions. Decimate
    # the regular grid before exporting the two draw layers for the mobile GPU.
    data = source.read_bytes()
    length, = struct.unpack_from('<I', data, 12)
    doc = json.loads(data[20:20+length])
    buf = memoryview(data)[28+length:]
    blobs = bytearray()
    views = []

    def extract(i):
        v = doc['bufferViews'][i]
        return buf[v['byteOffset']:v['byteOffset']+v['byteLength']]

    def store(blob):
        views.append(dict(buffer=0, byteOffset=len(blobs), byteLength=len(blob)))
        blobs.extend(blob)
        blobs.extend(b'\0' * (-len(blobs) % 4))
        return len(views)-1

    for image in doc['images']:
        im = Image.open(io.BytesIO(extract(image['bufferView'])))
        width = 768 if image['name'] == 'Albedo' else 384
        im.thumbnail((width, width//2), Image.Resampling.LANCZOS)
        encoded = io.BytesIO()
        alpha = image['name'] == 'Clouds'
        im.save(encoded, 'PNG' if alpha else 'JPEG', quality=86)
        image.update(bufferView=store(encoded.getvalue()), mimeType='image/png' if alpha else 'image/jpeg')

    # Animation tracks share their time accessor across surface and cloud
    # layers. Copy each unmodified accessor once after rebuilding the meshes.
    unchanged = set(range(len(doc['accessors'])))
    for mesh in doc['meshes']:
        prim = mesh['primitives'][0]
        pos = doc['accessors'][prim['attributes']['POSITION']]
        n = pos['count']
        segments = int((n*2)**.5)-1
        assert n == (segments+1)*(segments//2+1)
        step = 4 if segments >= 256 else 2
        assert segments % (2*step) == 0
        points = [r*(segments+1)+c for r in range(0,segments//2+1,step) for c in range(0,segments+1,step)]
        for idx in prim['attributes'].values():
            unchanged.remove(idx)
            acc = doc['accessors'][idx]
            raw = extract(acc['bufferView'])
            stride = len(raw)//n
            acc.update(bufferView=store(b''.join(raw[i*stride:(i+1)*stride] for i in points)), count=len(points))
        inds = []
        w = segments//step
        for y in range(w//2):
            for x in range(w):
                a = y*(w+1)+x
                b = a+w+1
                if y: inds.extend((a,b,a+1))
                if y+1<w//2: inds.extend((a+1,b,b+1))
        unchanged.remove(prim['indices'])
        doc['accessors'][prim['indices']].update(bufferView=store(struct.pack('<%dH'%len(inds),*inds)),
            componentType=5123, count=len(inds), min=[min(inds)], max=[max(inds)])
    for idx in sorted(unchanged):
        acc = doc['accessors'][idx]
        acc['bufferView'] = store(extract(acc['bufferView']))
    for item in doc['accessors'] + doc['images']:
        view = views[item['bufferView']]
        assert view['byteOffset'] + view['byteLength'] <= len(blobs)
    doc['bufferViews'] = views
    doc['buffers'] = [dict(byteLength=len(blobs))]
    meta = json.dumps(doc,separators=(',',':')).encode()
    meta += b' '*(-len(meta)%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(meta)+len(blobs),len(meta),b'JSON')+meta+struct.pack('<I4s',len(blobs),b'BIN\0')+blobs


def build_models():
    target = ROOT/'.build/touch-map.zip'
    if target.exists() and all(f.stat().st_mtime < target.stat().st_mtime for f in
        [*(Path(__file__).parent.glob('*.py')),
         *(ROOT/e['file'] for e in entries if not e.get('style'))]):
        return
    temp = target.with_suffix('.tmp')
    with zipfile.ZipFile(temp,'w') as pack:
        for i,e in enumerate(entries):
            if not e.get('style'):
                packed = gzip.compress(globe(ROOT/e['file']),mtime=0)
                if len(packed) > 2_900_000:
                    raise ValueError('Mobile model exceeds transfer limit: '+e['file'])
                pack.writestr(str(i),packed)
    temp.replace(target)


def build_index():
    # The bridge never accepts a path from a paired browser or sends arbitrary
    # location strings. Only names that can be matched in this directory pass.
    names = set()
    for e in entries:
        names.update([e['system'],e['system']+' system',e['system']+' star system',e['name'],*e['alias'],
                      *e.get('facilities',[]),*(e.get('surface') or {}).get('sites',[])])
        if e.get('style'):
            names.update([e['name']+' Station',e['name'].removesuffix(' Station')])
    # Build the write allowlist with exactly the same resolver and parent IDs as both displays.
    logic = """
    const fs=require('node:fs');
    const entries=JSON.parse(fs.readFileSync(0,'utf8'));
    const source=['flight','navigation'].map(n=>fs.readFileSync('studio/'+n+'.js','utf8')).join('\\n');
    const all=eval(source+'\\nmapDirectory(entries,directory(entries)).all');
    process.stdout.write(JSON.stringify(all.filter(n=>n.canPlan).map(n=>n.id)));
    """
    ids = json.loads(subprocess.run(['node','-e',logic],input=json.dumps(entries).encode(),
                                   stdout=subprocess.PIPE,cwd=ROOT,check=True).stdout)
    assert ids and len(set(ids))==len(ids) and all(len(x)<=96 for x in ids)
    (ROOT/'.build/touch-index.json').write_text(json.dumps(dict(
        destinations=sorted(ids),
        names=sorted(names), files=['/'+e['file'] if e.get('style') else None for e in entries]
    )),encoding='utf8')
