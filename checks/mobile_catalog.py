"""Verify the paired map index, model sizes and original animation tracks."""
import gzip, json, struct, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'studio'))
from catalog import entries
from build_live import verify_map_ids
verify_map_ids()

def decode(raw):
    magic, version, length, size = struct.unpack_from('<4sIII', raw)
    assert (magic, version, length) == (b'glTF', 2, len(raw))
    doc = json.loads(raw[20:20+size])
    binary = memoryview(raw)[28+size:]
    for item in doc['accessors'] + doc['images']:
        view = doc['bufferViews'][item['bufferView']]
        assert view.get('byteOffset',0) + view['byteLength'] <= len(binary)

    def track(index):
        view = doc['bufferViews'][doc['accessors'][index]['bufferView']]
        start = view.get('byteOffset',0)
        return binary[start:start+view['byteLength']]

    animations = doc.get('animations', [])
    return animations, [track(s[k]) for a in animations for s in a['samplers'] for k in ('input','output')]

index = json.loads((ROOT/'.build/touch-index.json').read_bytes())['files']
assert len(index) == len(entries)
with zipfile.ZipFile(ROOT/'.build/touch-map.zip') as worlds:
    assert set(worlds.namelist()) == {str(i) for i,key in enumerate(index) if key is None}
    for i,(key,entry) in enumerate(zip(index,entries)):
        path = entry['file']
        source = (ROOT/path).read_bytes()
        if entry.get('style'):
            assert key == '/'+path and '/Fleet/' not in key
            payload = gzip.compress(source,compresslevel=2)
            assert gzip.decompress(payload)==source, path
        else:
            assert key is None
            payload = worlds.read(str(i))
            assert decode(gzip.decompress(payload)) == decode(source), path
        assert len(payload) <= 2_900_000, path
    print('PASS',len(index),'paired map assets, transfer sizes and original animation tracks for',len(worlds.namelist()),'globes')
